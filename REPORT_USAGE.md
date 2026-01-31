# Comparison Report Usage Guide

## Overview
The comparison report shows **Logistic Regression vs LLM** results side-by-side with detailed evidence, reasoning, and nuanced insights.

## Generate Reports

### Quick Start
```bash
python generate_comparison_report.py
```

This generates:
- **Markdown report**: `comparison_report_YYYYMMDD_HHMMSS.md`
- **HTML report**: `comparison_report_YYYYMMDD_HHMMSS.html`

### View Reports

**Markdown (terminal):**
```bash
cat comparison_report_*.md | less
```

**HTML (browser):**
```bash
open comparison_report_*.html
```

## Report Contents

### For Each Case, You'll See:

#### 1. **Comparison Overview**
| Metric | LR | LLM |
|--------|----|----|
| ADE Detected | Yes/No | Yes/No |
| Confidence | 87% | 92.1% |
| Agreement | ✓ AGREE | ✓ AGREE |

#### 2. **Logistic Regression Section**
- **Prediction**: Binary (Yes/No)
- **Probability**: Numeric score
- **Evidence**: Feature importance values
- **Limitations**: No reasoning, no explanations

#### 3. **LLM Section**
- **Prediction**: Binary (Yes/No)
- **Confidence**: Numeric score (0-100%)
- **Clinical Summary**: Overview of findings
- **ADE Explanation**: WHY the ADE occurred
- **Adverse Events**: Detailed event descriptions
  - Suspected drug
  - Event description
  - Severity level
  - Evidence from notes
  - Mechanism of action
- **Drug Interactions**: Multi-drug effects
- **Nuanced Insights**: Clinical reasoning (LLM's advantage)
- **Temporal Analysis**: Timing relationships
- **Contextual Factors**: Patient-specific risks
- **Recommendations**: Clinical guidance

## Example Output

### Case 1: Lisinopril-Induced Renal Impairment

**LR Analysis:**
- Prediction: ADE Detected
- Probability: 87%
- Evidence: med_Lisinopril: 0.45, cond_Renal: 0.32

**LLM Analysis:**
- Prediction: ADE Detected
- Confidence: 92.1%
- Summary: Patient on Lisinopril developed elevated creatinine
- Explanation: ACE inhibitor reduced renal blood flow in patient with pre-existing kidney disease
- Mechanism: ACE inhibitors decrease efferent arteriole pressure, reducing GFR
- Temporal: Creatinine increased 3 days after starting Lisinopril
- Recommendation: Monitor renal function, consider alternative antihypertensive

## SQL Queries for Direct Database Inspection

### View All Nuanced Insights
```sql
SELECT 
    encounter_id,
    confidence,
    nuanced_insights,
    ade_explanation
FROM llm_analysis_results
WHERE ade_detected = true
ORDER BY confidence DESC
LIMIT 20;
```

### Compare LLM vs LR Disagreements
```sql
SELECT 
    llm.encounter_id,
    llm.ade_detected as llm_ade,
    llm.confidence as llm_confidence,
    lr.prediction as lr_prediction,
    lr.probability as lr_probability,
    llm.nuanced_insights
FROM llm_analysis_results llm
LEFT JOIN lr_predictions lr ON llm.encounter_id = lr.encounter_id
WHERE llm.ade_detected != lr.prediction;
```

### View Drug Interactions
```sql
SELECT 
    encounter_id,
    drug_interactions,
    ade_explanation
FROM llm_analysis_results
WHERE drug_interactions != '[]'
ORDER BY confidence DESC;
```

## Run Queries

```bash
# Connect to database
duckdb data/ade_database.db

# Run query
SELECT * FROM llm_analysis_results LIMIT 5;
```

## Customization

### Generate Report with More Cases
```python
# Edit generate_comparison_report.py
generate_comparison_report(output_format='markdown', limit=100)  # Change limit
```

### Filter by Confidence
```python
# Add WHERE clause in query
WHERE llm.confidence >= 75
```

## Report Sections Explained

### Executive Summary
- Total cases analyzed
- ADEs detected by each model
- Agreement rate
- Average confidence/probability

### Case-by-Case Comparison
- Individual encounter analysis
- Side-by-side LR vs LLM results
- Detailed evidence and reasoning
- Nuanced insights (LLM advantage)

### Conclusion
- Quantitative comparison
- Qualitative advantages of LLM
- Use case recommendations

## Next Steps

1. **Generate reports**: `python generate_comparison_report.py`
2. **Review HTML report**: Open in browser for best viewing
3. **Inspect specific cases**: Use SQL queries for deep dive
4. **Export for paper**: Use Markdown for LaTeX/Word conversion

## Troubleshooting

**Error: "No such table: llm_analysis_results"**
- Run the full analysis first: `python run_analysis.py --mode full`

**Error: "No such table: lr_predictions"**
- LR analysis hasn't run yet, will show "N/A" for LR data

**Empty report**
- Check database has data: `duckdb data/ade_database.db "SELECT COUNT(*) FROM llm_analysis_results;"`
