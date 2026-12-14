# DB_<RegisterNumber>_Report – Mullai Medicals

> Replace this template with your own report evidence. The assignment requires 400–700 words (excluding tables, plans and the AI declaration). Do not claim screenshots, timings or GitHub Actions results that you have not personally captured.

## 1. Project Summary
I designed and implemented a relational SQLite database for Mullai Medicals, a four-store pharmacy chain. The project cleans purchase-register data, loads historical sales, answers business questions, protects billing with triggers and transactions, and tests query performance. Repository: `<your public GitHub repository URL>`.

## 2. Database Design
The purchase register contained 489 source rows; the L3 duplicate rule removes 9 repeated rows, leaving 480 clean rows. The ER design is represented in `ER_DIAGRAM.mmd`; export it as a PDF after reviewing it. `python db.py` should print the 12 table counts and `Units in stock: 7915`. The schema uses `(medicine_id, batch_no)` as the batch uniqueness key because different medicines can share a printed batch number. `h1_register` deliberately does not cascade on bill deletion because the H1 register is a permanent legal record.

## 3. Business Answers
- Store performance: use the four rows printed by `store_summary`; revenue is calculated from sold line quantities multiplied by unit price.
- Monthly growth: use the 12 rows from `monthly_growth`; March 2026 revenue is ₹923,634 and growth over February is 17.0%.
- Top medicines: use the 12 ranked rows from `top3_medicines_by_store`.
- Salem March running revenue ends at ₹344,505 on 31 March 2026.
- Customer tiers: Gold 104, Silver 622, Bronze 772 and Inactive 102.
- Expiry risk: 20 stock rows are expired or within the 90-day window; isolate expired stock and contact distributors where returns are permitted.
- Slow movers: BLM25 (284), MOX400 (335) and SAN100 (287) remain in stock without sales since 1 February 2026; pause reordering and review transfers/returns.
- Supplier share: use the five rows printed by `supplier_share`; Kongu Pharma Distributors accounts for 24.2% of purchase value.

## 4. Safe Billing
The triggers reject Schedule H/H1 sales without a prescription, expired batches and quantities above available stock. `create_bill` wraps bill and item inserts in one transaction; any failure rolls the entire bill back. In the lost-update example, two naive counters can record six strips sold from five, while the conditional atomic update permits only three. The dirty-read demonstration shows the second connection sees the committed value, not the uncommitted update. SQLite serializes writers; PostgreSQL's default READ COMMITTED gives each statement a committed snapshot and row locks such as `SELECT ... FOR UPDATE` can coordinate competing updates.

## 5. Bugs and Performance
See `BUGS.md` for all six corrected defects. Run `python perf.py` and paste your actual output and query plans here. The customer/time index supports the equality lookup and ordering in P1; the batch index supports P2's join into bill items; the store/time index supports P3's equality plus time range. Indexes also add storage and make inserts/updates/deletes more expensive, so indexing every column would slow the busy billing workload. Add your own screenshot of the passing GitHub Actions run.

## 6. Next Improvements
I would add a stock-transfer workflow with audit history between stores, and replace the free-text prescription reference with normalized doctor and prescription records. A production deployment would also need role-based access, backups and audit controls.

## 7. AI Use Declaration
I used ChatGPT as a helper to understand SQLite design, query logic, triggers and test cases. I tested the generated suggestions against the supplied check-yourself values and automated tests, and corrected issues rather than accepting unverified output. Update this statement to match the AI tools and prompts you actually used.
