# File Dependency & Change Management Protocol

## File Dependencies

This project uses `FILE_DEPS.yaml` to track relationships between files that must stay in sync.

### Before Modifying Any File

1. Check if `FILE_DEPS.yaml` exists in the project root
2. If the file you're modifying is listed, review ALL dependent files
3. Update dependent files to reflect your changes

### After Creating Related Files

If you create documentation, config, schemas, or any file that should stay synchronized with another file, add the relationship to `FILE_DEPS.yaml`.

### FILE_DEPS.yaml Format

```yaml
dependencies:
  src/auth.py:
    files:
      - docs/auth.md
      - config/auth.ini
    direction: downstream
    description: "Authentication module and its docs/config"

  api/spec.yaml:
    files:
      - src/api_handler.py
      - tests/test_api.py
    direction: bidirectional
    description: "API specification and implementation"
```

### Direction Types

- **downstream**: The listed file is the source of truth. Changes flow from it to dependents. If you modify the source, update dependents. Dependents should not change independently.
- **bidirectional**: Changes can originate from any file in the group. When you modify ANY file in the group, check if others need updates.

### If FILE_DEPS.yaml Doesn't Exist

Create it when you first create files that have dependencies. Don't wait for the file to exist.

### Archiving Completed Work

When a task, code review, change plan, or other temporary document is complete and being moved to `archive/`:

1. **Move the file** to the archive directory
2. **Remove the entry from FILE_DEPS.yaml**

The archived file itself serves as the historical record. Don't keep stale entries in the yaml.

---

## GitHub Issue Management

### Before Starting Work

Check for related open issues:

```bash
gh issue list --state open --limit 20
```

If working in a specific area, filter by label if available:

```bash
gh issue list --state open --label "component/auth"
```

If your work relates to an open issue, reference it in your commits.

### When to Create an Issue

Create a GitHub issue when:

- Adding or removing a public interface (function, class, API endpoint, CLI command)
- Changing behavior that other components depend on
- Introducing a known limitation or TODO that cannot be addressed in the current scope
- Deprecating or removing functionality
- Making breaking changes to configuration or file formats

Do NOT create issues for:

- Internal refactors with no external impact
- Bug fixes that don't change expected behavior
- Documentation-only updates (unless they indicate missing features)
- Code style or formatting changes

### Issue Format

When creating an issue:

```bash
gh issue create --title "Brief description" --body "$(cat <<EOF
## Summary
What changed and why.

## Files Affected
- path/to/file.py
- path/to/related.md

## Impact
Who/what is affected by this change.

## TODO (if applicable)
- [ ] Remaining work items
EOF
)"
```

### Closing Issues

When your work completes an issue:

```bash
gh issue close <number> --comment "Resolved in this session. <brief summary of what was done>"
```

Or reference in a commit message: `fixes #42` or `closes #42`

### Updating Issues

If you make progress on an issue but don't complete it:

```bash
gh issue comment <number> --body "Update: <what was done, what remains>"
```

---

## Enforcement

A pre-commit hook validates file dependencies. If you modify a source file tracked in `FILE_DEPS.yaml` without modifying its dependents, the commit will fail.

### Handling False Positives / No Changes Needed

If you modify a source file but the dependent files do **not** need semantic updates:

1. **Preferred:** Add a verification comment to the dependent file.
   - Git requires a content change to stage a file. This creates an explicit audit trail.
   - Example: Add `# verified unchanged YYYY-MM-DD` to a config file
   - Example: Add `<!-- verified unchanged YYYY-MM-DD -->` to a markdown file

2. **Emergency Bypass:** Run the commit with verification skipped.
   - `git commit --no-verify -m "your message"`
   - Use sparingly. This leaves no audit trail.

**Do NOT try to stage an unchanged file — Git does not allow this.**

The hook does NOT enforce issue management — that remains your responsibility.
