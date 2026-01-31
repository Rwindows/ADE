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


def run_llm_only(limit: Optional[int] = None, test_encounter_ids: Optional[list] = None):
    """Run only LLM synthesis analysis"""
    print("=== Running LLM Synthesis Analysis ===\n")
    
    if not os.getenv("OPENAI_API_KEY"):
        print("ERROR: OPENAI_API_KEY environment variable not set")
        print("Set it with: export OPENAI_API_KEY='your-key'")
        return None
    
    from systems.llm_synthesis.llm_pipeline import run_analysis
    
    results = run_analysis(
        db_path=get_db_path(),
        limit=limit,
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
    
    args = parser.parse_args()
    
    if args.mode == 'full':
        run_full_pipeline(llm_limit=args.llm_limit, skip_llm=args.skip_llm)
    elif args.mode == 'lr':
        run_lr_only()
    elif args.mode == 'llm':
        run_llm_only(limit=args.llm_limit)
    elif args.mode == 'compare':
        run_comparison()
    elif args.mode == 'metrics':
        run_metrics_analysis()
    elif args.mode == 'viz':
        generate_visualizations()


if __name__ == "__main__":
    main()
