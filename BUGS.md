# BUGS.md – six corrections in the supplied reports.py

| # | Function | What goes wrong | Cause in the code | Fix | How I found it |
|---|---|---|---|---|---|
| 1 | find_customers | Search text can alter the SQL and names are not searched safely | f-string interpolation | Parameterized `LIKE ? COLLATE NOCASE` | Tried the supplied injection-shaped search and verified it returns no rows |
| 2 | month_revenue | Last-day bills with a time component are excluded | `BETWEEN` upper bound is midnight at start of last day | Inclusive lower bound and exclusive first day of next month | Compared Salem March total with running total: ₹344,505 |
| 3 | walk_in_bills | Walk-in count is always zero | `= NULL` is never true | `IS NULL` | Compared Salem and KGI counts with the assessment's check-yourself values |
| 4 | avg_units_per_bill | Average is truncated by integer division | Integer `SUM / COUNT` | Multiply numerator by `1.0` before division | Compared result with expected 4.62 and 4.65 |
| 5 | customer_visits | Customers without bills incorrectly show one visit | `COUNT(*)` counts the preserved LEFT JOIN row | `COUNT(b.bill_id)` | Checked the 19 zero-visit customers in Krishnagiri |
| 6 | store_bill_stats | Counts/revenue are inflated or stores without bills disappear | Inner joins multiply each bill by its item rows | LEFT JOINs and `COUNT(DISTINCT bill_id)` | Compared per-store totals with Task 2 store summary |

**Workflow note:** For the formal assessment, preserve the original starter file in the first Git commit, then create one test-and-fix commit per bug. This prepared working copy contains the corrected implementation; it does not fabricate a Git history.
