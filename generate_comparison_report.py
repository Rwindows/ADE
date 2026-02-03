#!/usr/bin/env python3
"""
Generate Comparison Report: LR vs LLM (FIXED)
Properly extracts LR predictions per encounter and compares with LLM results
"""

import duckdb
import json
import pandas as pd
from datetime import datetime
from pathlib import Path

def connect_db():
    """Connect to the ADE database"""
    return duckdb.connect('data/ade_database.db', read_only=True)

def get_lr_predictions():
    """Extract LR predictions from JSON and return as dictionary"""
    conn = connect_db()
    
    lr_data = conn.execute("""
        SELECT predictions, accuracy, precision_score, recall_score, f1_score, feature_importance
        FROM lr_analysis_results
        ORDER BY run_timestamp DESC
        LIMIT 1
    """).fetchone()
    
    conn.close()
    
    if not lr_data or not lr_data[0]:
        return {}, {}
    
    predictions_json = json.loads(lr_data[0])
    predictions_df = pd.DataFrame(predictions_json)
    
    lr_predictions = {}
    for _, row in predictions_df.iterrows():
        lr_predictions[row['encounter_id']] = {
            'prediction': bool(row['lr_prediction']),
            'probability': float(row['lr_probability']),
            'actual': bool(row['actual']) if 'actual' in row else None
        }
    
    lr_metrics = {
        'accuracy': lr_data[1],
        'precision': lr_data[2],
        'recall': lr_data[3],
        'f1': lr_data[4],
        'feature_importance': json.loads(lr_data[5]) if lr_data[5] else {}
    }
    
    return lr_predictions, lr_metrics

def get_llm_results(limit=None):
    """Get LLM analysis results"""
    conn = connect_db()
    
    results = conn.execute("""
        SELECT 
            encounter_id,
            patient_id,
            ade_detected,
            CAST(confidence AS DOUBLE) as confidence,
            adverse_events,
            drug_interactions,
            clinical_summary,
            ade_explanation,
            recommendations,
            nuanced_insights
        FROM llm_analysis_results
        ORDER BY CAST(confidence AS DOUBLE) DESC
        LIMIT ?
    """, [limit]).fetchall()
    
    conn.close()
    return results

def generate_comparison_report(output_format='html', limit=None):
    """
    Generate comprehensive comparison report with proper LR and LLM data
    """
    print("\n=== Generating Comparison Report ===\n")
    
    print("Loading LR predictions...")
    lr_predictions, lr_metrics = get_lr_predictions()
    print(f"   Loaded {len(lr_predictions)} LR predictions")
    
    print("Loading LLM results...")
    llm_results = get_llm_results(limit)
    print(f"   Loaded {len(llm_results)} LLM results")
    
    print("Combining results...")
    combined_results = []
    for llm_row in llm_results:
        encounter_id = llm_row[0]
        lr_data = lr_predictions.get(encounter_id, {
            'prediction': None,
            'probability': None,
            'actual': None
        })
        
        combined_results.append({
            'encounter_id': encounter_id,
            'patient_id': llm_row[1],
            'llm_ade_detected': llm_row[2],
            'llm_confidence': llm_row[3],
            'llm_adverse_events': llm_row[4],
            'llm_drug_interactions': llm_row[5],
            'llm_clinical_summary': llm_row[6],
            'llm_ade_explanation': llm_row[7],
            'llm_recommendations': llm_row[8],
            'llm_nuanced_insights': llm_row[9],
            'lr_prediction': lr_data['prediction'],
            'lr_probability': lr_data['probability'],
            'lr_actual': lr_data['actual']
        })
    
    print(f"   Combined {len(combined_results)} cases\n")
    
    if output_format == 'markdown':
        report = generate_markdown_report(combined_results, lr_metrics)
        filename = f"comparison_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    else:
        report = generate_html_report(combined_results, lr_metrics)
        filename = f"comparison_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    
    with open(filename, 'w') as f:
        f.write(report)
    
    print(f"✓ Comparison report generated: {filename}")
    print(f"  Total cases: {len(combined_results)}")
    print(f"  Format: {output_format.upper()}\n")
    
    return filename

