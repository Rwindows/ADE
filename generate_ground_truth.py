#!/usr/bin/env python3
"""
Generate Ground Truth ADE Labels
Fast SQL-based labeling for datasets of any size
"""

import sys
from pathlib import Path
import time

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from shared.ade_labeling import create_ade_labels_fast
from shared.ade_reference import get_reference_summary

def main():
    """Generate ground truth labels"""
    print("=" * 60)
    print("ADE Ground Truth Label Generation")
    print("=" * 60)
    
    # Show reference database info
    print("\n=== Reference Database ===")
    summary = get_reference_summary()
    for key, value in summary.items():
        print(f"  {key}: {value}")
    
    # Generate labels
    print("\n" + "=" * 60)
    start_time = time.time()
    
    labels_df = create_ade_labels_fast(
        db_path="data/ade_database.db",
        save_to_file=True,
        save_to_db=True
    )
    
    elapsed_time = time.time() - start_time
    
    print("\n" + "=" * 60)
    print("Ground Truth Generation Complete!")
    print("=" * 60)
    print(f"\nProcessing time: {elapsed_time:.1f} seconds ({elapsed_time/60:.1f} minutes)")
    print(f"Speed: {len(labels_df)/elapsed_time:.0f} encounters/second")
    print(f"\nLabels saved to:")
    print(f"  - CSV: data/ade_ground_truth_labels.csv")
    print(f"  - Database: ade_ground_truth table")
    print(f"\nYou can now train models using these labels.")
    print(f"Run: ./venv/bin/python run_analysis.py --mode lr")

if __name__ == "__main__":
    main()
