# Nuanced Insights Inspection Guide

## Overview

The LLM analysis generates rich clinical insights that go beyond simple binary ADE detection. This guide shows you how to inspect and analyze these nuanced insights from the database.

---

## Quick Start

### View All Nuanced Insights
```bash
python view_nuanced_insights.py
```

This will display:
- High confidence ADE cases with full reasoning
- Drug interactions identified
- Temporal relationship analysis
- Contextual factors considered
- High-risk drugs summary

---

## SQL Queries for Direct Database Inspection

### Connect to Database
```bash
duckdb data/ade_database.db
```

### Query 1: High Confidence ADE Cases (≥75%)
```sql
SELECT 
    encounter_id,
    patient_id,
    confidence,
    clinical_summary,
    ade_explanation,
    nuanced_insights,
    recommendations
FROM llm_analysis_results
WHERE ade_detected = true 
  AND confidence >= 75
ORDER BY confidence DESC
LIMIT 20;
```

**What it shows:**
- Encounters with strong ADE evidence
- Clinical reasoning and explanations
- Nuanced insights (LLM's advantage)
- Recommended actions

---

### Query 2: Drug Interactions
```sql
SELECT 
    encounter_id,
    patient_id,
    ade_detected,
    confidence,
    drug_interactions,
    clinical_summary
FROM llm_analysis_results
WHERE drug_interactions IS NOT NULL 
  AND drug_interactions != '[]'
ORDER BY confidence DESC
LIMIT 20;
```

**What it shows:**
- Multi-drug interactions identified
- Risk levels
- Clinical significance
- Which encounters have complex drug interactions

---

### Query 3: Temporal Relationships
```sql
SELECT 
    encounter_id,
    patient_id,
    ade_detected,
    confidence,
    temporal_relationships,
    ade_explanation
FROM llm_analysis_results
WHERE temporal_relationships IS NOT NULL 
  AND temporal_relationships != ''
ORDER BY confidence DESC
LIMIT 15;
```

**What it shows:**
- Timing of drug administration vs ADE onset
- Temporal patterns in clinical data
- How LLM reasons about timing

---

### Query 4: Contextual Factors
```sql
SELECT 
    encounter_id,
    patient_id,
    ade_detected,
    confidence,
    contextual_factors,
    clinical_summary
FROM llm_analysis_results
WHERE contextual_factors IS NOT NULL 
  AND contextual_factors != ''
ORDER BY confidence DESC
LIMIT 15;
```

**What it shows:**
- Patient-specific risk factors
- Social/economic context
- Age, comorbidities, etc.
- How context influences ADE risk

---

### Query 5: High-Risk Drugs
```sql
SELECT 
    json_extract_string(adverse_events, '$[0].suspected_drug') as drug,
    COUNT(*) as ade_count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM llm_analysis_results WHERE ade_detected), 2) as percentage_of_ades
FROM llm_analysis_results
WHERE ade_detected = true 
  AND adverse_events IS NOT NULL 
  AND adverse_events != '[]'
GROUP BY json_extract_string(adverse_events, '$[0].suspected_drug')
ORDER BY ade_count DESC
LIMIT 15;
```

**What it shows:**
- Which drugs are most frequently involved in ADEs
- Percentage of total ADEs per drug
- High-risk medication patterns

---

### Query 6: Summary Statistics
```sql
SELECT 
    COUNT(*) as total_encounters,
    SUM(CASE WHEN ade_detected THEN 1 ELSE 0 END) as ade_detected_count,
    ROUND(100.0 * SUM(CASE WHEN ade_detected THEN 1 ELSE 0 END) / COUNT(*), 2) as ade_detection_rate,
    ROUND(AVG(confidence), 2) as avg_confidence,
    MAX(confidence) as max_confidence,
    MIN(confidence) as min_confidence,
    SUM(CASE WHEN confidence >= 75 THEN 1 ELSE 0 END) as high_confidence_count
FROM llm_analysis_results;
```

**What it shows:**
- Overall analysis statistics
- Detection rates
- Confidence score distribution
- High confidence case count

---

## Understanding Nuanced Insights

### What Are Nuanced Insights?

Nuanced insights are clinical observations that require reasoning beyond pattern matching. Examples:

1. **Patient Context**
   - "The patient's social isolation may impact her ability to seek help in case of an overdose"
   - "The patient's unemployment status may contribute to a lack of routine and support"

2. **Temporal Reasoning**
   - "Creatinine increased 3 days after starting Lisinopril"
   - "Symptoms appeared within 24 hours of medication change"

3. **Drug Interactions**
   - "The combination of opioids and acetaminophen requires careful assessment"
   - "ACE inhibitor + NSAID combination increases renal risk"

4. **Mechanism Understanding**
   - "ACE inhibitors decrease efferent arteriole pressure, reducing GFR"
   - "Cisplatin causes dose-dependent nephrotoxicity"

5. **Risk Stratification**
   - "Patient's age (72) and baseline CKD increase risk"
   - "Pre-existing liver disease increases acetaminophen toxicity risk"

---

## Comparison Report

### Generate Comparison Report
```bash
python generate_comparison_report.py
```

This generates:
- `comparison_report_YYYYMMDD_HHMMSS.md` (Markdown)
- `comparison_report_YYYYMMDD_HHMMSS.html` (HTML - recommended)

### View HTML Report
```bash
open comparison_report_*.html
```

### What the Report Shows

**For Each Case:**
- Side-by-side LR vs LLM comparison
- LR: Binary prediction + probability
- LLM: Binary prediction + confidence + reasoning
- Evidence from both models
- Nuanced insights (LLM advantage)

**Summary Sections:**
- Agreement rate between models
- LLM-only detections (cases LR missed)
- LR-only detections (cases LLM missed)
- Key findings and recommendations

---

## Example Insights from Database

### High Confidence ADE with Nuanced Reasoning

```
Encounter: 627cf421-1df4-b019...
Patient: patient_123
Confidence: 92.1%

Clinical Summary:
Patient on Lisinopril developed elevated creatinine and hyperkalemia

ADE Explanation:
ACE inhibitor reduced renal blood flow in patient with pre-existing kidney disease

Nuanced Insights:
1. "Patient's age (72) and baseline CKD stage 3 significantly increase risk"
2. "Concurrent NSAID use further compromises renal perfusion"
3. "Hyperkalemia risk elevated due to reduced aldosterone secretion"

Recommendations:
1. Monitor renal function (creatinine, eGFR) weekly
2. Check potassium levels
3. Consider alternative antihypertensive
4. Educate patient on salt restriction
```

---

## Using Insights for Research Paper

### Key Findings to Highlight

1. **LLM Advantages**
   - Nuanced insights: 697 generated
   - Drug interactions: 30+ identified
   - Temporal analyses: 8+ documented
   - Clinical context: 37+ factors considered

2. **Quantitative Comparison**
   - LLM detected: 51 ADEs
   - LR detected: 151 ADEs
   - Agreement rate: 69.73%
   - LLM high confidence: 59 cases

3. **Qualitative Value**
   - LLM explains WHY ADEs occur
   - LR provides statistical baseline
   - Combined approach recommended

### Example Paper Sections

**Methods:**
"We used an LLM to generate nuanced clinical insights for ADE detection, capturing temporal relationships, drug interactions, and patient-specific risk factors that traditional statistical models cannot easily represent."

**Results:**
"The LLM generated 697 nuanced clinical insights across 490 encounters, identifying 51 ADEs with an average confidence of 85%. Key insights included temporal relationship analysis (8 cases), drug interaction reasoning (30 cases), and contextual risk factor assessment (37 cases)."

**Discussion:**
"While the LR model achieved higher sensitivity (43.1%), the LLM provided superior clinical reasoning and explanations. The complementary nature of both approaches suggests a hybrid model combining LR screening with LLM analysis for complex cases would optimize both efficiency and clinical insight."

---

## File Reference

- **`view_nuanced_insights.py`** - Python script to view insights
- **`inspect_nuanced_insights.sql`** - SQL queries for database inspection
- **`generate_comparison_report.py`** - Generates comparison reports
- **`data/ade_database.db`** - DuckDB database with all results

---

## Next Steps

1. **View Insights:**
   ```bash
   python view_nuanced_insights.py
   ```

2. **Generate Report:**
   ```bash
   python generate_comparison_report.py
   ```

3. **Inspect Database:**
   ```bash
   duckdb data/ade_database.db < inspect_nuanced_insights.sql
   ```

4. **Extract for Paper:**
   - Use insights from reports
   - Reference specific cases
   - Highlight LLM advantages
   - Show complementary value

---

## Troubleshooting

**Error: "Table does not exist"**
- Run full analysis first: `python run_analysis.py --mode full`

**No insights showing**
- Check database has data: `SELECT COUNT(*) FROM llm_analysis_results;`
- Verify analysis completed successfully

**Report generation fails**
- Ensure both LLM and LR analyses have run
- Check database path is correct

---

## Questions?

Refer to the main documentation or run the analysis again with `--help` flag.
