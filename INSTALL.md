# Installation Instructions for Claude Code

Install the file dependency tracking system in this repository.

## Files to Create

Create the following files in the repository:

### 1. `FILE_DEPS.yaml` (project root)
Copy the contents of the provided FILE_DEPS.yaml template.

### 2. `scripts/check_deps.py`
Copy the provided check_deps.py file.

### 3. `scripts/find_stale_deps.py`
Copy the provided find_stale_deps.py file.

### 4. `.github/workflows/check-deps.yml`
Copy the provided check-deps.yml workflow file.

### 5. Update `CLAUDE.md`
Append the contents of CLAUDE_DEPENDENCY_SECTION.md to the existing CLAUDE.md file (or create it if it doesn't exist).

## Post-Installation Steps

### Install the local pre-commit hook (CLI only)
```bash
cp scripts/check_deps.py .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

### Install PyYAML dependency
```bash
pip install pyyaml
```

## Directory Structure After Installation

```
repo/
├── CLAUDE.md                          # Updated with dependency protocol
├── FILE_DEPS.yaml                     # Dependency manifest
├── scripts/
│   ├── check_deps.py                  # Pre-commit hook & CI check
│   └── find_stale_deps.py             # Staleness scanner
└── .github/
    └── workflows/
        └── check-deps.yml             # GitHub Actions workflow
```

## Verification

1. Ensure FILE_DEPS.yaml exists and is valid YAML
2. Run `python scripts/check_deps.py` — should exit cleanly with no dependencies defined
3. Push to GitHub and verify the Action runs (will pass with empty deps)
4. Add a test dependency to FILE_DEPS.yaml and verify enforcement works
