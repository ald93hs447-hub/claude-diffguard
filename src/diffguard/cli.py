import argparse
import json
import sys
from diffguard.git_diff import filter_diff, get_git_diff
from diffguard.reviewer import ClaudeReviewer, DEFAULT_MODEL, Finding, ReviewReport
from diffguard.scanner import scan_and_redact

SEVERITY_RANK = {"suggestion": 1, "warning": 2, "critical": 3}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="diffguard",
        description="Privacy-first Git diff reviewer powered by Claude.",
    )
    parser.add_argument("--staged", action="store_true", help="Review staged git changes (--cached)")
    parser.add_argument("--base", type=str, default=None, help="Compare HEAD against a base branch (e.g. main)")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL, help="Claude model ID")
    parser.add_argument("--max-chars", type=int, default=24000, help="Max diff characters sent to Claude")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format")
    parser.add_argument("--dry-run", action="store_true", help="Run local secret scan only without calling Claude API")
    parser.add_argument(
        "--fail-on",
        choices=["none", "warning", "critical"],
        default="critical",
        help="Exit with code 1 if findings meet or exceed this severity",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)

    try:
        raw_diff = get_git_diff(staged=args.staged, base_ref=args.base)
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(2)

    filtered_diff, skipped_files, truncated = filter_diff(raw_diff, max_chars=args.max_chars)
    if not filtered_diff:
        print("No reviewable diff changes found.")
        raise SystemExit(0)

    redacted_diff, secret_matches = scan_and_redact(filtered_diff)

    findings: list[Finding] = [
        Finding(
            severity="critical",
            file="git-diff",
            title=f"Potential leaked secret: {match.rule}",
            detail=f"Detected on diff line {match.line_number} and redacted locally before API call.",
        )
        for match in secret_matches
    ]

    if args.dry_run:
        summary = f"Local dry-run complete. Found {len(secret_matches)} potential secret(s)."
        mode = "dry-run"
    else:
        try:
            reviewer = ClaudeReviewer(model=args.model)
            ai_summary, ai_findings = reviewer.review(redacted_diff)
            summary = ai_summary
            findings.extend(ai_findings)
            mode = "claude"
        except Exception as exc:
            print(f"Claude API review failed: {exc}", file=sys.stderr)
            raise SystemExit(2)

    report = ReviewReport(
        summary=summary,
        findings=findings,
        skipped_files=skipped_files,
        truncated=truncated,
        mode=mode,
    )

    if args.format == "json":
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(report.to_markdown())

    if args.fail_on != "none":
        threshold = SEVERITY_RANK[args.fail_on]
        if any(SEVERITY_RANK.get(f.severity, 0) >= threshold for f in findings):
            raise SystemExit(1)

    raise SystemExit(0)


if __name__ == "__main__":
    main()
