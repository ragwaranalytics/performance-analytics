# Migration runbook — Ragwar Fintech Analytics to Ragwar Analytics

## Verified import snapshot
- Source: `ragwarfintech/analytics`, pinned main commit `428099c514e03a59db3f10d9f76d973061dac269`.
- Target: `ragwaranalytics/performance-analytics`, review branch `migration/performance-analytics-foundation`.
- Source tracked files: 26; every path accounted for, 22 identical; intended edits: `.gitignore` (GitHub-generated Python ignore kept), `AGENTS.md`, `README.md`, `docs/requirements.md`. Additional: `plan.md` (and CI/runbook as new files).
- Excel workbook `data/performance_engine_baseline_2026_jan_apr.xlsx` transferred byte-for-byte: Git blob SHA `7ceae8d40da99f9bef687116476647888b3fd515`.
- Source repository remains unchanged. Source commit graph is NOT YET an ancestor of the target; preservation is pending.

## Preconditions
Use a trusted development machine/Codespace with authenticated **read** access to the source and authenticated **write** access to the target. Do not paste access tokens into chat, commands or logs. Confirm the destination migration branch and source commit; avoid `--force` and do not delete source.

## Import original Git ancestry without overwriting reviewed destination files
Run in a clean working directory. Fetch source history as a second remote into a fresh clone of the **destination**, then create a merge commit on the migration branch with the original source tip as a second parent and the already-reviewed target tree unchanged.

```bash
git clone https://github.com/ragwaranalytics/performance-analytics.git
cd performance-analytics
git fetch origin
git switch migration/performance-analytics-foundation
git status --porcelain  # must be empty
git remote add source https://github.com/ragwarfintech/analytics.git
git fetch source main
test "$(git rev-parse source/main)" = "428099c514e03a59db3f10d9f76d973061dac269"
git branch backup/migration-before-history-merge HEAD

# -s ours records source history as an ancestor without overwriting destination files.
# Use this ONLY because the tree snapshot has been independently reconciled.
git merge --allow-unrelated-histories --no-ff -s ours source/main \
  -m "migration: retain original ragwarfintech analytics ancestry"

git merge-base --is-ancestor source/main HEAD
git diff --exit-code backup/migration-before-history-merge HEAD
git log --oneline --graph --all -n 25
```

Review the graph and verify the tree and file inventory before pushing. The subsequent push must be a normal fast-forward update of the review branch:

```bash
git push origin migration/performance-analytics-foundation
```

If the commit SHA is no longer the expected pinned source SHA, STOP. Reconcile new source changes first. If Git reports conflicts, unexpected ancestry, missing permissions, or push rejection, STOP and review rather than force pushing. This procedure attaches the original commit graph to the destination via a merge parent but does not rewrite the destination main branch or source.

## Validate code and fixtures
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
ruff check .
python -m pytest -q
git status --short
git hash-object data/performance_engine_baseline_2026_jan_apr.xlsx
# Expected workbook Git blob: 7ceae8d40da99f9bef687116476647888b3fd515
```

Also review the GitHub Actions matrix on the PR, confirm no important original issue/PR metadata or release artifacts are assumed migrated, update workload registration and dependency references after approved cutover, and verify that BMS and Ethical Investments repos are unaffected.

## Post-cutover
Only after review, green checks, full history/fixture verification and explicit approval: merge the review PR, update consumers' remote URLs and docs; retain source as a read-only reference. Do not delete source, rewrite main history or claim regulator-ready GIPS compliance.
