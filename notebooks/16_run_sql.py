import duckdb

# Connect to existing database
con = duckdb.connect("data/zippto.duckdb")

# Read SQL file
with open("sql/business_analysis.sql", "r") as file:
    query = file.read()

# Execute SQL query
result = con.execute(query).df()

print("\n========== SQL RESULT ==========")
print(result)

# Close connection
con.close()