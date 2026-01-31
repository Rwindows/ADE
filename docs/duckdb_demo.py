#!/usr/bin/env python3
"""
DuckDB Demo - Shows basic usage and connection patterns
"""

import duckdb
import pandas as pd

def main():
    print("=== DuckDB Demo ===")
    
    # 1. In-memory database (like SQLite)
    print("\n1. In-memory database:")
    conn = duckdb.connect()  # Creates in-memory database
    result = conn.execute("SELECT 'Hello DuckDB!' as message").fetchall()
    print(result)
    conn.close()
    
    # 2. File-based database
    print("\n2. File-based database:")
    conn = duckdb.connect('demo.db')  # Creates/opens file database
    
    # Create a table and insert data
    conn.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            name VARCHAR,
            age INTEGER,
            city VARCHAR
        )
    """)
    
    # Insert some sample data
    conn.execute("""
        INSERT INTO users VALUES 
        (1, 'Alice', 30, 'New York'),
        (2, 'Bob', 25, 'San Francisco'),
        (3, 'Charlie', 35, 'Chicago')
    """)
    
    # Query the data
    result = conn.execute("SELECT * FROM users ORDER BY age").fetchall()
    print("Users data:")
    for row in result:
        print(f"  {row}")
    
    # 3. Working with Pandas DataFrames
    print("\n3. Pandas integration:")
    df = pd.DataFrame({
        'product': ['Laptop', 'Mouse', 'Keyboard'],
        'price': [999.99, 25.50, 75.00],
        'category': ['Electronics', 'Accessories', 'Accessories']
    })
    
    # Query DataFrame directly with SQL
    result = conn.execute("SELECT * FROM df WHERE price > 50").fetchdf()
    print("Products over $50:")
    print(result)
    
    # 4. DuckDB SQL features
    print("\n4. Advanced SQL features:")
    
    # Window functions
    result = conn.execute("""
        SELECT 
            name, 
            age, 
            city,
            ROW_NUMBER() OVER (ORDER BY age) as age_rank
        FROM users
    """).fetchdf()
    print("Users with age ranking:")
    print(result)
    
    # JSON support
    conn.execute("""
        CREATE TABLE products (
            id INTEGER,
            details JSON
        )
    """)
    
    conn.execute("""
        INSERT INTO products VALUES 
        (1, '{"name": "Laptop", "specs": {"ram": "16GB", "storage": "512GB SSD"}}'),
        (2, '{"name": "Mouse", "specs": {"type": "wireless", "dpi": "1600"}}')
    """)
    
    result = conn.execute("""
        SELECT 
            details->>'name' as product_name,
            details->'specs'->>'ram' as ram
        FROM products
    """).fetchdf()
    print("JSON query results:")
    print(result)
    
    conn.close()
    
    # 5. Connection string examples
    print("\n5. Connection patterns:")
    print("In-memory: duckdb.connect()")
    print("File-based: duckdb.connect('my_database.db')")
    print("Read-only: duckdb.connect('my_database.db', read_only=True)")
    print("In-memory with config: duckdb.connect(config={'memory_limit': '1GB'})")

if __name__ == "__main__":
    main()
