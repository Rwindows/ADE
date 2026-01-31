#!/usr/bin/env python3
"""
Clean Database - Wipe LLM Analysis Results
Use this before running a fresh analysis for clean slate approach
"""

import duckdb
import sys

def clean_llm_results():
    """Wipe all LLM analysis results from database"""
    
    print("\n" + "="*50)
    print("DATABASE CLEANUP - LLM Analysis Results")
    print("="*50 + "\n")
    
    # Confirm with user
    response = input("⚠️  This will DELETE all LLM analysis results. Continue? (yes/no): ")
    if response.lower() not in ['yes', 'y']:
        print("\n❌ Cleanup cancelled.\n")
        return
    
    try:
        conn = duckdb.connect('data/ade_database.db')
        
        # Check if table exists
        tables = conn.execute("SHOW TABLES").fetchall()
        table_names = [t[0] for t in tables]
        
        if 'llm_analysis_results' in table_names:
            # Get count before deletion
            count = conn.execute("SELECT COUNT(*) FROM llm_analysis_results").fetchone()[0]
            print(f"\n📊 Found {count} existing LLM analysis records")
            
            # Delete all records
            print("\n🗑️  Deleting all records...")
            conn.execute("DELETE FROM llm_analysis_results")
            print("   ✓ All records deleted")
            
            # Reset sequence
            print("\n🔄 Resetting ID sequence...")
            conn.execute("DROP SEQUENCE IF EXISTS llm_results_seq")
            conn.execute("CREATE SEQUENCE llm_results_seq START 1")
            print("   ✓ Sequence reset")
            
            print("\n✅ Database cleaned successfully!")
            print(f"   Removed: {count} records")
            print("   Ready for fresh analysis\n")
        else:
            print("\n⚠️  Table 'llm_analysis_results' does not exist yet.")
            print("   It will be created on first analysis run.\n")
        
        conn.close()
        
    except Exception as e:
        print(f"\n❌ Error cleaning database: {e}\n")
        sys.exit(1)

def clean_all_analysis_results():
    """Wipe ALL analysis results (LLM + LR + Comparison)"""
    
    print("\n" + "="*50)
    print("DATABASE CLEANUP - ALL Analysis Results")
    print("="*50 + "\n")
    
    # Confirm with user
    response = input("⚠️  This will DELETE ALL analysis results (LLM, LR, Comparison). Continue? (yes/no): ")
    if response.lower() not in ['yes', 'y']:
        print("\n❌ Cleanup cancelled.\n")
        return
    
    try:
        conn = duckdb.connect('data/ade_database.db')
        
        tables_to_clean = [
            'llm_analysis_results',
            'lr_predictions',
            'comparison_results',
            'metrics_analysis'
        ]
        
        total_deleted = 0
        
        for table in tables_to_clean:
            try:
                count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                if count > 0:
                    conn.execute(f"DELETE FROM {table}")
                    print(f"   ✓ Deleted {count} records from {table}")
                    total_deleted += count
            except:
                print(f"   ⚠️  Table {table} does not exist")
        
        print(f"\n✅ Database cleaned successfully!")
        print(f"   Total records removed: {total_deleted}")
        print("   Ready for fresh analysis\n")
        
        conn.close()
        
    except Exception as e:
        print(f"\n❌ Error cleaning database: {e}\n")
        sys.exit(1)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Clean database for fresh analysis')
    parser.add_argument('--all', action='store_true', help='Clean ALL analysis results (LLM + LR + Comparison)')
    
    args = parser.parse_args()
    
    if args.all:
        clean_all_analysis_results()
    else:
        clean_llm_results()
