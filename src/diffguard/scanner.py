from dataclasses import dataclass
import re


@dataclass(frozen=True)
class SecretMatch:
    rule: str
    line_number: int
    preview: str


SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Anthropic API Key", re.compile(r"sk-ant-[a-zA-Z0-9\-_]{20,}")),
    ("GitHub Personal Access Token", re.compile(r"gh[pousr]_[A-Za-z0-9_]{24,}")),
    ("AWS Access Key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Generic Bearer/API Secret", re.compile(r"(?i)(api_key|secret_key|access_token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}['\"]")),
    ("Private Key Block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]


def scan_and_redact(diff_text: str) -> tuple[str, list[SecretMatch]]:
    """Scan added lines in a unified diff for secrets and redact them before external API calls."""
    matches: list[SecretMatch] = []
    redacted_lines: list[str] = []

    for idx, line in enumerate(diff_text.splitlines(), start=1):
        # Only flag added lines in unified diffs (starting with '+', excluding '+++')
        if line.startswith("+") and not line.startswith("+++"):
            updated_line = line
            for rule_name, pattern in SECRET_PATTERNS:
                if pattern.search(updated_line):
                    matches.append(
                        SecretMatch(
                            rule=rule_name,
                            line_number=idx,
                            preview=updated_line[:60].strip() + "...",
                        )
                    )
                    updated_line = pattern.sub("[REDACTED_SECRET]", updated_line)
            redacted_lines.append(updated_line)
        else:
            redacted_lines.append(line)

    return "\n".join(redacted_lines), matches
