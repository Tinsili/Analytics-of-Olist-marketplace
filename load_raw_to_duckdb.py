import duckdb
import glob
import os

con = duckdb.connect("data/olist_analytics.duckdb")
con.execute("CREATE SCHEMA IF NOT EXISTS raw;")

csv_files = glob.glob("data/*.csv")

for file_path in csv_files:
    table_name = os.path.splitext(os.path.basename(file_path))[0]
    clean_path = file_path.replace("\\", "/")
    print(f"正在导入: {table_name} ...")
    
    con.execute(f"""
        CREATE OR REPLACE TABLE raw.{table_name} AS 
        SELECT * FROM read_csv_auto('{clean_path}', header=True);
    """)

tables = con.execute("SHOW TABLES FROM raw;").fetchall()
print("\n导入完成！raw schema 下的表：")
for t in tables:
    count = con.execute(f"SELECT COUNT(*) FROM raw.{t[0]}").fetchone()[0]
    print(f" - {t[0]}: {count:,} 行")

con.close()