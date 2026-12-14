# Mullai Medicals – JRBA Database / SQL Developer

A SQLite + Python implementation of the JRBA Section 2 pharmacy database assessment. The starter CSVs extracted from the supplied assessment PDF are included unchanged under `data/`.

## Requirements
- Python 3.10–3.13 (SQLite 3.31+)
- pytest (`pip install -r requirements.txt`)

## Run from this folder
| Command | Purpose |
|---|---|
| `python db.py` | Rebuild `mullai.db`, load all source data, print the 12 table counts and stock units |
| `python perf.py` | Build a fresh performance database, compare query plans/timings, apply indexes |
| `python -m pytest -v` | Run the automated test suite |

`mullai.db` and `out/` are generated locally and intentionally ignored by Git. Do not commit them. `schema.sql`, `logic.sql`, and the CSV files are the reproducible source inputs.

## Project files
- `schema.sql`, `db.py`, `DESIGN.md`: normalized schema and data pipeline
- `queries.sql`: eight named business queries
- `logic.sql`, `billing.py`: views, triggers, atomic billing and concurrency demonstrations
- `reports.py`, `BUGS.md`: corrected legacy reports and bug explanations
- `indexes.sql`, `perf.py`: query-plan/performance work
- `tests/test_db.py`, `.github/workflows/tests.yml`: regression tests and CI

## Important submission work still requiring your own account/actions
Create the public repository with the exact register-number name, push commits progressively (including the original starter and six separate `Fix:` commits), upload the report/ER diagram/AI log/demo to the required Google Drive folder, run GitHub Actions, and submit the college form. Replace the placeholder identity in the submission materials with your official details. Record only AI prompts you actually typed and checks you actually performed.
