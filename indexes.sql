-- AI-assisted (ChatGPT); review and verify before submission.
-- P1: equality filter then ordering column; supports customer lookup ordered by time.
CREATE INDEX IF NOT EXISTS idx_bills_customer_time ON bills(customer_id,bill_time);
-- P2: batch_id is the bill_items join/filter key for a selected medicine's batches.
CREATE INDEX IF NOT EXISTS idx_bill_items_batch ON bill_items(batch_id);
-- P3_FIXED: equality on store_id followed by bill_time range.
CREATE INDEX IF NOT EXISTS idx_bills_store_time ON bills(store_id,bill_time);
