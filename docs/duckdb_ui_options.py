#!/usr/bin/env python3
"""
DuckDB UI and Connection Options Demo
Shows different ways to interact with DuckDB including UI options
"""

import duckdb
import subprocess
import sys

def show_ui_options():
    print("=== DuckDB UI and Connection Options ===\n")
    
    print("1. BUILT-IN DUCKDB CLI (Similar to psql):")
    print("   Command: duckdb")
    print("   Features:")
    print("   - Interactive SQL shell")
    print("   - Auto-completion")
    print("   - Command history")
    print("   - Export results")
    print("   - .tables, .schema commands like SQLite\n")
    
    print("2. PYTHON API (What we just used):")
    print("   - Programmatic access")
    print("   - Pandas integration")
    print("   - Full SQL capabilities")
    print("   - In-memory and file-based databases\n")
    
    print("3. EXTERNAL UI TOOLS:")
    print("   a) DBeaver:")
    print("      - Free universal database tool")
    print("      - Install: brew install --cask dbeaver-community")
    print("      - Add DuckDB JDBC driver\n")
    
    print("   b) DataGrip (JetBrains):")
    print("      - Professional IDE with DuckDB support")
    print("      - Commercial product\n")
    
    print("   c) Jupyter Notebooks:")
    print("      - Interactive data analysis")
    print("      - %sql magic commands")
    print("      - Visualization integration\n")
    
    print("4. WEB-BASED OPTIONS:")
    print("   - DuckDB Web Extension (experimental)")
    print("   - Custom Streamlit/Dash apps\n")
    
    print("5. COMPARISON WITH POSTGRES:")
    print("   DuckDB vs PostgreSQL:")
    print("   ✓ DuckDB: Embedded, no server required")
    print("   ✓ DuckDB: Columnar storage, faster analytics")
    print("   ✓ DuckDB: Zero-config, single file")
    print("   ✓ Postgres: Full client-server architecture")
    print("   ✓ Postgres: Multi-user concurrency")
    print("   ✓ Postgres: More advanced features (extensions, etc.)\n")

def demo_cli():
    print("=== Testing DuckDB CLI ===")
    try:
        # Try to run duckdb CLI
        result = subprocess.run(['duckdb', '--version'], 
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print("✓ DuckDB CLI is installed!")
            print(f"Version: {result.stdout.strip()}")
            print("\nTo start interactive mode, run: duckdb")
        else:
            print("✗ DuckDB CLI not found")
            print("To install CLI: brew install duckdb")
    except FileNotFoundError:
        print("✗ DuckDB CLI not installed")
        print("To install: brew install duckdb")
    except subprocess.TimeoutExpired:
        print("✗ Command timed out")

def demo_connection_patterns():
    print("\n=== Connection Pattern Examples ===")
    
    # Pattern 1: Simple connection
    print("\n1. Basic connection:")
    conn = duckdb.connect(':memory:')  # Explicit in-memory
    result = conn.execute("SELECT 'Pattern 1' as pattern").fetchall()
    print(f"   Result: {result}")
    conn.close()
    
    # Pattern 2: Connection with configuration
    print("\n2. Connection with configuration:")
    conn = duckdb.connect(config={
        'memory_limit': '256MB',
        'threads': 2
    })
    result = conn.execute("SELECT current_setting('memory_limit') as limit").fetchall()
    print(f"   Memory limit: {result}")
    conn.close()
    
    # Pattern 3: Multiple connections to same file
    print("\n3. Multiple connections to same database:")
    conn1 = duckdb.connect('multi_test.db')
    conn2 = duckdb.connect('multi_test.db')
    
    conn1.execute("CREATE TABLE test (id INTEGER, value VARCHAR)")
    conn1.execute("INSERT INTO test VALUES (1, 'from_conn1')")
    
    # Both connections can see the data
    result1 = conn1.execute("SELECT * FROM test").fetchall()
    result2 = conn2.execute("SELECT * FROM test").fetchall()
    print(f"   Conn1 sees: {result1}")
    print(f"   Conn2 sees: {result2}")
    
    conn1.close()
    conn2.close()

if __name__ == "__main__":
    show_ui_options()
    demo_cli()
    demo_connection_patterns()
    
    print("\n=== QUICK START SUMMARY ===")
    print("1. Install: pip install duckdb")
    print("2. CLI: duckdb (for interactive SQL)")
    print("3. Python: import duckdb; conn = duckdb.connect()")
    print("4. GUI: Use DBeaver with DuckDB driver")
    print("5. File-based: duckdb.connect('my_data.db')")
    print("6. In-memory: duckdb.connect(':memory:')")
