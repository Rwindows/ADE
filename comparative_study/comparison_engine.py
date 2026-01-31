"""
Comparison Engine for ADE Detection
Runs both LLM and Logistic Regression systems and compares results
"""

import os
import json
from typing import Dict, List, Optional, Tuple
from datetime import datetime

import duckdb
import pandas as pd
import numpy as np

# Import systems
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from systems.llm_synthesis.pydantic_models import (
    ADEAnalysisResult, 
    ComparisonMetrics
)
from systems.logistic_regression.lr_model import ADELogisticRegression


class ComparisonEngine:
    """Engine to compare LLM synthesis vs Logistic Regression for ADE detection"""
    
    def __init__(self, db_path: str = "data/ade_database.db"):
        """Initialize comparison engine"""
        self.db_path = db_path
        self.llm_results = []
        self.lr_results = None
        self.comparison_metrics = None
    
    def load_llm_results(self) -> List[Dict]:
        """Load LLM analysis results from database"""
        conn = duckdb.connect(self.db_path, read_only=True)
        
        try:
            results = conn.execute("""
                SELECT * FROM llm_analysis_results
                ORDER BY analysis_timestamp DESC
            """).df()
            
            self.llm_results = results.to_dict('records')
            print(f"Loaded {len(self.llm_results)} LLM results")
            
        except Exception as e:
            print(f"No LLM results found: {e}")
            self.llm_results = []
        
        conn.close()
        return self.llm_results
    
    def load_lr_results(self) -> pd.DataFrame:
        """Load logistic regression results from database"""
        conn = duckdb.connect(self.db_path, read_only=True)
        
        try:
            results = conn.execute("""
                SELECT * FROM lr_analysis_results
                ORDER BY run_timestamp DESC
                LIMIT 1
            """).df()
            
            if len(results) > 0:
                self.lr_results = results.iloc[0].to_dict()
                print(f"Loaded LR results from {self.lr_results['run_timestamp']}")
            else:
                print("No LR results found")
                self.lr_results = None
                
        except Exception as e:
            print(f"Error loading LR results: {e}")
            self.lr_results = None
        
        conn.close()
        return self.lr_results
    
    def run_comparison(self) -> ComparisonMetrics:
        """Run comparison between LLM and LR results"""
        print("\n=== Running Comparison Analysis ===\n")
        
        # Load results
        self.load_llm_results()
        self.load_lr_results()
        
        if not self.llm_results:
            print("Warning: No LLM results available for comparison")
        
        if not self.lr_results:
            print("Warning: No LR results available for comparison")
        
        # Calculate comparison metrics
        llm_ade_count = sum(1 for r in self.llm_results if r.get('ade_detected'))
        llm_high_conf = sum(1 for r in self.llm_results if r.get('confidence') == 'high')
        
        lr_metrics = self.lr_results or {}
        lr_precision = lr_metrics.get('precision_score', 0)
        lr_recall = lr_metrics.get('recall_score', 0)
        lr_f1 = lr_metrics.get('f1_score', 0)
        
        # Parse LR predictions
        lr_predictions = json.loads(lr_metrics.get('predictions', '{}')) if lr_metrics else {}
        lr_ade_count = sum(lr_predictions.get('lr_prediction', {}).values()) if lr_predictions else 0
        
        # Calculate agreement (if both have results for same encounters)
        agreement_rate = self._calculate_agreement_rate()
        
        # Count nuanced insights
        nuanced_count = sum(
            len(json.loads(r.get('nuanced_insights', '[]'))) 
            for r in self.llm_results
        )
        
        # Calculate LLM-only and LR-only detections
        llm_only, lr_only = self._calculate_exclusive_detections()
        
        self.comparison_metrics = ComparisonMetrics(
            llm_ade_detected=llm_ade_count,
            llm_high_confidence=llm_high_conf,
            lr_ade_detected=int(lr_ade_count),
            lr_precision=lr_precision,
            lr_recall=lr_recall,
            lr_f1=lr_f1,
            agreement_rate=agreement_rate,
            llm_only_detections=llm_only,
            lr_only_detections=lr_only,
            nuanced_insights_count=nuanced_count,
            clinical_context_additions=nuanced_count  # Approximation
        )
        
        return self.comparison_metrics
    
    def _calculate_agreement_rate(self) -> float:
        """Calculate agreement rate between LLM and LR"""
        if not self.llm_results or not self.lr_results:
            return 0.0
        
        # Get encounter IDs from both
        llm_encounters = {r['encounter_id']: r['ade_detected'] for r in self.llm_results}
        
        lr_predictions = json.loads(self.lr_results.get('predictions', '{}'))
        if not lr_predictions:
            return 0.0
        
        lr_encounter_ids = lr_predictions.get('encounter_id', {})
        lr_preds = lr_predictions.get('lr_prediction', {})
        
        # Find common encounters
        agreements = 0
        total = 0
        
        for idx, enc_id in lr_encounter_ids.items():
            if enc_id in llm_encounters:
                llm_pred = llm_encounters[enc_id]
                lr_pred = lr_preds.get(idx, 0)
                
                if llm_pred == bool(lr_pred):
                    agreements += 1
                total += 1
        
        return agreements / total if total > 0 else 0.0
    
    def _calculate_exclusive_detections(self) -> Tuple[int, int]:
        """Calculate detections exclusive to each method"""
        if not self.llm_results or not self.lr_results:
            return 0, 0
        
        llm_encounters = {r['encounter_id']: r['ade_detected'] for r in self.llm_results}
        
        lr_predictions = json.loads(self.lr_results.get('predictions', '{}'))
        if not lr_predictions:
            return 0, 0
        
        lr_encounter_ids = lr_predictions.get('encounter_id', {})
        lr_preds = lr_predictions.get('lr_prediction', {})
        
        llm_only = 0
        lr_only = 0
        
        for idx, enc_id in lr_encounter_ids.items():
            if enc_id in llm_encounters:
                llm_pred = llm_encounters[enc_id]
                lr_pred = bool(lr_preds.get(idx, 0))
                
                if llm_pred and not lr_pred:
                    llm_only += 1
                elif lr_pred and not llm_pred:
                    lr_only += 1
        
        return llm_only, lr_only
    
    def generate_comparison_report(self) -> str:
        """Generate a detailed comparison report"""
        if not self.comparison_metrics:
            self.run_comparison()
        
        metrics = self.comparison_metrics
        
        report = f"""
=== ADE Detection Comparison Report ===
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Summary Statistics

### Logistic Regression Performance
- ADEs Detected: {metrics.lr_ade_detected}
- Precision: {metrics.lr_precision:.4f}
- Recall: {metrics.lr_recall:.4f}
- F1 Score: {metrics.lr_f1:.4f}

### LLM Synthesis Performance
- ADEs Detected: {metrics.llm_ade_detected}
- High Confidence Detections: {metrics.llm_high_confidence}
- Nuanced Insights Generated: {metrics.nuanced_insights_count}

## Comparison Analysis

### Agreement
- Agreement Rate: {metrics.agreement_rate:.2%}
- LLM-only Detections: {metrics.llm_only_detections}
- LR-only Detections: {metrics.lr_only_detections}

### Key Findings

1. **LLM Advantages**:
   - Generated {metrics.nuanced_insights_count} nuanced clinical insights
   - Detected {metrics.llm_only_detections} ADEs that LR missed
   - Provides clinical context and explanations

2. **LR Advantages**:
   - Fast, deterministic predictions
   - Quantifiable precision/recall metrics
   - No API costs

3. **Complementary Value**:
   - LLM catches cases requiring clinical reasoning
   - LR provides statistical baseline
   - Combined approach recommended for production

## Recommendations

1. Use LR for initial screening (high recall)
2. Apply LLM for nuanced analysis of flagged cases
3. LLM provides value through:
   - Temporal relationship analysis
   - Drug interaction reasoning
   - Patient-specific risk factors
   - Clinical context interpretation

"""
        return report
    
    def save_comparison_results(self):
        """Save comparison results to database"""
        conn = duckdb.connect(self.db_path)
        
        conn.execute("""
            CREATE SEQUENCE IF NOT EXISTS comparison_results_seq START 1
        """)
        
        conn.execute("""
            CREATE TABLE IF NOT EXISTS comparison_results (
                id INTEGER PRIMARY KEY DEFAULT nextval('comparison_results_seq'),
                comparison_timestamp TIMESTAMP,
                llm_ade_detected INTEGER,
                llm_high_confidence INTEGER,
                lr_ade_detected INTEGER,
                lr_precision DOUBLE,
                lr_recall DOUBLE,
                lr_f1 DOUBLE,
                agreement_rate DOUBLE,
                llm_only_detections INTEGER,
                lr_only_detections INTEGER,
                nuanced_insights_count INTEGER,
                report TEXT
            )
        """)
        
        report = self.generate_comparison_report()
        metrics = self.comparison_metrics
        
        conn.execute("""
            INSERT INTO comparison_results (
                comparison_timestamp, llm_ade_detected, llm_high_confidence,
                lr_ade_detected, lr_precision, lr_recall, lr_f1,
                agreement_rate, llm_only_detections, lr_only_detections,
                nuanced_insights_count, report
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            datetime.now(),
            metrics.llm_ade_detected,
            metrics.llm_high_confidence,
            metrics.lr_ade_detected,
            metrics.lr_precision,
            metrics.lr_recall,
            metrics.lr_f1,
            metrics.agreement_rate,
            metrics.llm_only_detections,
            metrics.lr_only_detections,
            metrics.nuanced_insights_count,
            report
        ])
        
        conn.close()
        print("Comparison results saved to database")


def run_full_comparison(
    db_path: str = "data/ade_database.db",
    run_lr: bool = True,
    run_llm: bool = False,  # Requires API key
    save_results: bool = True
) -> Dict:
    """
    Run full comparison analysis
    
    Args:
        db_path: Path to database
        run_lr: Whether to run LR model (if not already run)
        run_llm: Whether to run LLM analysis (requires API key)
        save_results: Whether to save comparison results
    
    Returns:
        Comparison metrics dictionary
    """
    print("=== Full Comparison Analysis ===\n")
    
    # Run LR if needed
    if run_lr:
        print("Running Logistic Regression analysis...")
        from systems.logistic_regression.lr_model import run_lr_analysis
        run_lr_analysis(db_path)
    
    # Run LLM if needed and API key available
    if run_llm and os.getenv("OPENAI_API_KEY"):
        print("\nRunning LLM analysis...")
        from systems.llm_synthesis.llm_pipeline import run_analysis
        run_analysis(db_path, limit=10)
    
    # Run comparison
    engine = ComparisonEngine(db_path)
    metrics = engine.run_comparison()
    
    # Generate and print report
    report = engine.generate_comparison_report()
    print(report)
    
    # Save results
    if save_results:
        engine.save_comparison_results()
    
    return metrics.model_dump()


if __name__ == "__main__":
    results = run_full_comparison(run_llm=False)
    print("\n=== Comparison Complete ===")
