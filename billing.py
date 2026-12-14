# AI-assisted (ChatGPT); review and verify before submission.
import sqlite3
class BillingError(Exception): pass

def create_bill(con,store_code,items,bill_time,payment='CASH',customer_phone=None,prescription_ref=None):
    try:
        con.execute('BEGIN IMMEDIATE')
        row=con.execute('SELECT store_id FROM stores WHERE code=?',(store_code,)).fetchone()
        if not row: raise BillingError('Unknown store')
        store_id=row[0]; customer_id=None
        if customer_phone is not None:
            row=con.execute('SELECT customer_id FROM customers WHERE phone=?',(customer_phone,)).fetchone()
            if not row: raise BillingError('Unknown customer')
            customer_id=row[0]
        cur=con.execute('INSERT INTO bills(store_id,customer_id,bill_time,payment,prescription_ref) VALUES (?,?,?,?,?)',(store_id,customer_id,bill_time,payment,prescription_ref)); bill_id=cur.lastrowid
        for code,needed in items:
            med=con.execute('SELECT medicine_id FROM medicines WHERE code=?',(code,)).fetchone()
            if not med: raise BillingError(f'Unknown medicine: {code}')
            batches=con.execute('''SELECT ba.batch_id,ba.mrp,st.qty FROM batches ba JOIN stock st ON st.batch_id=ba.batch_id WHERE ba.medicine_id=? AND st.store_id=? AND st.qty>0 AND ba.expiry_date>=date(?) ORDER BY ba.expiry_date,ba.batch_id''',(med[0],store_id,bill_time)).fetchall()
            if sum(x[2] for x in batches)<needed: raise BillingError(f'Not enough stock: {code}')
            remaining=needed
            for batch_id,mrp,qty in batches:
                take=min(remaining,qty)
                if take: con.execute('INSERT INTO bill_items VALUES (?,?,?,?)',(bill_id,batch_id,take,mrp)); remaining-=take
                if remaining==0: break
        con.execute('COMMIT'); return bill_id
    except sqlite3.IntegrityError as e:
        if con.in_transaction: con.execute('ROLLBACK')
        raise BillingError(str(e)) from e
    except Exception:
        if con.in_transaction: con.execute('ROLLBACK')
        raise

def lost_update_demo(db_path):
    a=sqlite3.connect(db_path,isolation_level=None); b=sqlite3.connect(db_path,isolation_level=None)
    for c in (a,b): c.execute('CREATE TABLE IF NOT EXISTS demo_stock(item TEXT PRIMARY KEY,qty INTEGER NOT NULL CHECK(qty>=0))')
    a.execute("INSERT OR REPLACE INTO demo_stock VALUES ('PCM500',5)"); qa=a.execute("SELECT qty FROM demo_stock WHERE item='PCM500'").fetchone()[0]; qb=b.execute("SELECT qty FROM demo_stock WHERE item='PCM500'").fetchone()[0]
    naive_sold=0
    if qa>=3: a.execute("UPDATE demo_stock SET qty=? WHERE item='PCM500'",(qa-3,)); naive_sold+=3
    if qb>=3: b.execute("UPDATE demo_stock SET qty=? WHERE item='PCM500'",(qb-3,)); naive_sold+=3
    naive_final=a.execute("SELECT qty FROM demo_stock WHERE item='PCM500'").fetchone()[0]
    a.execute("UPDATE demo_stock SET qty=5 WHERE item='PCM500'"); safe_sold=0
    for c in (a,b):
        cur=c.execute("UPDATE demo_stock SET qty=qty-3 WHERE item='PCM500' AND qty>=3")
        if cur.rowcount==1: safe_sold+=3
    safe_final=a.execute("SELECT qty FROM demo_stock WHERE item='PCM500'").fetchone()[0]
    a.close(); b.close(); return {'naive_final':naive_final,'naive_units_sold':naive_sold,'safe_final':safe_final,'safe_units_sold':safe_sold}

def dirty_read_demo(db_path):
    a=sqlite3.connect(db_path,isolation_level=None); b=sqlite3.connect(db_path,isolation_level=None)
    a.execute('CREATE TABLE IF NOT EXISTS demo_stock(item TEXT PRIMARY KEY,qty INTEGER NOT NULL CHECK(qty>=0))')
    a.execute("INSERT OR REPLACE INTO demo_stock VALUES ('PCM500',5)"); a.execute('BEGIN'); a.execute("UPDATE demo_stock SET qty=0 WHERE item='PCM500'")
    before=b.execute("SELECT qty FROM demo_stock WHERE item='PCM500'").fetchone()[0]; a.execute('COMMIT'); after=b.execute("SELECT qty FROM demo_stock WHERE item='PCM500'").fetchone()[0]
    a.close(); b.close(); return {'before_commit':before,'after_commit':after}
