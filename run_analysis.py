#!/usr/bin/env python3
"""
Main Entry Point for ADE Detection Analysis
Run LLM synthesis, Logistic Regression, and comparison
"""

import os
import sys
from typing import Optional
import argparse
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from shared.config import get_db_path, ensure_directories
import duckdb
import pandas as pd


def run_lr_only():
    """Run only Logistic Regression analysis"""
    print("=== Running Logistic Regression Analysis ===\n")
    from systems.logistic_regression.lr_model import run_lr_analysis
    
    metrics = run_lr_analysis(
        db_path=get_db_path(),
        save_model=True,
        store_results=True
    )
    
    return metrics


def get_lr_positive_encounter_ids(db_path: str, limit: Optional[int] = None) -> list:
    """Get encounter IDs where LR predicted ADE=1 from test set with sufficient clinical data"""
    conn = duckdb.connect(db_path, read_only=True)
    
    try:
        # Get latest LR predictions
        query = """
            SELECT predictions
            FROM lr_analysis_results
            ORDER BY run_timestamp DESC
            LIMIT 1
        """
        result = conn.execute(query).fetchone()
        
        if not result or not result[0]:
            print("ERROR: No LR predictions found. Run LR model first with: --mode lr")
            conn.close()
            return []
        
        import json
        predictions = json.loads(result[0])
        
        # Extract encounter IDs where LR predicted positive, ranked by LR probability
        lr_preds = predictions.get('lr_prediction', {})
        enc_ids = predictions.get('encounter_id', {})
        lr_probs = (
            predictions.get('lr_probability')
            or predictions.get('lr_prob')
            or predictions.get('probability')
            or {}
        )
        
        lr_positive_ranked: list[tuple[str, float]] = []
        for idx, pred in lr_preds.items():
            if pred != 1:
                continue
            encounter_id = enc_ids.get(idx)
            if not encounter_id:
                continue
            try:
                prob = float(lr_probs.get(idx, 0.0))
            except Exception:
                prob = 0.0
            lr_positive_ranked.append((encounter_id, prob))
        
        lr_positive_ranked.sort(key=lambda x: x[1], reverse=True)
        lr_positive_ids = [enc_id for enc_id, _ in lr_positive_ranked]
        
        # Filter for encounters with sufficient clinical data for LLM analysis
        # This ensures fair comparison - LLM needs clinical text to reason
        placeholders = ','.join(['?' for _ in lr_positive_ids])
        quality_query = f"""
            SELECT encounter_id
            FROM ade_analysis
            WHERE encounter_id IN ({placeholders})
              AND clinical_note IS NOT NULL
              AND LENGTH(clinical_note) >= 50
              AND medications IS NOT NULL
        """
        
        filtered_df = conn.execute(quality_query, lr_positive_ids).df()
        allowed = set(filtered_df['encounter_id'].tolist())
        encounter_ids = [enc_id for enc_id in lr_positive_ids if enc_id in allowed]
        
        if limit:
            encounter_ids = encounter_ids[:limit]
        
        conn.close()
        
        print(f"Found {len(lr_positive_ids)} LR-positive encounters")
        print(f"Filtered to {len(encounter_ids)} with sufficient clinical data (notes ≥50 chars)")
        if len(lr_positive_ranked) > 0 and len(encounter_ids) > 0:
            top_prob = lr_positive_ranked[0][1]
            bottom_prob = next((p for (e, p) in reversed(lr_positive_ranked) if e in allowed), lr_positive_ranked[-1][1])
            print(f"Selected top {len(encounter_ids)} by LR probability (range: {bottom_prob:.3f}–{top_prob:.3f})")
        return encounter_ids
        
    except Exception as e:
        print(f"Error loading LR predictions: {e}")
        conn.close()
        return []


