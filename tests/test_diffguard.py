from diffguard.git_diff import filter_diff
from diffguard.reviewer import Finding, ReviewReport, _extract_json_payload
from diffguard.scanner import scan_and_redact


def test_secret_scanner_redacts_keys() -> None:
    sample_diff = (
        "diff --git a/app.py b/app.py\n"
        "+++ b/app.py\n"
        "+API_KEY = 'sk-ant-api03-1234567890abcdefghijklmnop'\n"
        "+print('hello')\n"
    )
    redacted, matches = scan_and_redact(sample_diff)
    assert len(matches) == 1
    assert matches[0].rule == "Anthropic API Key"
    assert "sk-ant-" not in redacted
    assert "[REDACTED_SECRET]" in redacted


def test_filter_diff_skips_lockfiles() -> None:
    sample_diff = (
        "diff --git a/package-lock.json b/package-lock.json\n"
        "+{\"lock\": true}\n"
        "diff --git a/main.py b/main.py\n"
        "+print('ok')\n"
    )
    filtered, skipped, truncated = filter_diff(sample_diff)
    assert "package-lock.json" in skipped
    assert "main.py" in filtered
    assert not truncated


def test_extract_json_from_fenced_output() -> None:
    raw = '```json\n{"summary": "Looks solid.", "findings": []}\n```'
    parsed = _extract_json_payload(raw)
    assert parsed["summary"] == "Looks solid."
    assert parsed["findings"] == []


def test_markdown_report_rendering() -> None:
    report = ReviewReport(
        summary="One warning found.",
        findings=[
            Finding(
                severity="warning",
                file="src/auth.py",
                title="Missing timeout",
                detail="Add a timeout argument to external HTTP requests.",
            )
        ],
    )
    md = report.to_markdown()
    assert "## Claude DiffGuard Review" in md
    assert "[WARNING] Missing timeout" in md
