#!/usr/bin/env python3
"""
Pre-commit hook to validate FILE_DEPS.yaml dependencies.

Checks that when a tracked file is modified, its dependents are also modified.
Respects direction: downstream deps must update when source changes,
bidirectional deps must update when any file in the group changes.

Usage:
    # As pre-commit hook (checks staged files)
    python check_deps.py --staged
    
    # In CI/GitHub Actions (checks last commit)
    python check_deps.py --ci
    
    # Manual check (checks all modified files vs HEAD)
    python check_deps.py

Installation (local hook):
    cp scripts/check_deps.py .git/hooks/pre-commit
    chmod +x .git/hooks/pre-commit

Or with pre-commit framework, add to .pre-commit-config.yaml:
    - repo: local
      hooks:
        - id: check-deps
          name: Check file dependencies
          entry: python scripts/check_deps.py --staged
          language: python
          additional_dependencies: ['pyyaml']
          pass_filenames: false

Requires: pip install pyyaml
"""

import subprocess
import sys
import os
from pathlib import Path

# Graceful dependency check
try:
    import yaml
except ImportError:
    print("=" * 60)
    print("ERROR: PyYAML is required but not installed.")
    print("Please run: pip install pyyaml")
    print("=" * 60)
    sys.exit(1)


def get_staged_files() -> set[str]:
    """Get list of files staged for commit, including deletions."""
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        capture_output=True,
        text=True,
    )
    if not result.stdout.strip():
        return set()
    return {normalize_path(f) for f in result.stdout.strip().split("\n")}


def get_modified_files() -> set[str]:
    """Get list of all modified files (staged and unstaged) relative to HEAD."""
    result = subprocess.run(
        ["git", "diff", "--name-only", "HEAD"],
        capture_output=True,
        text=True,
    )
    if not result.stdout.strip():
        return set()
    return {normalize_path(f) for f in result.stdout.strip().split("\n")}


def get_commit_files() -> set[str]:
    """Get list of files changed in the most recent commit (for CI)."""
    result = subprocess.run(
        ["git", "diff", "--name-only", "HEAD~1", "HEAD"],
        capture_output=True,
        text=True,
    )
    if not result.stdout.strip():
        return set()
    return {normalize_path(f) for f in result.stdout.strip().split("\n")}


def normalize_path(path_str: str) -> str:
    """Normalize paths for cross-platform consistency."""
    return os.path.normpath(path_str).replace("\\", "/")


def load_deps(deps_file: Path) -> dict:
    """Load FILE_DEPS.yaml and return dependencies dict."""
    if not deps_file.exists():
        return {}
    
    with open(deps_file) as f:
        data = yaml.safe_load(f)
    
    if data is None:
        return {}
    
    return data.get("dependencies", {})


def check_dependencies(changed_files: set[str], deps: dict) -> list[tuple[str, list[str]]]:
    """
    Check if modified files have unmodified dependents.
    
    Returns list of (modified_file, [missing_dependents]) tuples.
    """
    violations = []
    bidirectional_groups: list[set[str]] = []
    
    for source, config in deps.items():
        source_norm = normalize_path(source)
        files = config.get("files", [])
        files_norm = [normalize_path(f) for f in files]
        direction = config.get("direction", "downstream")
        
        if direction == "bidirectional":
            group = {source_norm} | set(files_norm)
            bidirectional_groups.append((group, source, files))
        else:
            # downstream: source -> dependents
            if source_norm in changed_files:
                missing = [
                    files[i] for i, f in enumerate(files_norm) 
                    if f not in changed_files
                ]
                if missing:
                    violations.append((source, missing))
    
    # Check bidirectional groups
    for group, source, files in bidirectional_groups:
        modified_in_group = group & changed_files
        if modified_in_group:
            unmodified = group - changed_files
            if unmodified:
                # Report using original paths for readability
                all_paths = [source] + files
                trigger = sorted(modified_in_group)[0]
                missing_original = [p for p in all_paths if normalize_path(p) in unmodified]
                violations.append((trigger, missing_original))
    
    return violations


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Check file dependency compliance")
    parser.add_argument(
        "--staged", 
        action="store_true", 
        help="Check only staged files (for pre-commit)"
    )
    parser.add_argument(
        "--ci",
        action="store_true",
        help="Check files changed in latest commit (for CI/GitHub Actions)"
    )
    parser.add_argument(
        "--deps-file",
        type=Path,
        default=Path("FILE_DEPS.yaml"),
        help="Path to dependencies file (default: FILE_DEPS.yaml)",
    )
    args = parser.parse_args()
    
    deps = load_deps(args.deps_file)
    
    if not deps:
        sys.exit(0)
    
    if args.ci:
        changed_files = get_commit_files()
    elif args.staged:
        changed_files = get_staged_files()
    else:
        changed_files = get_modified_files()
    
    if not changed_files:
        sys.exit(0)
    
    violations = check_dependencies(changed_files, deps)
    
    if violations:
        print("=" * 60)
        print("FILE DEPENDENCY VIOLATION")
        print("=" * 60)
        print()
        print("The following files were modified but their dependents were not:")
        print()
        
        for source, missing in violations:
            print(f"  Modified: {source}")
            print(f"  Missing updates:")
            for m in missing:
                print(f"    - {m}")
            print()
        
        print("RESOLUTION:")
        print("1. Update the dependent files to reflect your changes.")
        print("2. If NO update is needed, add a verification comment")
        print("   (e.g., '# verified unchanged 2024-01-15') to the")
        print("   dependent file so Git registers a change.")
        print()
        print("To bypass this check (emergency only):")
        print("  git commit --no-verify")
        print("=" * 60)
        sys.exit(1)
    
    sys.exit(0)


if __name__ == "__main__":
    main()