def get_ade_positive_encounter_ids(db_path: str, limit: Optional[int] = None) -> list:
    """Get encounter IDs where ground truth has_ade=1 with explicit clinical evidence"""
    conn = duckdb.connect(db_path, read_only=True)
    
    try:
        # Filter for high-quality ADEs with explicit clinical evidence
        # (SNOMED codes, text keywords, or known drug pairs)
        # This ensures LLM has actual data to analyze
        query = """
            SELECT gt.encounter_id
            FROM ade_ground_truth gt
            INNER JOIN ade_analysis aa ON gt.encounter_id = aa.encounter_id
            WHERE gt.has_ade = 1
              AND (gt.has_ade_snomed = 1 OR gt.has_ade_text = 1 OR gt.has_known_pair = 1)
              AND aa.medications IS NOT NULL
            ORDER BY RANDOM()
        """
        
        if limit:
            query += f" LIMIT {limit}"
        
        df = conn.execute(query).df()
        conn.close()
        
        encounter_ids = df['encounter_id'].tolist()
        print(f"Selected {len(encounter_ids)} high-quality ADE-positive encounters")
        print(f"  (filtered for SNOMED/text/known-pair evidence + medication data)")
        return encounter_ids
        
    except Exception as e:
        print(f"Error loading ADE-positive encounters: {e}")
        conn.close()
        return []


def run_llm_only(limit: Optional[int] = None, test_encounter_ids: Optional[list] = None,
                 lr_positive_only: bool = False, ade_positive_only: bool = False):
    """Run only LLM synthesis analysis"""
    print("=== Running LLM Synthesis Analysis ===\n")
    
    if not os.getenv("OPENAI_API_KEY"):
        print("ERROR: OPENAI_API_KEY environment variable not set")
        print("Set it with: export OPENAI_API_KEY='your-key'")
        return None
    
    # Determine which encounters to analyze
    if lr_positive_only:
        print("Mode: LR-Positive Augmentation")
        print("Analyzing encounters where LR predicted ADE=1\n")
        test_encounter_ids = get_lr_positive_encounter_ids(get_db_path(), limit)
        if not test_encounter_ids:
            return None
    elif ade_positive_only:
        print("Mode: Ground Truth ADE-Positive")
        print("Analyzing encounters where ground truth has_ade=1\n")
        test_encounter_ids = get_ade_positive_encounter_ids(get_db_path(), limit)
        if not test_encounter_ids:
            return None
    
    from systems.llm_synthesis.llm_pipeline import run_analysis
    
    results = run_analysis(
        db_path=get_db_path(),
        limit=limit if not (lr_positive_only or ade_positive_only) else None,
        store_results=True,
        test_encounter_ids=test_encounter_ids
    )
    
    return results


def run_comparison():
    """Run comparison analysis"""
    print("=== Running Comparison Analysis ===\n")
    from comparative_study.comparison_engine import ComparisonEngine
    
    engine = ComparisonEngine(get_db_path())
    metrics = engine.run_comparison()
    report = engine.generate_comparison_report()
    engine.save_comparison_results()
    
    print(report)
    return metrics


def run_metrics_analysis():
    """Run detailed metrics analysis"""
    print("=== Running Metrics Analysis ===\n")
    from comparative_study.metrics_analysis import run_metrics_analysis as analyze
    
    report = analyze(get_db_path())
    print(report)
    return report


def generate_visualizations():
    """Generate all visualization charts"""
    print("=== Generating Visualizations ===\n")
    from comparative_study.visualization import generate_paper_visualizations
    
    generate_paper_visualizations(get_db_path())


