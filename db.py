# AI-assisted (ChatGPT); review and verify before submission.
import calendar, csv, os, sqlite3, sys
from datetime import date

TABLES = ['stores','suppliers','supplier_phones','medicines','batches','purchase_invoices','purchase_lines','stock','customers','bills','bill_items','h1_register']
def connect(db_path):
    con=sqlite3.connect(db_path,isolation_level=None); con.execute('PRAGMA foreign_keys = ON'); return con
def run_script(con,sql_path):
    with open(sql_path,encoding='utf-8') as f: con.executescript(f.read())
def run_queries(con,sql_path='queries.sql'):
    results,name,lines={},None,[]
    with open(sql_path,encoding='utf-8') as f: content=f.read()
    for line in content.splitlines()+['-- name: END']:
        if line.strip().lower().startswith('-- name:'):
            if name and ''.join(lines).strip():
                cur=con.execute('\n'.join(lines)); results[name]=([d[0] for d in cur.description],cur.fetchall())
            name,lines=line.split(':',1)[1].strip(),[]
        else: lines.append(line)
    return results

def clean_register(csv_path):
    out=[]; seen=set()
    with open(csv_path,encoding='utf-8-sig',newline='') as f:
        for raw in csv.DictReader(f):
            r={k:(v or '').strip() for k,v in raw.items()}
            r['store_code']=r['store_code'].upper(); r['schedule']=r['schedule'].upper(); r['supplier_gstin']=r['supplier_gstin'].upper()
            key=(r['supplier_gstin'],r['invoice_no'],r['medicine_code'],r['batch_no'])
            if key in seen: continue
            seen.add(key)
            d,m,y=map(int,r['invoice_date'].split('-')); r['invoice_date']=f'{y:04d}-{m:02d}-{d:02d}'
            m,y=map(int,r['expiry'].split('/')); r['expiry_date']=f'{y:04d}-{m:02d}-{calendar.monthrange(y,m)[1]:02d}'; del r['expiry']
            phones=[]
            for part in r.pop('supplier_phones').replace(',','/').split('/'):
                digits=''.join(c for c in part if c.isdigit())
                if digits and digits not in phones: phones.append(digits)
            r['phones']=phones
            for k in ('pack_size','gst_pct','mrp','qty','rate'): r[k]=int(r[k])
            out.append(r)
    return out

def load_stores_customers(con,data_dir='data'):
    with open(os.path.join(data_dir,'stores.csv'),encoding='utf-8-sig',newline='') as f:
        for i,r in enumerate(csv.DictReader(f),1): con.execute('INSERT INTO stores VALUES (?,?,?,?)',(i,r['store_code'],r['city'],r['opened_on']))
    with open(os.path.join(data_dir,'customers.csv'),encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f): con.execute('INSERT INTO customers VALUES (?,?,?,?,?)',(int(r['customer_id']),r['name'],r['phone'],r['city'],r['joined_on']))

def load_purchases(con,rows):
    suppliers={}; medicines={}; batches={}; invoices={}
    for r in rows:
        gst=r['supplier_gstin']
        if gst not in suppliers:
            cur=con.execute('INSERT INTO suppliers(name,gstin,city) VALUES (?,?,?)',(r['supplier_name'],gst,r['supplier_city'])); suppliers[gst]=cur.lastrowid
        sid=suppliers[gst]
        for p in r['phones']:
            if not con.execute('SELECT 1 FROM supplier_phones WHERE supplier_id=? AND phone=?',(sid,p)).fetchone(): con.execute('INSERT INTO supplier_phones VALUES (?,?)',(sid,p))
        code=r['medicine_code']
        if code not in medicines:
            cur=con.execute('INSERT INTO medicines(code,name,generic_name,schedule,pack_size,gst_pct) VALUES (?,?,?,?,?,?)',(code,r['medicine_name'],r['generic_name'],r['schedule'],r['pack_size'],r['gst_pct'])); medicines[code]=cur.lastrowid
        mid=medicines[code]; bk=(code,r['batch_no'])
        if bk not in batches:
            cur=con.execute('INSERT INTO batches(medicine_id,batch_no,expiry_date,mrp) VALUES (?,?,?,?)',(mid,r['batch_no'],r['expiry_date'],r['mrp'])); batches[bk]=cur.lastrowid
        bid=batches[bk]; ik=(gst,r['invoice_no'])
        if ik not in invoices:
            store_id=con.execute('SELECT store_id FROM stores WHERE code=?',(r['store_code'],)).fetchone()[0]
            cur=con.execute('INSERT INTO purchase_invoices(supplier_id,store_id,invoice_no,invoice_date) VALUES (?,?,?,?)',(sid,store_id,r['invoice_no'],r['invoice_date'])); invoices[ik]=cur.lastrowid
        con.execute('INSERT INTO purchase_lines VALUES (?,?,?,?)',(invoices[ik],bid,r['qty'],r['rate']))

