**Problem Statement**

In AI-assisted development workflows, agents operating in separate context windows frequently modify source files without awareness of related documentation, configuration, or planning files that should be updated in tandem. This causes drift between interdependent files over time. For example, an agent adds a parameter to a Python function but doesn't know that a corresponding markdown file documents that function's interface.

**Proposed Solution**

A lightweight dependency tracking system consisting of:

1. **FILE_DEPS.yaml** — A manifest in the project root that explicitly declares relationships between files that must stay synchronized. Supports unidirectional dependencies (source → dependents) and bidirectional dependencies (any file in the group can be the origin of changes).

2. **CLAUDE.md instructions** — Protocol text instructing agents to consult FILE_DEPS.yaml before modifying files, update all dependents when changing a tracked file, and register new relationships when creating related files.

3. **Pre-commit hook (check_deps.py)** — Enforcement layer that fails commits when a tracked source file is modified without its dependents also being staged. Does not validate semantic correctness of updates, only that dependent files were touched.

4. **Staleness scanner (find_stale_deps.py)** — Periodic diagnostic that identifies tracked files where the source has been modified more recently than its dependents, and heuristically finds documentation that may need tracking.

5. **GitHub issue integration** — Instructions for agents to check open issues before starting work, reference issues in commits, and create issues for substantial changes. This is instruction-based only; the hooks do not enforce issue management.

**Scope and Limitations**

- The system tracks file-to-file relationships, not semantic correctness. It ensures dependents are touched, not that they were updated correctly.
- Issue management relies on agent compliance; it cannot be mechanically enforced.
- Designed for incremental adoption in existing repositories rather than requiring an upfront audit.
- Archived/completed documents are removed from the manifest; the archive folder serves as the historical record.