def run_full_pipeline(llm_limit: Optional[int] = None, skip_llm: bool = False):
    """Run the complete analysis pipeline"""
    print("=" * 60)
    print("ADE DETECTION: LLM vs LOGISTIC REGRESSION COMPARISON")
    print("=" * 60)
    print()
    
    ensure_directories()
    
    # Step 1: Logistic Regression
    print("\n" + "=" * 40)
    print("STEP 1: LOGISTIC REGRESSION")
    print("=" * 40)
    
    from systems.logistic_regression.lr_model import ADELogisticRegression, run_lr_analysis
    from shared.config import LLM_CONFIG
    
    # Train LR model and get test encounter IDs
    lr_model = ADELogisticRegression(get_db_path())
    lr_metrics = lr_model.train()
    
    # Save and store results
    lr_model.save_model()
    from systems.logistic_regression.lr_model import LRResultStorage
    storage = LRResultStorage(get_db_path())
    storage.store_results(lr_model)
    
    # Get test encounter IDs for LLM comparison
    test_encounter_ids = lr_model.test_encounter_ids if LLM_CONFIG["analyze_test_set_only"] else None
    
    if test_encounter_ids:
        print(f"\n   LR test set: {len(test_encounter_ids)} encounters")
        print(f"   LLM will analyze the same {len(test_encounter_ids)} encounters for fair comparison\n")
    
    # Step 2: LLM Synthesis (if API key available)
    if not skip_llm:
        print("\n" + "=" * 40)
        print("STEP 2: LLM SYNTHESIS")
        print("=" * 40)
        llm_results = run_llm_only(limit=llm_limit, test_encounter_ids=test_encounter_ids)
    else:
        print("\n" + "=" * 40)
        print("STEP 2: LLM SYNTHESIS (SKIPPED)")
        print("=" * 40)
        print("Set OPENAI_API_KEY to enable LLM analysis")
    
    # Step 3: Comparison
    print("\n" + "=" * 40)
    print("STEP 3: COMPARISON ANALYSIS")
    print("=" * 40)
    comparison = run_comparison()
    
    # Step 4: Metrics Analysis
    print("\n" + "=" * 40)
    print("STEP 4: DETAILED METRICS")
    print("=" * 40)
    run_metrics_analysis()
    
    # Step 5: Visualizations
    print("\n" + "=" * 40)
    print("STEP 5: VISUALIZATIONS")
    print("=" * 40)
    generate_visualizations()
    
    print("\n" + "=" * 60)
    print("ANALYSIS COMPLETE")
    print("=" * 60)
    print("\nResults saved to:")
    print("  - Database: data/ade_database.db")
    print("  - Charts: paper/charts/")
    print("\nNext steps:")
    print("  1. Review comparison report")
    print("  2. Analyze LLM nuanced insights")
    print("  3. Write research paper")


def main():
    parser = argparse.ArgumentParser(
        description="ADE Detection: LLM vs Logistic Regression Comparison"
    )
    
    parser.add_argument(
        '--mode',
        choices=['full', 'lr', 'llm', 'compare', 'metrics', 'viz'],
        default='full',
        help='Analysis mode to run'
    )
    
    parser.add_argument(
        '--llm-limit',
        type=int,
        default=10,
        help='Number of encounters to analyze with LLM'
    )
    
    parser.add_argument(
        '--skip-llm',
        action='store_true',
        help='Skip LLM analysis (useful if no API key)'
    )
    
    parser.add_argument(
        '--lr-positive-only',
        action='store_true',
        help='Analyze only encounters where LR predicted ADE=1 (augmentation mode)'
    )
    
    parser.add_argument(
        '--ade-positive-only',
        action='store_true',
        help='Analyze only ground-truth ADE-positive encounters (testing mode)'
    )
    
    args = parser.parse_args()
    
    if args.mode == 'full':
        run_full_pipeline(llm_limit=args.llm_limit, skip_llm=args.skip_llm)
    elif args.mode == 'lr':
        run_lr_only()
    elif args.mode == 'llm':
        run_llm_only(
            limit=args.llm_limit,
            lr_positive_only=args.lr_positive_only,
            ade_positive_only=args.ade_positive_only
        )
    elif args.mode == 'compare':
        run_comparison()
    elif args.mode == 'metrics':
        run_metrics_analysis()
    elif args.mode == 'viz':
        generate_visualizations()


if __name__ == "__main__":
    main()