def load_sales(con,data_dir='data'):
    store={r[1]:r[0] for r in con.execute('SELECT store_id,code FROM stores')}
    with open(os.path.join(data_dir,'bills.csv'),encoding='utf-8-sig',newline='') as f:
        con.execute('CREATE TEMP TABLE tmp_bills(bill_id INTEGER,store_code TEXT,customer_id INTEGER,bill_time TEXT,payment TEXT,prescription_ref TEXT)')
        con.executemany('INSERT INTO tmp_bills VALUES (?,?,?,?,?,?)',[(int(r['bill_id']),r['store_code'],int(r['customer_id']) if r['customer_id'].strip() else None,r['bill_time'],r['payment'],r['prescription_ref'] or None) for r in csv.DictReader(f)])
    con.execute('INSERT INTO bills SELECT bill_id,(SELECT store_id FROM stores WHERE code=store_code),customer_id,bill_time,payment,prescription_ref FROM tmp_bills')
    con.execute('DROP TABLE tmp_bills')
    with open(os.path.join(data_dir,'bill_items.csv'),encoding='utf-8-sig',newline='') as f:
        con.execute('CREATE TEMP TABLE tmp_items(bill_id INTEGER,medicine_code TEXT,batch_no TEXT,qty INTEGER,unit_price INTEGER)')
        con.executemany('INSERT INTO tmp_items VALUES (?,?,?,?,?)',[(int(r['bill_id']),r['medicine_code'],r['batch_no'],int(r['qty']),int(r['unit_price'])) for r in csv.DictReader(f)])
    con.execute('''INSERT INTO bill_items SELECT t.bill_id,b.batch_id,t.qty,t.unit_price FROM tmp_items t JOIN medicines m ON m.code=t.medicine_code JOIN batches b ON b.medicine_id=m.medicine_id AND b.batch_no=t.batch_no''')
    con.execute('DROP TABLE tmp_items')

def build_stock(con):
    con.execute('''INSERT INTO stock(store_id,batch_id,qty)
      SELECT pi.store_id,pl.batch_id, SUM(pl.qty)-COALESCE((SELECT SUM(bi.qty) FROM bill_items bi JOIN bills b ON b.bill_id=bi.bill_id WHERE b.store_id=pi.store_id AND bi.batch_id=pl.batch_id),0)
      FROM purchase_lines pl JOIN purchase_invoices pi ON pi.invoice_id=pl.invoice_id GROUP BY pi.store_id,pl.batch_id''')

def build_db(db_path='mullai.db',data_dir='data'):
    if os.path.exists(db_path): os.remove(db_path)
    con=connect(db_path)
    try:
        run_script(con,'schema.sql'); con.execute('BEGIN')
        load_stores_customers(con,data_dir); load_purchases(con,clean_register(os.path.join(data_dir,'purchase_register.csv'))); load_sales(con,data_dir); build_stock(con); con.execute('COMMIT')
        if os.path.exists('logic.sql'): run_script(con,'logic.sql')
        return con
    except Exception:
        if con.in_transaction: con.execute('ROLLBACK')
        con.close(); raise

def table_counts(con): return {t:con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in TABLES}
def main(argv=None):
    argv=sys.argv[1:] if argv is None else argv; con=build_db(argv[0] if argv else 'mullai.db')
    for t,n in table_counts(con).items(): print(f'{t}: {n}')
    print('Units in stock:',con.execute('SELECT COALESCE(SUM(qty),0) FROM stock').fetchone()[0]); con.close(); return 0
if __name__=='__main__': sys.exit(main())
