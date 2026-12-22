# claude-diffguard

![CI](https://github.com/ald93hs447-hub/claude-diffguard/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)

**Privacy-first AI code reviewer for Git diffs and Pull Requests, powered by Claude.**

`claude-diffguard` scans your local Git diffs for leaked secrets and redacts them *before* sending code to the Anthropic API, filters out noisy lockfiles/binaries, and outputs structured Markdown or JSON reviews ready for local workflows or CI/CD.

## Features

- **Local Secret Redaction:** Detects and redacts API keys, GitHub tokens, AWS keys, and private keys locally before any external request.
- **Smart Diff Filtering:** Automatically skips lockfiles, minified bundles, and binary assets.
- **Structured Claude Reviews:** Focuses on real bugs, security risks, and performance issues with severity ratings (`critical`, `warning`, `suggestion`).
- **CI-Ready Exit Codes:** Fail builds automatically with `--fail-on critical` or `--fail-on warning`.
- **Offline Dry-Run Mode:** Run local secret scanning without an API key using `--dry-run`.

## Quick Start

```bash
git clone [https://github.com/ald93hs447-hub/claude-diffguard.git](https://github.com/ald93hs447-hub/claude-diffguard.git)
cd claude-diffguard
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### Run Local Secret Scan (No API Key Needed)

```bash
diffguard --staged --dry-run
```

### Run Full Review with Claude

```bash
export ANTHROPIC_API_KEY="your-key-here"
diffguard --staged
```

Compare your current branch against `main` and output JSON:

```bash
diffguard --base main --format json
```

## Running Tests

```bash
pytest -v
```

## License

MIT
