"""
Metrics Analysis for ADE Detection Comparison
Calculate and analyze precision, recall, F1, and other metrics
"""

import json
from typing import Dict, List, Tuple, Optional
from datetime import datetime

import duckdb
import pandas as pd
import numpy as np
from sklearn.metrics import (
    precision_score, recall_score, f1_score,
    accuracy_score, confusion_matrix, classification_report,
    roc_auc_score, average_precision_score
)


class MetricsAnalyzer:
    """Analyze and compare metrics between LLM and LR approaches"""
    
    def __init__(self, db_path: str = "data/ade_database.db"):
        """Initialize metrics analyzer"""
        self.db_path = db_path
        self.lr_metrics = {}
        self.llm_metrics = {}
        self.comparison_data = None
    
    def load_lr_metrics(self) -> Dict:
        """Load logistic regression metrics from database"""
        conn = duckdb.connect(self.db_path)
        
        try:
            result = conn.execute("""
                SELECT 
                    accuracy, precision_score, recall_score, f1_score,
                    roc_auc, cv_f1_mean, cv_f1_std, confusion_matrix,
                    predictions
                FROM lr_analysis_results
                ORDER BY run_timestamp DESC
                LIMIT 1
            """).df()
            
            if len(result) > 0:
                row = result.iloc[0]
                self.lr_metrics = {
                    'accuracy': row['accuracy'],
                    'precision': row['precision_score'],
                    'recall': row['recall_score'],
                    'f1': row['f1_score'],
                    'roc_auc': row['roc_auc'],
                    'cv_f1_mean': row['cv_f1_mean'],
                    'cv_f1_std': row['cv_f1_std'],
                    'confusion_matrix': json.loads(row['confusion_matrix']),
                    'predictions': json.loads(row['predictions'])
                }
        except Exception as e:
            print(f"Error loading LR metrics: {e}")
        
        conn.close()
        return self.lr_metrics
    
    def load_llm_metrics(self) -> Dict:
        """Load and calculate LLM metrics from database"""
        conn = duckdb.connect(self.db_path)
        
        try:
            results = conn.execute("""
                SELECT 
                    encounter_id,
                    ade_detected,
                    confidence,
                    nuanced_insights
                FROM llm_analysis_results
            """).df()
            
            if len(results) > 0:
                total = len(results)
                ade_detected = results['ade_detected'].sum()
                high_conf = (results['confidence'] == 'high').sum()
                
                # Count nuanced insights
                nuanced_count = sum(
                    len(json.loads(n)) if n else 0 
                    for n in results['nuanced_insights']
                )
                
                self.llm_metrics = {
                    'total_analyzed': total,
                    'ade_detected': int(ade_detected),
                    'ade_rate': ade_detected / total if total > 0 else 0,
                    'high_confidence_count': int(high_conf),
                    'high_confidence_rate': high_conf / total if total > 0 else 0,
                    'nuanced_insights_total': nuanced_count,
                    'avg_insights_per_case': nuanced_count / total if total > 0 else 0
                }
        except Exception as e:
            print(f"Error loading LLM metrics: {e}")
        
        conn.close()
        return self.llm_metrics
    
    def calculate_comparison_metrics(self) -> pd.DataFrame:
        """Calculate side-by-side comparison metrics"""
        self.load_lr_metrics()
        self.load_llm_metrics()
        
        # Create comparison dataframe
        metrics_data = {
            'Metric': [
                'Total Cases Analyzed',
                'ADEs Detected',
                'Detection Rate',
                'Precision',
                'Recall',
                'F1 Score',
                'ROC AUC',
                'High Confidence Detections',
                'Nuanced Insights Generated',
                'Cross-Validation F1'
            ],
            'Logistic Regression': [
                self.lr_metrics.get('predictions', {}).get('encounter_id', {}).__len__() if self.lr_metrics else 0,
                sum(self.lr_metrics.get('predictions', {}).get('lr_prediction', {}).values()) if self.lr_metrics else 0,
                f"{self.lr_metrics.get('recall', 0):.2%}",
                f"{self.lr_metrics.get('precision', 0):.4f}",
                f"{self.lr_metrics.get('recall', 0):.4f}",
                f"{self.lr_metrics.get('f1', 0):.4f}",
                f"{self.lr_metrics.get('roc_auc', 0):.4f}",
                'N/A',
                'N/A',
                f"{self.lr_metrics.get('cv_f1_mean', 0):.4f} (+/- {self.lr_metrics.get('cv_f1_std', 0):.4f})"
            ],
            'LLM Synthesis': [
                self.llm_metrics.get('total_analyzed', 0),
                self.llm_metrics.get('ade_detected', 0),
                f"{self.llm_metrics.get('ade_rate', 0):.2%}",
                'Qualitative',
                'Qualitative',
                'Qualitative',
                'N/A',
                self.llm_metrics.get('high_confidence_count', 0),
                self.llm_metrics.get('nuanced_insights_total', 0),
                'N/A'
            ]
        }
        
        self.comparison_data = pd.DataFrame(metrics_data)
        return self.comparison_data
    
    def calculate_agreement_metrics(self) -> Dict:
        """Calculate agreement metrics between LLM and LR"""
        if not self.lr_metrics or not self.llm_metrics:
            self.load_lr_metrics()
            self.load_llm_metrics()
        
        # Load both predictions
        conn = duckdb.connect(self.db_path)
        
        try:
            llm_preds = conn.execute("""
                SELECT encounter_id, ade_detected
                FROM llm_analysis_results
            """).df()
            
            lr_preds_raw = self.lr_metrics.get('predictions', {})
            
            if not lr_preds_raw or llm_preds.empty:
                return {'agreement_rate': 0, 'cohen_kappa': 0}
            
            # Convert LR predictions to dataframe
            lr_df = pd.DataFrame({
                'encounter_id': list(lr_preds_raw.get('encounter_id', {}).values()),
                'lr_prediction': list(lr_preds_raw.get('lr_prediction', {}).values())
            })
            
            # Merge on encounter_id
            merged = llm_preds.merge(lr_df, on='encounter_id', how='inner')
            
            if len(merged) == 0:
                return {'agreement_rate': 0, 'cohen_kappa': 0}
            
            # Calculate agreement
            merged['agree'] = merged['ade_detected'] == merged['lr_prediction'].astype(bool)
            agreement_rate = merged['agree'].mean()
            
            # Calculate Cohen's Kappa
            from sklearn.metrics import cohen_kappa_score
            kappa = cohen_kappa_score(
                merged['ade_detected'].astype(int),
                merged['lr_prediction'].astype(int)
            )
            
            return {
                'agreement_rate': agreement_rate,
                'cohen_kappa': kappa,
                'total_compared': len(merged),
                'agreements': merged['agree'].sum(),
                'disagreements': (~merged['agree']).sum()
            }
            
        except Exception as e:
            print(f"Error calculating agreement: {e}")
            return {'agreement_rate': 0, 'cohen_kappa': 0}
        finally:
            conn.close()
    
    def analyze_llm_advantages(self) -> Dict:
        """Analyze where LLM provides advantages over LR"""
        conn = duckdb.connect(self.db_path)
        
        advantages = {
            'nuanced_insights': [],
            'temporal_analysis': [],
            'drug_interactions': [],
            'clinical_context': []
        }
        
        try:
            results = conn.execute("""
                SELECT 
                    encounter_id,
                    nuanced_insights,
                    adverse_events,
                    drug_interactions,
                    ade_explanation
                FROM llm_analysis_results
                WHERE ade_detected = true
            """).df()
            
            for _, row in results.iterrows():
                # Parse nuanced insights
                insights = json.loads(row['nuanced_insights']) if row['nuanced_insights'] else []
                advantages['nuanced_insights'].extend(insights)
                
                # Parse drug interactions
                interactions = json.loads(row['drug_interactions']) if row['drug_interactions'] else []
                advantages['drug_interactions'].extend(interactions)
                
                # Check for temporal analysis in explanation
                explanation = row['ade_explanation'] or ''
                if any(word in explanation.lower() for word in ['temporal', 'timing', 'after', 'before', 'following']):
                    advantages['temporal_analysis'].append({
                        'encounter_id': row['encounter_id'],
                        'explanation': explanation[:200]
                    })
                
                # Check for clinical context
                if any(word in explanation.lower() for word in ['context', 'history', 'patient', 'risk factor']):
                    advantages['clinical_context'].append({
                        'encounter_id': row['encounter_id'],
                        'explanation': explanation[:200]
                    })
            
        except Exception as e:
            print(f"Error analyzing LLM advantages: {e}")
        finally:
            conn.close()
        
        return {
            'total_nuanced_insights': len(advantages['nuanced_insights']),
            'total_drug_interactions': len(advantages['drug_interactions']),
            'temporal_analyses': len(advantages['temporal_analysis']),
            'clinical_context_additions': len(advantages['clinical_context']),
            'sample_insights': advantages['nuanced_insights'][:5],
            'sample_interactions': advantages['drug_interactions'][:5]
        }
    
    def generate_metrics_report(self) -> str:
        """Generate comprehensive metrics report"""
        comparison = self.calculate_comparison_metrics()
        agreement = self.calculate_agreement_metrics()
        llm_advantages = self.analyze_llm_advantages()
        
        report = f"""
=== ADE Detection Metrics Analysis Report ===
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Side-by-Side Comparison

{comparison.to_string(index=False)}

## Agreement Analysis

- Total Cases Compared: {agreement.get('total_compared', 0)}
- Agreement Rate: {agreement.get('agreement_rate', 0):.2%}
- Cohen's Kappa: {agreement.get('cohen_kappa', 0):.4f}
- Agreements: {agreement.get('agreements', 0)}
- Disagreements: {agreement.get('disagreements', 0)}

## LLM Advantages Over Logistic Regression

### Quantitative
- Nuanced Insights Generated: {llm_advantages['total_nuanced_insights']}
- Drug Interactions Identified: {llm_advantages['total_drug_interactions']}
- Temporal Analyses: {llm_advantages['temporal_analyses']}
- Clinical Context Additions: {llm_advantages['clinical_context_additions']}

### Qualitative
LLM provides value through:
1. **Clinical Reasoning**: Explains WHY an ADE might occur
2. **Temporal Analysis**: Considers timing of drug administration
3. **Drug Interactions**: Identifies complex multi-drug effects
4. **Patient Context**: Accounts for individual risk factors
5. **Mechanism Explanation**: Provides pharmacological reasoning

### Sample Nuanced Insights
{chr(10).join(f"- {insight}" for insight in llm_advantages['sample_insights'][:3]) or "No insights available"}

## Key Findings

1. **LR Strengths**: Quantifiable metrics, fast, deterministic
2. **LLM Strengths**: Nuanced analysis, clinical reasoning, explanations
3. **Recommendation**: Use LR for screening, LLM for detailed analysis

"""
        return report
    
    def save_metrics_to_database(self):
        """Save metrics analysis to database"""
        conn = duckdb.connect(self.db_path)
        
        conn.execute("""
            CREATE SEQUENCE IF NOT EXISTS metrics_analysis_seq START 1
        """)
        
        conn.execute("""
            CREATE TABLE IF NOT EXISTS metrics_analysis (
                id INTEGER PRIMARY KEY DEFAULT nextval('metrics_analysis_seq'),
                analysis_timestamp TIMESTAMP,
                lr_metrics JSON,
                llm_metrics JSON,
                agreement_metrics JSON,
                llm_advantages JSON,
                report TEXT
            )
        """)
        
        report = self.generate_metrics_report()
        agreement = self.calculate_agreement_metrics()
        llm_advantages = self.analyze_llm_advantages()
        
        conn.execute("""
            INSERT INTO metrics_analysis (
                analysis_timestamp, lr_metrics, llm_metrics,
                agreement_metrics, llm_advantages, report
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, [
            datetime.now(),
            json.dumps(self.lr_metrics, default=str),
            json.dumps(self.llm_metrics, default=str),
            json.dumps(agreement, default=str),
            json.dumps(llm_advantages, default=str),
            report
        ])
        
        conn.close()
        print("Metrics analysis saved to database")


def run_metrics_analysis(db_path: str = "data/ade_database.db") -> str:
    """Run full metrics analysis and return report"""
    analyzer = MetricsAnalyzer(db_path)
    report = analyzer.generate_metrics_report()
    analyzer.save_metrics_to_database()
    return report


if __name__ == "__main__":
    report = run_metrics_analysis()
    print(report)
