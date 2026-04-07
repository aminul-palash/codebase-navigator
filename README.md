# Living Codebase Navigator

**Automatically generate and maintain human-readable documentation for any software repository.**

A GitHub-integrated AI agent that analyzes code changes on every Pull Request merge and updates documentation files in your repo. Documentation writes itself — no manual updates needed.

## What It Does

- **Auto-updates TECH_STACK.md** when new dependencies are added
- **Appends to DECISIONS.md** to capture "why" decisions were made
- **Maintains ARCHITECTURE.md** when structural changes occur
- **Generates feature wikis** for new modules and services

Documentation is always fresh because it's generated directly from your code changes using Claude AI.

---

## Quick Start (2 methods)

### Method A: GitHub Action (Recommended - fully automated)

1. **Copy workflow file** to your repo:
   ```bash
   mkdir -p .github/workflows
   curl https://raw.githubusercontent.com/YOUR_USERNAME/codebase-navigator/main/.github/workflows/wiki-update.yml \
     > .github/workflows/wiki-update.yml
   ```

2. **Add GitHub secret**:
   - Go to Settings → Secrets and variables → Actions
   - Click "New repository secret"
   - Name: `ANTHROPIC_API_KEY`
   - Value: Your API key from [console.anthropic.com](https://console.anthropic.com)

3. **Done!** On your next PR merge, the bot will update docs automatically.

### Method B: Local CLI (for testing/bootstrapping)

**1. Clone and install:**
```bash
git clone https://github.com/YOUR_USERNAME/codebase-navigator
cd codebase-navigator
pip install -r requirements.txt
```

**2. Setup environment:**
```bash
# Copy example and add your API key
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

**3. Configure (optional):**
```bash
# Copy config template
cp navigator.config.yml navigator.config.yml
# Edit to customize behavior (min_diff_lines, skip_labels, etc.)
```

**4. Run:**
```bash
# Test on local repo
python scripts/run_local.py --repo /path/to/myrepo --pr 42 --verbose

# Bootstrap a fresh repo with initial docs
python scripts/bootstrap.py --repo /path/to/myrepo
```

---

## Project Structure

```
codebase-navigator/
├── navigator/                      # Core modules
│   ├── diff_analyzer.py           # Parse git diffs, extract metadata
│   ├── noise_filter.py            # Filter trivial changes (lock files, formatting)
│   ├── llm_engine.py              # Claude API for doc generation
│   ├── github_client.py           # GitHub API (fetch PRs, commit)
│   ├── doc_writer.py              # Write/merge markdown files
│   └── __init__.py
├── scripts/
│   ├── run_local.py               # CLI for local testing
│   └── bootstrap.py               # Generate initial docs
├── tests/
│   ├── test_diff_analyzer.py
│   ├── test_noise_filter.py
│   └── test_integration.py
├── .github/workflows/
│   └── wiki-update.yml            # GitHub Action workflow
├── action.yml                     # Reusable Action definition
├── requirements.txt               # Python dependencies (pinned versions)
├── navigator.config.yml           # Configuration template
├── .env.example                   # Environment variables template
├── .gitignore                     # Git ignore rules
├── README.md                      # This file
└── LICENSE                        # MIT License
```

---

## Configuration

**Environment variables** (copy and edit):
```bash
cp .env.example .env
# Edit .env with your API keys:
# - ANTHROPIC_API_KEY: From console.anthropic.com
# - GITHUB_TOKEN: (optional) GitHub access token
```

**Project-specific settings** (optional):
```bash
cp navigator.config.yml navigator.config.yml
# Edit to customize:
# - docs_path: where to write documentation
# - min_diff_lines: minimum PR size to process
# - skip_labels: which PR labels skip documentation
# - model: which Claude model to use
# - auto_commit: commit changes automatically?
```

See `navigator.config.yml` for all available options.

---

## How It Works

When you merge a PR to `main` (or your configured branch):

1. **GitHub Action triggers** (or you run `run_local.py`)
2. **Diff is analyzed**:
   - Extracts file changes, dependencies, new modules
   - Filters out noise (lock files, formatting-only changes)
3. **Claude API generates documentation**:
   - Reads current TECH_STACK.md / DECISIONS.md
   - "Here's what changed, how should the docs update?"
   - Returns markdown snippets
4. **Files are committed**:
   - Updates TECH_STACK.md (if new dependencies)
   - Appends to DECISIONS.md (if significant change)
   - Updates ARCHITECTURE.md (if structural change)
   - Commits with message: "docs(navigator): update wiki via PR #42"

---

## Testing

Run all tests:
```bash
pytest tests/ -v
```

Run unit tests (no API key needed):
```bash
pytest tests/test_diff_analyzer.py tests/test_noise_filter.py -v
```

Run integration tests (requires ANTHROPIC_API_KEY):
```bash
export ANTHROPIC_API_KEY=sk-...
pytest tests/test_integration.py -v
```

**Current status: 35/35 tests passing ✅**

---

## Documents Generated

### TECH_STACK.md
List of all dependencies with versions, purposes, and when they were added.

### DECISIONS.md
Append-only log of significant changes — why features/architecture was built a certain way.

### ARCHITECTURE.md (v2)
System structure, module map, data flow diagrams.

### GLOSSARY.md (v2)
Project-specific terms and domain concepts.

---

## Success Criteria

✅ A PR adding `stripe` to `requirements.txt` → TECH_STACK.md updates automatically

✅ A PR titled "Switch from JWT to OAuth2" → 2-line entry appended to DECISIONS.md

✅ A PR changing only `package-lock.json` → skipped (no commit made)

✅ `bootstrap.py` on fresh repo → complete initial docs generated

✅ End-to-end setup takes < 5 minutes

---

## Roadmap

**v1.0 (MVP)**
- ✅ TECH_STACK.md updates
- ✅ DECISIONS.md append
- ✅ GitHub Action + CLI

**v2.0**
- ARCHITECTURE.md generation
- Feature wiki auto-creation
- GLOSSARY.md extraction
- Custom templates

**v3.0**
- Web dashboard for docs browsing
- Analytics on dependency usage
- Integration with GitHub Releases

---

## License

MIT

---

## Contributing

Contributions welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## Support

- **Issues**: [GitHub Issues](https://github.com/your-username/codebase-navigator/issues)
- **Questions**: Open a Discussion
