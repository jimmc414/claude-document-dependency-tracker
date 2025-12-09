#!/usr/bin/env python3
"""
Scan for potentially stale dependencies and orphaned documentation.

Two modes:
1. --check-tracked: For files in FILE_DEPS.yaml, flag where source is newer than dependents
2. --find-orphans: Find docs that might need tracking (heuristic-based)

Run periodically or before major releases to catch drift.

Requires: pip install pyyaml
"""

import argparse
import subprocess
import sys
from pathlib import Path
from datetime import datetime

try:
    import yaml
except ImportError:
    print("=" * 60)
    print("ERROR: PyYAML is required but not installed.")
    print("Please run: pip install pyyaml")
    print("=" * 60)
    sys.exit(1)


def get_last_modified(filepath: str) -> datetime | None:
    """Get the last commit date for a file."""
    result = subprocess.run(
        ["git", "log", "-1", "--format=%cI", "--", filepath],
        capture_output=True,
        text=True,
    )
    if result.stdout.strip():
        date_str = result.stdout.strip()
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    return None


def check_tracked_deps(deps_file: Path) -> list[dict]:
    """Check tracked dependencies for staleness."""
    if not deps_file.exists():
        print(f"No {deps_file} found.")
        return []
    
    with open(deps_file) as f:
        data = yaml.safe_load(f)
    
    if data is None:
        return []
    
    deps = data.get("dependencies", {})
    stale = []
    
    for source, config in deps.items():
        files = config.get("files", [])
        direction = config.get("direction", "downstream")
        
        source_date = get_last_modified(source)
        if not source_date:
            continue  # Source doesn't exist or not in git
        
        for dep in files:
            dep_date = get_last_modified(dep)
            if not dep_date:
                stale.append({
                    "source": source,
                    "dependent": dep,
                    "reason": "Dependent file not found or not in git",
                })
                continue
            
            # For downstream: source newer than dependent is a problem
            # For bidirectional: we check both directions
            if direction == "downstream":
                if source_date > dep_date:
                    days = (source_date - dep_date).days
                    stale.append({
                        "source": source,
                        "dependent": dep,
                        "reason": f"Source is {days} days newer than dependent",
                        "source_date": source_date.isoformat(),
                        "dep_date": dep_date.isoformat(),
                    })
            else:  # bidirectional - just flag large gaps
                diff = abs((source_date - dep_date).days)
                if diff > 30:  # Configurable threshold
                    newer = source if source_date > dep_date else dep
                    older = dep if source_date > dep_date else source
                    stale.append({
                        "source": newer,
                        "dependent": older,
                        "reason": f"Bidirectional files are {diff} days out of sync",
                    })
    
    return stale


def find_potential_orphans(
    docs_dirs: list[str], 
    tracked_deps: dict,
    archive_dirs: list[str],
) -> list[dict]:
    """
    Find documentation files that might need tracking.
    
    Heuristics:
    - .md files in docs/ that share names with .py files
    - .md files that haven't been updated in 90+ days
    - Config files (.ini, .yaml, .json) that share names with modules
    
    Excludes files in archive directories.
    """
    orphans = []
    tracked_files = set()
    
    # Build set of all tracked files
    for source, config in tracked_deps.items():
        tracked_files.add(source)
        tracked_files.update(config.get("files", []))
    
    for docs_dir in docs_dirs:
        docs_path = Path(docs_dir)
        if not docs_path.exists():
            continue
        
        for md_file in docs_path.rglob("*.md"):
            md_str = str(md_file)
            
            # Skip files in archive directories using path components
            # This avoids false positives like "docs/archive_service.md"
            if any(part in archive_dirs for part in md_file.parts):
                continue
                
            if md_str in tracked_files:
                continue
            
            # Check if there's a matching .py file somewhere
            stem = md_file.stem
            matching_py = list(Path(".").rglob(f"{stem}.py"))
            
            if matching_py:
                orphans.append({
                    "doc": md_str,
                    "potential_source": str(matching_py[0]),
                    "reason": "Doc name matches Python file but not tracked",
                })
                continue
            
            # Check staleness
            last_mod = get_last_modified(md_str)
            if last_mod:
                days_old = (datetime.now(last_mod.tzinfo) - last_mod).days
                if days_old > 90:
                    orphans.append({
                        "doc": md_str,
                        "potential_source": None,
                        "reason": f"Not updated in {days_old} days, may be orphaned",
                    })
    
    return orphans


def main():
    parser = argparse.ArgumentParser(description="Find stale or orphaned documentation")
    parser.add_argument(
        "--check-tracked",
        action="store_true",
        help="Check files in FILE_DEPS.yaml for staleness",
    )
    parser.add_argument(
        "--find-orphans",
        action="store_true",
        help="Find docs that might need tracking",
    )
    parser.add_argument(
        "--docs-dirs",
        nargs="+",
        default=["docs", "doc", "documentation"],
        help="Directories to scan for orphans (default: docs, doc, documentation)",
    )
    parser.add_argument(
        "--deps-file",
        type=Path,
        default=Path("FILE_DEPS.yaml"),
        help="Path to dependencies file",
    )
    parser.add_argument(
        "--archive-dirs",
        nargs="+",
        default=["archive", ".archive"],
        help="Directory names to exclude from orphan scanning (default: archive, .archive)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )
    args = parser.parse_args()
    
    if not args.check_tracked and not args.find_orphans:
        args.check_tracked = True
        args.find_orphans = True
    
    results = {"stale": [], "orphans": []}
    
    if args.check_tracked:
        results["stale"] = check_tracked_deps(args.deps_file)
    
    if args.find_orphans:
        if args.deps_file.exists():
            with open(args.deps_file) as f:
                data = yaml.safe_load(f) or {}
            tracked = data.get("dependencies", {})
        else:
            tracked = {}
        results["orphans"] = find_potential_orphans(args.docs_dirs, tracked, args.archive_dirs)
    
    if args.json:
        import json
        print(json.dumps(results, indent=2, default=str))
    else:
        if results["stale"]:
            print("=" * 60)
            print("POTENTIALLY STALE DEPENDENCIES")
            print("=" * 60)
            for item in results["stale"]:
                print(f"\n  Source: {item['source']}")
                print(f"  Dependent: {item['dependent']}")
                print(f"  Issue: {item['reason']}")
        
        if results["orphans"]:
            print("\n" + "=" * 60)
            print("POTENTIALLY ORPHANED DOCUMENTATION")
            print("=" * 60)
            for item in results["orphans"]:
                print(f"\n  Doc: {item['doc']}")
                if item.get("potential_source"):
                    print(f"  Likely source: {item['potential_source']}")
                print(f"  Issue: {item['reason']}")
        
        if not results["stale"] and not results["orphans"]:
            print("No issues found.")


if __name__ == "__main__":
    main()
