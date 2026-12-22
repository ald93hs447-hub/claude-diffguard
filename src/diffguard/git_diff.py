from fnmatch import fnmatch
import subprocess

DEFAULT_IGNORE_PATTERNS: tuple[str, ...] = (
    "*.lock",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "*.min.js",
    "*.min.css",
    "*.svg",
    "*.png",
    "*.jpg",
    "*.pdf",
)


def get_git_diff(staged: bool = False, base_ref: str | None = None) -> str:
    """Fetch unified git diff from the current repository."""
    cmd = ["git", "diff", "--unified=3"]
    if staged:
        cmd.append("--cached")
    elif base_ref:
        cmd.append(f"{base_ref}...HEAD")

    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Failed to run git diff. Are you inside a Git repo?")
    return result.stdout


def filter_diff(
    raw_diff: str,
    ignore_patterns: tuple[str, ...] = DEFAULT_IGNORE_PATTERNS,
    max_chars: int = 24000,
) -> tuple[str, list[str], bool]:
    """Filter ignored files out of a unified diff and enforce a character budget."""
    if not raw_diff.strip():
        return "", [], False

    chunks = raw_diff.split("\ndiff --git ")
    kept_chunks: list[str] = []
    skipped_files: list[str] = []

    for i, chunk in enumerate(chunks):
        block = chunk if i == 0 else f"diff --git {chunk}"
        first_line = block.splitlines()[0] if block.splitlines() else ""
        parts = first_line.split()
        file_path = parts[-1].removeprefix("b/") if len(parts) >= 4 else ""

        if file_path and any(fnmatch(file_path, pat) for pat in ignore_patterns):
            skipped_files.append(file_path)
            continue
        kept_chunks.append(block)

    combined = "\n".join(kept_chunks).strip()
    truncated = False
    if len(combined) > max_chars:
        combined = combined[:max_chars] + "\n\n... [DIFF TRUNCATED DUE TO SIZE LIMIT]"
        truncated = True

    return combined, skipped_files, truncated
