#!/usr/bin/env python3
"""
Clean Ground Truth Labels
Removes existing ground truth labels from database and CSV files
Run this before regenerating labels for a new/updated dataset
"""

import duckdb
from pathlib import Path
import os

def clean_ground_truth():
    """Remove existing ground truth labels"""
    print("=" * 60)
    print("Cleaning Ground Truth Labels")
    print("=" * 60)
    
    db_path = "data/ade_database.db"
    csv_path = "data/ade_ground_truth_labels.csv"
    
    # Clean database table
    print("\n1. Cleaning database table...")
    if Path(db_path).exists():
        conn = duckdb.connect(db_path)
        
        # Check if table exists
        table_exists = conn.execute("""
            SELECT COUNT(*) FROM information_schema.tables 
            WHERE table_name = 'ade_ground_truth'
        """).fetchone()[0]
        
        if table_exists:
            # Get count before deletion
            count = conn.execute("SELECT COUNT(*) FROM ade_ground_truth").fetchone()[0]
            print(f"   Found {count:,} existing labels in database")
            
            # Drop the table
            conn.execute("DROP TABLE IF EXISTS ade_ground_truth")
            print("   ✓ Database table 'ade_ground_truth' dropped")
        else:
            print("   No existing table found (nothing to clean)")
        
        conn.close()
    else:
        print(f"   Database not found: {db_path}")
    
    # Clean CSV file
    print("\n2. Cleaning CSV file...")
    if Path(csv_path).exists():
        file_size = Path(csv_path).stat().st_size / (1024 * 1024)  # MB
        print(f"   Found existing CSV file ({file_size:.2f} MB)")
        os.remove(csv_path)
        print(f"   ✓ Deleted {csv_path}")
    else:
        print("   No existing CSV file found")
    
    print("\n" + "=" * 60)
    print("Ground Truth Cleanup Complete!")
    print("=" * 60)
    print("\nYou can now regenerate labels:")
    print("  ./venv/bin/python generate_ground_truth.py")

if __name__ == "__main__":
    clean_ground_truth()