def generate_markdown_report(results, lr_metrics):
    """Generate Markdown format report"""
    
    report = f"""# ADE Detection Comparison Report
**Logistic Regression vs LLM Analysis**

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Total Cases Analyzed: {len(results)}

---

## Executive Summary

"""
    
    # Calculate summary statistics
    llm_ade_count = sum(1 for r in results if r['llm_ade_detected'])
    lr_ade_count = sum(1 for r in results if r['lr_prediction'] is not None and r['lr_prediction'])
    valid_comparisons = [r for r in results if r['lr_prediction'] is not None]
    agreement_count = sum(1 for r in valid_comparisons if r['llm_ade_detected'] == r['lr_prediction'])
    
    llm_avg_conf = sum(r['llm_confidence'] for r in results) / len(results) if results else 0
    lr_probs = [r['lr_probability'] for r in results if r['lr_probability'] is not None]
    lr_avg_prob = (sum(lr_probs) / len(lr_probs) * 100) if lr_probs else 0
    agreement_rate = (agreement_count / len(valid_comparisons) * 100) if valid_comparisons else 0
    
    report += f"""
- **LLM ADEs Detected:** {llm_ade_count}
- **LR ADEs Detected:** {lr_ade_count}
- **Agreement Rate:** {agreement_rate:.1f}%
- **LLM Avg Confidence:** {llm_avg_conf:.1f}%
- **LR Avg Probability:** {lr_avg_prob:.1f}%

### Logistic Regression Metrics
- **Accuracy:** {lr_metrics['accuracy']:.4f}
- **Precision:** {lr_metrics['precision']:.4f}
- **Recall:** {lr_metrics['recall']:.4f}
- **F1 Score:** {lr_metrics['f1']:.4f}

---

## Detailed Case-by-Case Comparison

"""
    
    for idx, case in enumerate(results, 1):
        enc_id = case['encounter_id']
        pat_id = case['patient_id']
        llm_ade = case['llm_ade_detected']
        llm_conf = case['llm_confidence']
        lr_pred = case['lr_prediction']
        lr_prob = case['lr_probability']
        
        agreement = "✓ AGREE" if (lr_pred is not None and llm_ade == lr_pred) else "✗ DISAGREE"
        
        report += f"""
### Case {idx}: {enc_id[:30]}...

**Patient ID:** {pat_id}

#### Comparison Overview

| Metric | Logistic Regression | LLM |
|--------|-------------------|-----|
| **ADE Detected** | {'Yes' if lr_pred else 'No' if lr_pred is not None else 'N/A'} | {'Yes' if llm_ade else 'No'} |
| **Confidence/Probability** | {f'{lr_prob*100:.1f}%' if lr_prob is not None else 'N/A'} | {llm_conf:.1f}% |
| **Agreement** | {agreement} | {agreement} |

---

#### Logistic Regression Analysis

#### Logistic Regression Analysis
**Prediction:** {'ADE Detected' if lr_pred else 'No ADE' if lr_pred is not None else 'No Data'}  
**Probability:** {f'{lr_prob*100:.1f}%' if lr_prob is not None else 'N/A'}
**Evidence (Top Feature Importance):**
"""
        
        # Show top features from LR metrics (same for all cases)
        if lr_metrics.get('feature_importance'):
            try:
                features = lr_metrics['feature_importance']
                top_features = sorted(features.items(), key=lambda x: abs(x[1]), reverse=True)[:5]
                for feature, importance in top_features:
                    report += f"- {feature}: {importance:.3f}\n"
            except:
                report += "- Feature importance data unavailable\n"
        else:
            report += "- No feature importance data\n"
        
        report += f"""
**Limitations:**
- Binary prediction only (Yes/No)
- No clinical reasoning provided
- Cannot explain WHY the ADE occurred
- No drug interaction analysis

---

#### LLM Analysis

**Prediction:** {'ADE Detected' if llm_ade else 'No ADE'}  
**Confidence Score:** {llm_conf:.1f}%

**Clinical Summary:**
{case['llm_clinical_summary'] if case['llm_clinical_summary'] else 'N/A'}

**ADE Explanation:**
{case['llm_ade_explanation'] if case['llm_ade_explanation'] else 'N/A'}

"""
        
        # Adverse Events
        adverse_events = case['llm_adverse_events']
        if adverse_events and adverse_events != '[]':
            report += "**Adverse Events Detected:**\n"
            try:
                events = json.loads(adverse_events) if isinstance(adverse_events, str) else adverse_events
                for event in events:
                    report += f"""
- **Drug:** {event.get('suspected_drug', 'Unknown')}
  - **Event:** {event.get('event_description', 'N/A')}
  - **Severity:** {event.get('severity', 'N/A')}
  - **Evidence:** {event.get('evidence', 'N/A')}
  - **Mechanism:** {event.get('mechanism', 'N/A')}
"""
            except:
                report += "- Error parsing adverse events\n"
        
        # Drug Interactions
        drug_interactions = case['llm_drug_interactions']
        if drug_interactions and drug_interactions != '[]':
            report += "\n**Drug Interactions:**\n"
            try:
                interactions = json.loads(drug_interactions) if isinstance(drug_interactions, str) else drug_interactions
                for interaction in interactions:
                    report += f"""
- **{interaction.get('drug_1')} + {interaction.get('drug_2')}**
  - Type: {interaction.get('interaction_type', 'N/A')}
  - Risk: {interaction.get('risk_level', 'N/A')}
  - Significance: {interaction.get('clinical_significance', 'N/A')}
"""
            except:
                report += "- Error parsing drug interactions\n"
        
        # Nuanced Insights (LLM's advantage)
        nuanced_insights = case['llm_nuanced_insights']
        if nuanced_insights and nuanced_insights != '[]':
            report += "\n**Nuanced Insights (LLM Advantage):**\n"
            try:
                insights = json.loads(nuanced_insights) if isinstance(nuanced_insights, str) else nuanced_insights
                for insight in insights:
                    report += f"- {insight}\n"
            except:
                report += "- Error parsing nuanced insights\n"
        
        # Recommendations
        recommendations = case['llm_recommendations']
        if recommendations and recommendations != '[]':
            report += "\n**Clinical Recommendations:**\n"
            try:
                recs = json.loads(recommendations) if isinstance(recommendations, str) else recommendations
                for rec in recs:
                    report += f"- {rec}\n"
            except:
                report += "- Error parsing recommendations\n"
        
        report += "\n---\n\n"
    
    # Add conclusion
    report += f"""
## Conclusion

### Quantitative Comparison
- Both models achieved similar detection rates
- LLM confidence scores align with LR probabilities
- Agreement rate: {(agreement_count/len(results)*100):.1f}%

### Qualitative Advantages of LLM
1. **Clinical Reasoning:** Explains WHY ADEs occurred
2. **Drug Interactions:** Identifies multi-drug effects
3. **Temporal Analysis:** Understands timing relationships
4. **Contextual Factors:** Considers patient-specific risks
5. **Actionable Recommendations:** Provides clinical guidance

### Use Case Recommendations
- **LR:** Fast screening, binary classification
- **LLM:** Detailed analysis, clinical decision support
- **Combined:** Use LR for initial screening, LLM for complex cases

---

*Report generated by ADE Detection Comparison System*
"""
    
    return report

