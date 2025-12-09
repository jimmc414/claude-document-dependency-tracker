# File Dependency Tracking System

A lightweight system to prevent drift between related files in AI-assisted development workflows.

## Quick Start

### 1. Install the dependency

```bash
pip install pyyaml
```

### 2. Copy files to your project

```
your-project/
├── FILE_DEPS.yaml          # Dependency manifest (edit this)
├── CLAUDE.md               # Add contents of CLAUDE_DEPENDENCY_SECTION.md
└── scripts/
    ├── check_deps.py       # Pre-commit hook
    └── find_stale_deps.py  # Staleness scanner
```

### 3. Install the pre-commit hook

```bash
cp scripts/check_deps.py .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

Or if using the pre-commit framework, add to `.pre-commit-config.yaml`:

```yaml
- repo: local
  hooks:
    - id: check-deps
      name: Check file dependencies
      entry: python scripts/check_deps.py --staged
      language: python
      additional_dependencies: ['pyyaml']
      pass_filenames: false
```

### 4. Install the GitHub Action (recommended)

Copy `.github/workflows/check-deps.yml` to your repo. This catches violations from:
- Claude Code web (no local hooks)
- Commits made with `--no-verify`
- Team members without the local hook installed

The local hook prevents bad commits; the Action catches anything that slips through.

### 5. Define your dependencies

Edit `FILE_DEPS.yaml`:

```yaml
dependencies:
  src/auth.py:
    files:
      - docs/auth.md
      - config/auth.ini
    direction: downstream
    description: "Auth module and related files"
```

## Usage

### Pre-commit Hook

The hook runs automatically on `git commit`. If you modify a tracked source file without modifying its dependents, the commit fails.

**If a dependent doesn't need changes:**

Add a verification comment to create a Git-trackable change:

```python
# verified unchanged 2024-01-15
```

```markdown
<!-- verified unchanged 2024-01-15 -->
```

**Emergency bypass:**

```bash
git commit --no-verify -m "your message"
```

### Staleness Scanner

Run periodically to find drift:

```bash
# Check all tracked dependencies
python scripts/find_stale_deps.py

# Find orphaned documentation
python scripts/find_stale_deps.py --find-orphans

# Output as JSON
python scripts/find_stale_deps.py --json
```

## Direction Types

- **downstream**: Source file is the single source of truth. Changes flow from source to dependents.
- **bidirectional**: Any file in the group can originate changes. All files should stay in sync.

## Archiving

When a task document is complete:

1. Move the file to `archive/`
2. Remove the entry from `FILE_DEPS.yaml`

The archive folder is your historical record.
