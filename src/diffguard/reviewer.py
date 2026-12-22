from dataclasses import asdict, dataclass, field
import json
import os
import re
from typing import Any
import httpx

DEFAULT_MODEL = "claude-sonnet-4-20250514"
API_URL = "https://api.anthropic.com/v1/messages"

SYSTEM_PROMPT = """You are a senior software engineer performing a concise, high-signal code review on a Git diff.
Focus strictly on:
1. Bugs, logic flaws, and unhandled edge cases
2. Security vulnerabilities
3. Performance bottlenecks or resource leaks

Return ONLY a valid JSON object matching this exact schema:
{
  "summary": "1-2 sentence overview of the change quality",
  "findings": [
    {
      "severity": "critical" | "warning" | "suggestion",
      "file": "path/to/file.py",
      "title": "Short issue title",
      "detail": "Clear explanation and concrete fix"
    }
  ]
}
If there are no notable issues, return an empty "findings" array. Do not add text outside the JSON."""


@dataclass
class Finding:
    severity: str
    file: str
    title: str
    detail: str


@dataclass
class ReviewReport:
    summary: str
    findings: list[Finding] = field(default_factory=list)
    skipped_files: list[str] = field(default_factory=list)
    truncated: bool = False
    mode: str = "claude"

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "summary": self.summary,
            "truncated": self.truncated,
            "skipped_files": self.skipped_files,
            "findings": [asdict(f) for f in self.findings],
        }

    def to_markdown(self) -> str:
        icons = {"critical": "🔴", "warning": "🟡", "suggestion": "🔵"}
        lines = [
            "## Claude DiffGuard Review",
            "",
            f"**Summary:** {self.summary}",
            "",
        ]
        if self.truncated:
            lines.append("> Note: Diff was truncated to fit the configured character budget.\n")

        if not self.findings:
            lines.append("✅ No critical issues or warnings detected.")
        else:
            for item in self.findings:
                icon = icons.get(item.severity.lower(), "•")
                lines.append(f"### {icon} [{item.severity.upper()}] {item.title}")
                lines.append(f"- **File:** `{item.file}`")
                lines.append(f"- **Details:** {item.detail}")
                lines.append("")

        if self.skipped_files:
            lines.append(f"_Skipped {len(self.skipped_files)} ignored file(s): {', '.join(self.skipped_files)}_")

        return "\n".join(lines).strip()


def _extract_json_payload(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    return json.loads(cleaned)


class ClaudeReviewer:
    def __init__(
        self,
        api_key: str | None = None,
        model: str = DEFAULT_MODEL,
        timeout: float = 60.0,
    ) -> None:
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY", "")
        self.model = model
        self.timeout = timeout

    def review(self, diff_text: str) -> tuple[str, list[Finding]]:
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY is missing. Set it or run with --dry-run.")

        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": self.model,
            "max_tokens": 2048,
            "system": SYSTEM_PROMPT,
            "messages": [
                {
                    "role": "user",
                    "content": f"Review the following Git diff:\n\n```diff\n{diff_text}\n```",
                }
            ],
        }

        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(API_URL, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

        text_blocks = [
            block.get("text", "")
            for block in data.get("content", [])
            if block.get("type") == "text"
        ]
        parsed = _extract_json_payload("\n".join(text_blocks))

        summary = str(parsed.get("summary", "Review completed."))
        findings = [
            Finding(
                severity=str(item.get("severity", "suggestion")).lower(),
                file=str(item.get("file", "unknown")),
                title=str(item.get("title", "Untitled finding")),
                detail=str(item.get("detail", "")),
            )
            for item in parsed.get("findings", [])
        ]
        return summary, findings
