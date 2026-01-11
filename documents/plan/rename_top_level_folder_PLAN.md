# Plan: Rename Top-Level Folder from `workplace_demo` to `opt_research`

## Objective

Rename the project's top-level folder from `workplace_demo` to `opt_research` to align the repository name with the package name defined in `pyproject.toml`. This change affects the filesystem path and any hardcoded references within documentation or scripts.

---

## Impact Analysis

### 1. Filesystem Change
| Before | After |
|--------|-------|
| `/Users/random_walker/Documents/Github_BG/workplace_demo` | `/Users/random_walker/Documents/Github_BG/opt_research` |

### 2. Files with Hardcoded Paths Requiring Updates

| File | Line(s) | Content |
|------|---------|---------|
| `documents/plan/option_backtest_PLAN.md` | 324 | `cd /Users/random_walker/Documents/Github_BG/workplace_demo` |
| `documents/report/synthetic_option_data_REPORT.md` | 93 | `rootdir: /Users/randomwalker/Documents/workplace_demo` |

### 3. No Code Changes Required

The source code under `src/opt_research/` uses **relative imports** and does not reference the top-level folder name. Verified:
- `pyproject.toml` – package name is already `opt_research`; no path references.
- `README.md` – generic instructions; no absolute paths.
- All Python modules – import `opt_research.*`; unaffected by folder rename.
- `examples/` scripts – use relative data path `data/synthetic_options.csv`.

### 4. Environment / Installation

After renaming the folder, re-run:
```bash
pip install -e .
```
This updates the editable install to point to the new location.

### 5. Version Control (Git)

The project is **not** currently a Git repository, so no remote URL or `.git` configuration changes are needed. If initialized later, the origin can be set to the new path.

---

## File Structure (Post-Rename)

```
opt_research/                       # <-- renamed from workplace_demo
├── pyproject.toml
├── README.md
├── data/
│   └── synthetic_options.csv
├── documents/
│   ├── top_prompt
│   ├── plan/
│   │   ├── option_backtest_PLAN.md   # path updated
│   │   └── synthetic_option_data_PLAN.md
│   ├── raw_plan/
│   │   └── rename_top_level_folder.md
│   └── report/
│       └── synthetic_option_data_REPORT.md  # path updated
├── examples/
│   ├── load_option_data.py
│   ├── run_backtest.py
│   └── simple_single_option_backtest.py
├── src/
│   └── opt_research/
│       └── ...
└── tests/
    └── ...
```

---

## Checklist

- [x] **Backup / Commit** – Ensure any uncommitted work is saved.
- [x] **Rename folder** – `mv workplace_demo opt_research` (performed outside Python).
- [x] **Update hardcoded paths in docs:**
  - [x] `documents/plan/option_backtest_PLAN.md` line 324
  - [x] `documents/report/synthetic_option_data_REPORT.md` line 93
- [x] **Reinstall package** – `cd opt_research && pip install -e .`
- [x] **Run tests** – `pytest -q` to confirm nothing broke.
- [x] **Run example scripts** – verify they still work with relative paths.
- [ ] **Update any IDE / terminal working-directory bookmarks** (user action).

---

## Risk Assessment

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Broken imports | Low | Package path `src/opt_research` unchanged. |
| Lost data | Low | Rename is atomic; no file deletion. |
| Stale editable install | Medium | Re-run `pip install -e .` after rename. |

---

## Change Log

**2026-01-10 - Execution Completed:**
- Successfully renamed folder from `workplace_demo` to `opt_research` using `mv` command.
- Updated two documentation files with hardcoded paths:
  - `documents/plan/option_backtest_PLAN.md` (line 324)
  - `documents/report/synthetic_option_data_REPORT.md` (line 93)
- Reinstalled package in editable mode: `pip install -e .` completed successfully.
- **Test Results:** All 190 tests passed, 5 skipped (unchanged from pre-rename).
- **Example Script:** `simple_single_option_backtest.py` ran successfully with relative paths.
- No deviations from the original plan.
