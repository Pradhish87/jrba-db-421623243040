-- AI-assisted (ChatGPT); review and verify before submission.
-- name: store_summary
WITH bill_amounts AS (SELECT b.bill_id,b.store_id,b.customer_id,SUM(i.qty*i.unit_price) amount FROM bills b LEFT JOIN bill_items i ON i.bill_id=b.bill_id GROUP BY b.bill_id)
SELECT s.code,s.city,COUNT(a.bill_id) bills,COALESCE(SUM(a.amount),0) revenue,ROUND(AVG(COALESCE(a.amount,0)),2) avg_bill,ROUND(100.0*SUM(CASE WHEN a.customer_id IS NULL THEN 1 ELSE 0 END)/COUNT(a.bill_id),1) walk_in_pct FROM stores s LEFT JOIN bill_amounts a ON a.store_id=s.store_id GROUP BY s.store_id ORDER BY s.code;
-- name: monthly_growth
WITH monthly AS (SELECT substr(b.bill_time,1,7) month,SUM(i.qty*i.unit_price) revenue FROM bills b JOIN bill_items i ON i.bill_id=b.bill_id GROUP BY substr(b.bill_time,1,7)), lagged AS (SELECT month,revenue,LAG(revenue) OVER (ORDER BY month) prev_revenue FROM monthly)
SELECT month,revenue,prev_revenue,CASE WHEN prev_revenue IS NULL OR prev_revenue=0 THEN NULL ELSE ROUND((revenue-prev_revenue)*100.0/prev_revenue,1) END growth_pct FROM lagged ORDER BY month;
-- name: top3_medicines_by_store
WITH rev AS (SELECT s.code store_code,m.name medicine,SUM(i.qty) units,SUM(i.qty*i.unit_price) revenue FROM bill_items i JOIN bills b ON b.bill_id=i.bill_id JOIN stores s ON s.store_id=b.store_id JOIN batches ba ON ba.batch_id=i.batch_id JOIN medicines m ON m.medicine_id=ba.medicine_id GROUP BY s.store_id,m.medicine_id), ranked AS (SELECT store_code,ROW_NUMBER() OVER(PARTITION BY store_code ORDER BY revenue DESC,medicine) rank,medicine,units,revenue FROM rev)
SELECT store_code,rank,medicine,units,revenue FROM ranked WHERE rank<=3 ORDER BY store_code,rank;
-- name: salem_march_running_total
WITH daily AS (SELECT date(b.bill_time) day,SUM(i.qty*i.unit_price) revenue FROM bills b JOIN bill_items i ON i.bill_id=b.bill_id JOIN stores s ON s.store_id=b.store_id WHERE s.code='SLM' AND date(b.bill_time)>='2026-03-01' AND date(b.bill_time)<='2026-03-31' GROUP BY date(b.bill_time))
SELECT day,revenue,SUM(revenue) OVER(ORDER BY day) running_revenue FROM daily ORDER BY day;
-- name: customer_tiers
WITH spend AS (SELECT c.customer_id,COALESCE(SUM(i.qty*i.unit_price),0) revenue FROM customers c LEFT JOIN bills b ON b.customer_id=c.customer_id LEFT JOIN bill_items i ON i.bill_id=b.bill_id GROUP BY c.customer_id), tiered AS (SELECT CASE WHEN revenue>=10000 THEN 'Gold' WHEN revenue>=3000 THEN 'Silver' WHEN revenue>0 THEN 'Bronze' ELSE 'Inactive' END tier,revenue FROM spend)
SELECT tier,COUNT(*) customers,SUM(revenue) revenue FROM tiered GROUP BY tier ORDER BY CASE tier WHEN 'Gold' THEN 1 WHEN 'Silver' THEN 2 WHEN 'Bronze' THEN 3 ELSE 4 END;
-- name: expiry_risk
SELECT s.code store_code,m.code medicine_code,ba.batch_no,ba.expiry_date,st.qty,st.qty*ba.mrp value_at_mrp,CASE WHEN ba.expiry_date<'2026-03-31' THEN 'EXPIRED' ELSE 'NEAR' END status FROM stock st JOIN stores s ON s.store_id=st.store_id JOIN batches ba ON ba.batch_id=st.batch_id JOIN medicines m ON m.medicine_id=ba.medicine_id WHERE st.qty>0 AND ba.expiry_date<=date('2026-03-31','+90 days') ORDER BY ba.expiry_date,s.code,m.code;
-- name: slow_movers
SELECT m.code,m.name,COALESCE((SELECT SUM(st.qty) FROM stock st JOIN batches ba ON ba.batch_id=st.batch_id WHERE ba.medicine_id=m.medicine_id),0) stock_qty,(SELECT MAX(date(b.bill_time)) FROM bill_items i JOIN batches ba ON ba.batch_id=i.batch_id JOIN bills b ON b.bill_id=i.bill_id WHERE ba.medicine_id=m.medicine_id) last_sold FROM medicines m WHERE NOT EXISTS(SELECT 1 FROM bill_items i JOIN batches ba ON ba.batch_id=i.batch_id JOIN bills b ON b.bill_id=i.bill_id WHERE ba.medicine_id=m.medicine_id AND date(b.bill_time)>='2026-02-01') ORDER BY m.code;
-- name: supplier_share
WITH vals AS (SELECT su.name supplier,COUNT(DISTINCT pi.invoice_id) invoices,SUM(pl.qty*pl.rate) purchase_value FROM suppliers su JOIN purchase_invoices pi ON pi.supplier_id=su.supplier_id JOIN purchase_lines pl ON pl.invoice_id=pi.invoice_id GROUP BY su.supplier_id)
SELECT supplier,invoices,purchase_value,ROUND(100.0*purchase_value/SUM(purchase_value) OVER(),1) share_pct FROM vals ORDER BY purchase_value DESC;
