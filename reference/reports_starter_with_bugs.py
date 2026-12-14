# reports.py - Mullai Medicals report helpers (written by the previous developer)
import calendar


def find_customers(con, name_part):
    """Customers whose name contains name_part (any case).
    Returns a list of (customer_id, name, phone), sorted by customer_id."""
    sql = f"""SELECT customer_id, name, phone FROM customers
              WHERE name LIKE '%{name_part}%' ORDER BY customer_id"""
    return con.execute(sql).fetchall()


def month_revenue(con, store_code, month):
    """Revenue (sum of qty x unit_price) of one store in one month 'YYYY-MM'.
    Bills on every day of the month count, including the last day."""
    y, m = (int(x) for x in month.split("-"))
    first = f"{month}-01"
    last = f"{month}-{calendar.monthrange(y, m)[1]:02d}"
    sql = """SELECT COALESCE(SUM(i.qty * i.unit_price), 0)
             FROM bills b
             JOIN stores s     ON s.store_id = b.store_id
             JOIN bill_items i ON i.bill_id = b.bill_id
             WHERE s.code = ? AND b.bill_time BETWEEN ? AND ?"""
    return con.execute(sql, (store_code, first, last)).fetchone()[0]


def walk_in_bills(con, store_code):
    """Number of bills at a store that have no customer (walk-in customers)."""
    sql = """SELECT COUNT(*)
             FROM bills b JOIN stores s ON s.store_id = b.store_id
             WHERE s.code = ? AND b.customer_id = NULL"""
    return con.execute(sql, (store_code,)).fetchone()[0]


def avg_units_per_bill(con, store_code):
    """Average number of units (sum of qty) per bill at a store, rounded to 2 decimals."""
    sql = """SELECT ROUND(SUM(i.qty) / COUNT(DISTINCT b.bill_id), 2)
             FROM bills b
             JOIN stores s     ON s.store_id = b.store_id
             JOIN bill_items i ON i.bill_id = b.bill_id
             WHERE s.code = ?"""
    return con.execute(sql, (store_code,)).fetchone()[0]


def customer_visits(con, city):
    """(customer_id, name, visits) for EVERY customer of a city.
    Customers with no bills show 0 visits. Sorted by visits (most first), then customer_id."""
    sql = """SELECT c.customer_id, c.name, COUNT(*) AS visits
             FROM customers c
             LEFT JOIN bills b ON b.customer_id = c.customer_id
             WHERE c.city = ?
             GROUP BY c.customer_id
             ORDER BY visits DESC, c.customer_id"""
    return con.execute(sql, (city,)).fetchall()


def store_bill_stats(con):
    """(store code, number of bills, revenue) for every store, sorted by code."""
    sql = """SELECT s.code, COUNT(*) AS bills, SUM(i.qty * i.unit_price) AS revenue
             FROM stores s
             JOIN bills b      ON b.store_id = s.store_id
             JOIN bill_items i ON i.bill_id = b.bill_id
             GROUP BY s.code
             ORDER BY s.code"""
    return con.execute(sql).fetchall()
