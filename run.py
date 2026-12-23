"""Build the DuckDB database from the raw CSVs and print the 12 answers. Run: python run.py"""
import re
from pathlib import Path
import duckdb

con = duckdb.connect("zippto.duckdb")
for f in ["sql/01_clean.sql", "sql/02_economics.sql"]:
    con.execute(Path(f).read_text())

for block in re.split(r"^-- (?=Q\d+)", Path("sql/03_questions.sql").read_text(), flags=re.M)[1:]:
    name, query = block.split("\n", 1)
    print(name, "\n", con.execute(query).df().to_string(index=False), "\n")
