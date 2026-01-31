#!/usr/bin/env python3
"""
Explore demo.db - Show tables, schema, and data
"""

import duckdb

def explore_database():
    print("=== Exploring demo.db ===\n")
    
    # Connect to the existing database
    conn = duckdb.connect('demo.db')
    
    # Show all tables
    print("1. All tables in database:")
    tables = conn.execute("SHOW TABLES").fetchall()
    for table in tables:
        print(f"   - {table[0]}")
    print()
    
    # Show schema for each table
    print("2. Table schemas:")
    for table in tables:
        table_name = table[0]
        print(f"\n   Table: {table_name}")
        schema = conn.execute(f"DESCRIBE {table_name}").fetchdf()
        print(schema)
    print()
    
    # Show data from each table
    print("3. Table data:")
    for table in tables:
        table_name = table[0]
        print(f"\n   Data from {table_name}:")
        data = conn.execute(f"SELECT * FROM {table_name} LIMIT 10").fetchdf()
        print(data)
        print(f"   Total rows: {conn.execute(f'SELECT COUNT(*) FROM {table_name}').fetchone()[0]}")
    
    # Show database info
    print("\n4. Database information:")
    print(f"   Database file: demo.db")
    import os
    size_mb = os.path.getsize('demo.db') / (1024 * 1024)
    print(f"   File size: {size_mb:.2f} MB")
    
    conn.close()

def interactive_explore():
    print("\n=== Interactive Database Explorer ===")
    print("Type SQL queries or 'quit' to exit")
    
    conn = duckdb.connect('demo.db')
    
    while True:
        try:
            query = input("\nSQL> ").strip()
            
            if query.lower() in ['quit', 'exit', 'q']:
                break
                
            if query.lower() == 'tables':
                query = "SHOW TABLES"
            elif query.lower() == 'schema':
                query = "SHOW ALL TABLES"
            elif query.lower().startswith('describe '):
                # Already a valid query
                pass
            elif not query.lower().startswith(('select', 'show', 'describe', 'with')):
                print("Hint: Try SELECT, SHOW TABLES, or DESCRIBE <table>")
                continue
            
            result = conn.execute(query).fetchdf()
            print(result)
            print(f"\nRows returned: {len(result)}")
            
        except Exception as e:
            print(f"Error: {e}")
    
    conn.close()
    print("Goodbye!")

if __name__ == "__main__":
    explore_database()
    
    # Uncomment for interactive mode
    # interactive_explore()
