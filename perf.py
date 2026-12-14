# AI-assisted (ChatGPT); review and verify before submission.
import os,statistics,time
import db
SLOW_QUERIES={
'P1':("SELECT bill_id,bill_time FROM bills WHERE customer_id = ? ORDER BY bill_time",(437,)),
'P2':("""SELECT SUM(i.qty) FROM medicines m JOIN batches b ON b.medicine_id=m.medicine_id JOIN bill_items i ON i.batch_id=b.batch_id WHERE m.code=?""",('PAN40',)),
'P3':("""SELECT COUNT(DISTINCT b.bill_id),SUM(i.qty*i.unit_price) FROM bills b JOIN bill_items i ON i.bill_id=b.bill_id WHERE b.store_id=? AND date(b.bill_time)=?""",(1,'2026-03-15'))}
P3_FIXED=("""SELECT COUNT(DISTINCT b.bill_id),SUM(i.qty*i.unit_price) FROM bills b JOIN bill_items i ON i.bill_id=b.bill_id WHERE b.store_id=? AND b.bill_time>=? AND b.bill_time<?""",(1,'2026-03-15','2026-03-16'))
def query_plan(con,sql,params=()): return [r[3] for r in con.execute('EXPLAIN QUERY PLAN '+sql,params).fetchall()]
def time_query(con,sql,params=(),repeat=7):
    vals=[]
    for _ in range(repeat):
        t=time.perf_counter(); con.execute(sql,params).fetchall(); vals.append((time.perf_counter()-t)*1000)
    return round(statistics.median(vals),3)
def apply_indexes(con,sql_path='indexes.sql'):
    db.run_script(con,sql_path); con.execute('ANALYZE')
def main():
    os.makedirs('out',exist_ok=True); con=db.build_db('out/perf.db')
    before={k:(sql,p,con.execute(sql,p).fetchall(),query_plan(con,sql,p),time_query(con,sql,p)) for k,(sql,p) in SLOW_QUERIES.items()}
    apply_indexes(con); after={}
    for k in ('P1','P2','P3'):
        sql,p=(P3_FIXED if k=='P3' else SLOW_QUERIES[k]); after[k]=(sql,p,con.execute(sql,p).fetchall(),query_plan(con,sql,p),time_query(con,sql,p))
        if before[k][2]!=after[k][2]: raise AssertionError(f'{k} changed result')
    print(f"{'Query':<8}{'Before ms':>12}{'After ms':>12}{'Speed-up':>12}")
    for k in before:
        x,y=before[k][4],after[k][4]; print(f'{k:<8}{x:>12.3f}{y:>12.3f}{(x/y if y else 0):>11.2f}x')
    for k in before:
        print(f'\n{k} before plan:'); print('\n'.join(before[k][3])); print(f'{k} after plan:'); print('\n'.join(after[k][3]))
    print('P3 and P3_FIXED:',before['P3'][2],after['P3'][2]); con.close(); return 0
if __name__=='__main__': raise SystemExit(main())
