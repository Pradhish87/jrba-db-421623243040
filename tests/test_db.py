import sqlite3
import pytest
import billing
import db
import perf
import reports

@pytest.fixture(scope='module')
def con(tmp_path_factory):
    c=db.build_db(str(tmp_path_factory.mktemp('db')/'test.db'))
    yield c
    c.close()

@pytest.fixture
def fresh(tmp_path):
    c=db.build_db(str(tmp_path/'fresh.db'))
    yield c
    c.close()

def test_bills_loaded(con): assert con.execute('SELECT COUNT(*) FROM bills').fetchone()[0]==33416
def test_foreign_keys_are_on(con):
    with pytest.raises(sqlite3.IntegrityError): con.execute("INSERT INTO bills(store_id,bill_time,payment) VALUES(99,'2026-04-01 10:00','CASH')")
def test_walk_in_bills_salem(con): assert reports.walk_in_bills(con,'SLM')==5684
def test_query_plan_returns_text(con): assert 'SEARCH' in perf.query_plan(con,'SELECT * FROM stores WHERE store_id=?',(1,))[0]

def test_table_counts(con):
    assert db.table_counts(con)=={'stores':4,'suppliers':5,'supplier_phones':9,'medicines':31,'batches':124,'purchase_invoices':427,'purchase_lines':480,'stock':480,'customers':1600,'bills':33416,'bill_items':82953,'h1_register':0}
def test_clean_register_deduplicates(con): assert len(db.clean_register('data/purchase_register.csv'))==480
def test_customer_search_safe(con):
    assert reports.find_customers(con,"d'souza")==[(437,"Arul D'Souza",'9199069642')]
    assert reports.find_customers(con,"x' OR '1'='1")==[]
def test_month_revenue_includes_last_day(con): assert reports.month_revenue(con,'SLM','2026-03')==344505
def test_avg_units(con): assert reports.avg_units_per_bill(con,'SLM')==4.62
def test_customer_visits_zero_counts(con):
    rows=reports.customer_visits(con,'Krishnagiri')
    assert len(rows)==262 and rows[0]==(1025,'Bala R',44) and sum(x[2]==0 for x in rows)==19
def test_store_bill_stats(con): assert reports.store_bill_stats(con)==[('DPI',6926,2247398),('KGI',5205,1674831),('NMK',8502,2733168),('SLM',12783,4103391)]
def test_named_queries(con):
    q=db.run_queries(con)
    assert len(q)==8 and len(q['store_summary'][1])==4 and len(q['monthly_growth'][1])==12
    assert q['salem_march_running_total'][1][-1]==('2026-03-31',8306,344505)
def test_views_exist(con):
    assert con.execute('SELECT COUNT(*) FROM v_bill_totals').fetchone()[0]==33416
    assert con.execute("SELECT qty FROM v_stock_status WHERE store_code='SLM' AND medicine_code='PCM500'").fetchone()[0]==44
def test_trigger_requires_rx(fresh):
    bill=fresh.execute("INSERT INTO bills(store_id,bill_time,payment) VALUES(1,'2026-04-01 10:00','CASH')").lastrowid
    batch=fresh.execute("SELECT ba.batch_id FROM batches ba JOIN medicines m ON m.medicine_id=ba.medicine_id WHERE m.code='AMX500' LIMIT 1").fetchone()[0]
    with pytest.raises(sqlite3.IntegrityError,match='Prescription required'): fresh.execute('INSERT INTO bill_items VALUES(?,?,1,10)',(bill,batch))
def test_create_bill_fefo(fresh):
    bill=billing.create_bill(fresh,'SLM',[('PCM500',10)],'2026-04-01 10:00')
    rows=fresh.execute('SELECT ba.batch_no,i.qty,i.unit_price FROM bill_items i JOIN batches ba ON ba.batch_id=i.batch_id WHERE bill_id=? ORDER BY ba.expiry_date,ba.batch_id',(bill,)).fetchall()
    assert rows==[('PC25031',4,20),('PC26023',6,24)]
def test_create_bill_rolls_back(fresh):
    before=fresh.execute('SELECT COUNT(*) FROM bills').fetchone()[0]
    with pytest.raises(billing.BillingError,match='Prescription required'): billing.create_bill(fresh,'SLM',[('PCM500',2),('AMX500',1)],'2026-04-01 10:00')
    assert fresh.execute('SELECT COUNT(*) FROM bills').fetchone()[0]==before
    assert fresh.execute('SELECT SUM(qty) FROM stock st JOIN batches ba ON ba.batch_id=st.batch_id JOIN medicines m ON m.medicine_id=ba.medicine_id WHERE st.store_id=1 AND m.code="PCM500"').fetchone()[0]==44
def test_h1_register_written(fresh):
    billing.create_bill(fresh,'NMK',[('CFX200',2)],'2026-04-01 11:00',prescription_ref='RX/NMK/T1')
    assert fresh.execute("SELECT qty,prescription_ref,logged_at FROM h1_register").fetchone()==(2,'RX/NMK/T1','2026-04-01 11:00')
def test_lost_update_demo(tmp_path):
    p=str(tmp_path/'counter.db'); assert billing.lost_update_demo(p)=={'naive_final':2,'naive_units_sold':6,'safe_final':2,'safe_units_sold':3}
def test_dirty_read_demo(tmp_path):
    p=str(tmp_path/'dirty.db'); assert billing.dirty_read_demo(p)=={'before_commit':5,'after_commit':0}
def test_perf_p3_equivalent(con):
    old=con.execute(*perf.SLOW_QUERIES['P3']).fetchall(); new=con.execute(*perf.P3_FIXED).fetchall(); assert old==new==[(40,10963)]
def test_indexes_use_search(con):
    perf.apply_indexes(con)
    assert any('SEARCH bills' in x for x in perf.query_plan(con,*perf.SLOW_QUERIES['P1']))
    assert any('SEARCH i' in x for x in perf.query_plan(con,*perf.SLOW_QUERIES['P2']))
    assert any('SEARCH b' in x for x in perf.query_plan(con,*perf.P3_FIXED))
