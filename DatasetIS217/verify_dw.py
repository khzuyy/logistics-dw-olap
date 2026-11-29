import sqlite3
import sys
import pandas as pd

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

conn = sqlite3.connect('processed_dw/logistics_dw.db')

print("=== Tables in SQLite ===")
tables = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table';", conn)
print(tables)

print("\n=== Sample Joined Query from Fact_Deliveries ===")
query = """
SELECT 
    f.trip_id,
    c.customer_name,
    c.revenue_tier,
    d.driver_full_name,
    d.experience_group,
    t.make AS truck_make,
    f.total_revenue,
    f.operating_profit,
    f.revenue_per_mile,
    f.estimated_delivery_datetime
FROM Fact_Deliveries f
JOIN Dim_Customer c ON f.customer_key = c.customer_key
JOIN Dim_Driver d ON f.driver_key = d.driver_key
JOIN Dim_Truck t ON f.truck_key = t.truck_key
LIMIT 5;
"""
df = pd.read_sql_query(query, conn)
print(df.to_string(index=False))

print("\n=== Dummy Record Verifications ===")
for tbl, col, val in [
    ('Dim_Driver', 'driver_key', -1),
    ('Dim_Truck', 'truck_key', -1),
    ('Dim_Facility', 'facility_key', -1),
    ('Dim_Customer', 'customer_key', -1),
    ('Dim_Time', 'date_key', 19000101)
]:
    res = pd.read_sql_query(f"SELECT * FROM {tbl} WHERE {col} = {val};", conn)
    print(f"[{tbl} Dummy]:\n", res.to_dict(orient='records'))

conn.close()