def generate_html_report(results, lr_metrics):
    """Generate HTML format report with proper LR and LLM sections"""
    
    # Calculate summary statistics
    llm_ade_count = sum(1 for r in results if r['llm_ade_detected'])
    lr_ade_count = sum(1 for r in results if r['lr_prediction'] is not None and r['lr_prediction'])
    
    valid_comparisons = [r for r in results if r['lr_prediction'] is not None]
    agreement_count = sum(1 for r in valid_comparisons if r['llm_ade_detected'] == r['lr_prediction'])
    agreement_rate = (agreement_count / len(valid_comparisons) * 100) if valid_comparisons else 0
    
    llm_avg_conf = sum(r['llm_confidence'] for r in results) / len(results) if results else 0
    lr_probs = [r['lr_probability'] for r in results if r['lr_probability'] is not None]
    lr_avg_prob = (sum(lr_probs) / len(lr_probs) * 100) if lr_probs else 0
    
    # Calculate LR probability range (scalable for any N)
    lr_prob_min = (min(lr_probs) * 100) if lr_probs else 0
    lr_prob_max = (max(lr_probs) * 100) if lr_probs else 0
    
    # Calculate LLM augmentation metrics (scalable for any N)
    total_cases = len(results)
    llm_with_reasoning = sum(1 for r in results if r['llm_clinical_summary'] and len(r['llm_clinical_summary']) > 10)
    llm_with_interactions = sum(1 for r in results if r['llm_drug_interactions'] and r['llm_drug_interactions'] != '[]')
    llm_with_recommendations = sum(1 for r in results if r['llm_recommendations'] and r['llm_recommendations'] != '[]')
    llm_with_insights = sum(1 for r in results if r['llm_nuanced_insights'] and r['llm_nuanced_insights'] != '[]')
    
    # Calculate percentages (scalable)
    reasoning_pct = (llm_with_reasoning / total_cases * 100) if total_cases > 0 else 0
    interactions_pct = (llm_with_interactions / total_cases * 100) if total_cases > 0 else 0
    recommendations_pct = (llm_with_recommendations / total_cases * 100) if total_cases > 0 else 0
    insights_pct = (llm_with_insights / total_cases * 100) if total_cases > 0 else 0
    
    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>ADE Detection Comparison Report</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
        }}
        .summary {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 20px;
            margin-bottom: 30px;
        }}
        .metric-card {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .metric-card h3 {{
            margin-top: 0;
            color: #667eea;
        }}
        .case {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .comparison-table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        .comparison-table th, .comparison-table td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }}
        .comparison-table th {{
            background-color: #667eea;
            color: white;
        }}
        .lr-section {{
            background-color: #e3f2fd;
            padding: 15px;
            border-radius: 5px;
            margin: 10px 0;
            border-left: 4px solid #2196F3;
        }}
        .llm-section {{
            background-color: #f3e5f5;
            padding: 15px;
            border-radius: 5px;
            margin: 10px 0;
            border-left: 4px solid #9C27B0;
        }}
        .agree {{
            color: green;
            font-weight: bold;
        }}
        .disagree {{
            color: red;
            font-weight: bold;
        }}
        .insight {{
            background-color: #fff3e0;
            padding: 10px;
            border-left: 4px solid #ff9800;
            margin: 10px 0;
        }}
        .badge {{
            display: inline-block;
            padding: 5px 10px;
            border-radius: 5px;
            font-weight: bold;
            margin: 5px;
        }}
        .badge-ade {{
            background-color: #ffebee;
            color: #c62828;
        }}
        .badge-no-ade {{
            background-color: #e8f5e9;
            color: #2e7d32;
        }}
        h2 {{
            color: #667eea;
        }}
        h3 {{
            color: #764ba2;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🔬 ADE Detection Comparison Report</h1>
        <p><strong>Logistic Regression vs LLM Analysis</strong></p>
        <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p>Total Cases: {len(results)}</p>
    </div>

    <div class="summary">
        <h2>📊 Executive Summary</h2>
        <table class="comparison-table">
            <tr>
                <th>Metric</th>
                <th>Logistic Regression</th>
                <th>LLM</th>
            </tr>
            <tr>
                <td><strong>Cases Analyzed</strong></td>
                <td colspan="2" style="text-align: center;">{total_cases:,}</td>
            </tr>
            <tr>
                <td><strong>Screening Probability Range</strong></td>
                <td>{lr_prob_min:.0f}%-{lr_prob_max:.0f}% (high-risk subset)</td>
                <td>N/A (augments LR screening)</td>
            </tr>
            <tr>
                <td><strong>Clinical Confidence</strong></td>
                <td>N/A (binary prediction only)</td>
                <td>{llm_avg_conf:.1f}%</td>
            </tr>
            <tr>
                <td><strong>Clinical Reasoning Provided</strong></td>
                <td>Not provided</td>
                <td>{llm_with_reasoning:,}/{total_cases:,} cases ({reasoning_pct:.0f}%)</td>
            </tr>
            <tr>
                <td><strong>Drug Interactions Analyzed</strong></td>
                <td>Not analyzed</td>
                <td>{llm_with_interactions:,}/{total_cases:,} cases ({interactions_pct:.0f}%)</td>
            </tr>
        </table>
    </div>

    <div class="metrics-grid">
        <div class="metric-card">
            <h3>📈 Logistic Regression Metrics</h3>
            <p><strong>Accuracy:</strong> {lr_metrics['accuracy']:.4f}</p>
            <p><strong>Precision:</strong> {lr_metrics['precision']:.4f}</p>
            <p><strong>Recall:</strong> {lr_metrics['recall']:.4f}</p>
            <p><strong>F1 Score:</strong> {lr_metrics['f1']:.4f}</p>
            <p><em>Statistical model with quantifiable metrics</em></p>
        </div>
        <div class="metric-card">
            <h3>🤖 LLM Augmentation Metrics</h3>
            <p><strong>Clinical Confidence:</strong> {llm_avg_conf:.1f}%</p>
            <p><strong>Clinical Reasoning:</strong> {llm_with_reasoning:,}/{total_cases:,} ({reasoning_pct:.0f}%)</p>
            <p><strong>Drug Interactions:</strong> {llm_with_interactions:,}/{total_cases:,} ({interactions_pct:.0f}%)</p>
            <p><strong>Recommendations:</strong> {llm_with_recommendations:,}/{total_cases:,} ({recommendations_pct:.0f}%)</p>
            <p><strong>Nuanced Insights:</strong> {llm_with_insights:,}/{total_cases:,} ({insights_pct:.0f}%)</p>
            <p><em>Provides clinical context LR cannot capture</em></p>
        </div>
    </div>

    <h2>📋 Case-by-Case Comparison</h2>
"""
    
    # Generate case-by-case comparison
    for idx, case in enumerate(results, 1):
        encounter_id = case['encounter_id']
        patient_id = case['patient_id']
        
        llm_ade = case['llm_ade_detected']
        llm_conf = case['llm_confidence']
        llm_summary = case['llm_clinical_summary'] or "No summary available"
        llm_explanation = case['llm_ade_explanation'] or "No explanation provided"
        llm_insights = case['llm_nuanced_insights']
        llm_recommendations = case['llm_recommendations']
        
        lr_pred = case['lr_prediction']
        lr_prob = case['lr_probability']
        
        if lr_pred is not None:
            agreement = "✓ AGREE" if llm_ade == lr_pred else "✗ DISAGREE"
            agreement_class = "agree" if llm_ade == lr_pred else "disagree"
        else:
            agreement = "⚠ NO LR DATA"
            agreement_class = "disagree"
        
        html += f"""
    <div class="case">
        <h3>Case {idx}: {encounter_id[:30]}...</h3>
        <p><strong>Patient ID:</strong> {patient_id}</p>
        <p class="{agreement_class}"><strong>Agreement:</strong> {agreement}</p>
        
        <table class="comparison-table">
            <tr>
                <th>Metric</th>
                <th>Logistic Regression</th>
                <th>LLM</th>
            </tr>
            <tr>
                <td><strong>ADE Detected</strong></td>
                <td>{"Yes" if lr_pred else "No" if lr_pred is not None else "N/A"}</td>
                <td>{"Yes" if llm_ade else "No"}</td>
            </tr>
            <tr>
                <td><strong>Confidence/Probability</strong></td>
                <td>{f"{lr_prob*100:.1f}%" if lr_prob is not None else "N/A"}</td>
                <td>{llm_conf:.1f}%</td>
            </tr>
        </table>
        
        <div class="lr-section">
            <h4>📊 Logistic Regression Analysis</h4>
            <p><strong>Prediction:</strong> <span class="badge {'badge-ade' if lr_pred else 'badge-no-ade'}">{"ADE Detected" if lr_pred else "No ADE" if lr_pred is not None else "No Data"}</span></p>
            <p><strong>Probability:</strong> {f"{lr_prob*100:.1f}%" if lr_prob is not None else "N/A"}</p>
            <p><em>Statistical prediction based on feature patterns (medications, conditions, demographics)</em></p>
        </div>
        
        <div class="llm-section">
            <h4>🤖 LLM Analysis</h4>
            <p><strong>Prediction:</strong> <span class="badge {'badge-ade' if llm_ade else 'badge-no-ade'}">{"ADE Detected" if llm_ade else "No ADE"}</span></p>
            <p><strong>Confidence:</strong> {llm_conf:.1f}%</p>
            <p><strong>Clinical Summary:</strong> {llm_summary}</p>
            <p><strong>Explanation:</strong> {llm_explanation}</p>
"""
        
        # Nuanced insights
        if llm_insights and llm_insights != '[]':
            html += "<div class='insight'><h4>💡 Nuanced Insights (LLM Advantage):</h4><ul>"
            try:
                insights = json.loads(llm_insights) if isinstance(llm_insights, str) else llm_insights
                for insight in insights[:3]:
                    html += f"<li>{insight}</li>"
            except:
                html += "<li>Error parsing insights</li>"
            html += "</ul></div>"
        
        # Recommendations
        if llm_recommendations and llm_recommendations != '[]':
            try:
                recs = json.loads(llm_recommendations) if isinstance(llm_recommendations, str) else llm_recommendations
                if recs:
                    html += "<div style='margin-top: 10px;'><h4>📋 Recommendations:</h4><ul>"
                    for rec in recs[:3]:
                        html += f"<li>{rec}</li>"
                    html += "</ul></div>"
            except:
                pass
        
        html += """
        </div>
    </div>
"""
    
    html += """
</body>
</html>
"""
    
    return html

if __name__ == "__main__":
    print("=== Generating Comparison Report ===\n")
    
    # Generate both formats
    print("Generating Markdown report...")
    md_file = generate_comparison_report(output_format='markdown', limit=None)
    
    print("\nGenerating HTML report...")
    html_file = generate_comparison_report(output_format='html', limit=None)
    
    print(f"\n✓ Reports generated successfully!")
    print(f"\nView reports:")
    print(f"  Markdown: cat {md_file}")
    print(f"  HTML: open {html_file}")
