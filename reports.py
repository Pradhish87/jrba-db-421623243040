# AI-assisted (ChatGPT); review and verify before submission.
# Corrected starter report helpers. Parameterized SQL prevents injection.
import calendar

def find_customers(con,name_part):
    sql="SELECT customer_id,name,phone FROM customers WHERE name LIKE ? COLLATE NOCASE ORDER BY customer_id"
    return con.execute(sql,(f'%{name_part}%',)).fetchall()

def month_revenue(con,store_code,month):
    y,m=(int(x) for x in month.split('-')); first=f'{month}-01'; next_month=f'{y+1:04d}-01-01' if m==12 else f'{y:04d}-{m+1:02d}-01'
    sql="""SELECT COALESCE(SUM(i.qty*i.unit_price),0) FROM bills b JOIN stores s ON s.store_id=b.store_id JOIN bill_items i ON i.bill_id=b.bill_id WHERE s.code=? AND b.bill_time>=? AND b.bill_time<?"""
    return con.execute(sql,(store_code,first,next_month)).fetchone()[0]

def walk_in_bills(con,store_code):
    return con.execute("SELECT COUNT(*) FROM bills b JOIN stores s ON s.store_id=b.store_id WHERE s.code=? AND b.customer_id IS NULL",(store_code,)).fetchone()[0]

def avg_units_per_bill(con,store_code):
    sql="""SELECT ROUND(1.0*SUM(i.qty)/COUNT(DISTINCT b.bill_id),2) FROM bills b JOIN stores s ON s.store_id=b.store_id JOIN bill_items i ON i.bill_id=b.bill_id WHERE s.code=?"""
    return con.execute(sql,(store_code,)).fetchone()[0]

def customer_visits(con,city):
    sql="""SELECT c.customer_id,c.name,COUNT(b.bill_id) visits FROM customers c LEFT JOIN bills b ON b.customer_id=c.customer_id WHERE c.city=? GROUP BY c.customer_id,c.name ORDER BY visits DESC,c.customer_id"""
    return con.execute(sql,(city,)).fetchall()

def store_bill_stats(con):
    sql="""SELECT s.code,COUNT(DISTINCT b.bill_id) bills,COALESCE(SUM(i.qty*i.unit_price),0) revenue FROM stores s LEFT JOIN bills b ON b.store_id=s.store_id LEFT JOIN bill_items i ON i.bill_id=b.bill_id GROUP BY s.store_id ORDER BY s.code"""
    return con.execute(sql).fetchall()
