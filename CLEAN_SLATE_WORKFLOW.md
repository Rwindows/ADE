# Clean Slate Workflow - ADE Analysis

## Overview
This project uses a **clean slate approach** for simplicity and clean data management. Each analysis run replaces previous results, ensuring you always work with the latest data.

---

## How It Works

### Storage Strategy
- **REPLACE on conflict**: When storing results, existing records for the same encounter are deleted first
- **No versioning**: Only the latest analysis is kept
- **Clean data**: No duplicates, no historical runs
- **Simple queries**: No need for `is_latest` flags or `run_id` filters

### Database Behavior
```
Run 1: Analyze 490 encounters → Store 490 records
Run 2: Analyze 490 encounters → Delete old 490, Store new 490 (Total: 490)
Run 3: Analyze 490 encounters → Delete old 490, Store new 490 (Total: 490)
```

**Result:** Database always contains exactly 490 records (one per encounter)

---

## Workflow Steps

### Option 1: Manual Cleanup (Recommended for First Run)

```bash
# Step 1: Clean database (optional, for fresh start)
python clean_database.py

# Step 2: Run full analysis
python run_analysis.py --mode full

# Step 3: Generate comparison report
python generate_comparison_report.py

# Step 4: View report
open comparison_report_*.html
```

### Option 2: Auto-Replace (Current Implementation)

```bash
# Just run analysis - it will auto-replace existing records
python run_analysis.py --mode full

# Generate report
python generate_comparison_report.py
```

---

## Database Cleanup Utility

### Clean LLM Results Only
```bash
python clean_database.py
```

**What it does:**
- Deletes all records from `llm_analysis_results`
- Resets ID sequence
- Keeps LR predictions and other data intact

### Clean ALL Analysis Results
```bash
python clean_database.py --all
```

**What it does:**
- Deletes from `llm_analysis_results`
- Deletes from `lr_predictions`
- Deletes from `comparison_results`
- Deletes from `metrics_analysis`
- Complete fresh start

---

## When to Clean Database

### ✅ Clean When:
- Starting fresh analysis for research paper
- Switching LLM models (e.g., GPT-3.5 → GPT-4o-mini)
- Testing different configurations
- Want to ensure no old data interferes

### ❌ Don't Need to Clean When:
- Re-running same analysis (auto-replaces)
- Fixing a bug and re-running (auto-replaces)
- Just regenerating reports (uses existing data)

---

## File Structure

```
/Users/rahul/Desktop/Publications/ADE/
├── clean_database.py              # Database cleanup utility
├── run_analysis.py                # Main analysis script
├── generate_comparison_report.py  # Report generator
├── data/
│   └── ade_database.db           # DuckDB database
└── systems/
    └── llm_synthesis/
        └── llm_pipeline.py       # LLM analysis (with REPLACE logic)
```

---

## Implementation Details

### REPLACE Strategy in `llm_pipeline.py`

```python
def store_result(self, result: ADEAnalysisResult):
    """Store a single analysis result (replaces existing record for clean slate)"""
    conn = duckdb.connect(self.db_path)
    
    # Delete existing record for this encounter (clean slate approach)
    conn.execute("""
        DELETE FROM llm_analysis_results 
        WHERE encounter_id = ?
    """, [result.encounter_id])
    
    # Insert new record
    conn.execute("""
        INSERT INTO llm_analysis_results (...)
        VALUES (...)
    """, [...])
    
    conn.close()
```

**Benefits:**
- ✅ No duplicates
- ✅ Always latest data
- ✅ Simple queries
- ✅ Clean database

---

## Comparison Report

### Query (Simple - No Versioning)
```sql
SELECT 
    llm.encounter_id,
    llm.ade_detected as llm_ade_detected,
    llm.confidence as llm_confidence,
    llm.nuanced_insights,
    lr.prediction as lr_prediction,
    lr.probability as lr_probability
FROM llm_analysis_results llm
LEFT JOIN lr_predictions lr ON llm.encounter_id = lr.encounter_id
ORDER BY llm.confidence DESC
LIMIT 50
```

**No need for:**
- ❌ `WHERE is_latest = true`
- ❌ `run_id` correlation
- ❌ Version tracking

---

## Research Paper Workflow

### Final Analysis for Paper

```bash
# 1. Clean database for fresh start
python clean_database.py --all

# 2. Run full pipeline (LR + LLM + Comparison)
python run_analysis.py --mode full

# 3. Generate comparison report
python generate_comparison_report.py

# 4. View results
open comparison_report_*.html
```

### Expected Output
- **Database:** 490 LLM records, 490 LR predictions
- **Report:** Markdown + HTML comparison
- **Data:** Clean, no duplicates, ready for paper

---

## Troubleshooting

### "Duplicate records in database"
**Solution:** Run `python clean_database.py` before analysis

### "Old results showing in report"
**Solution:** Re-run `python run_analysis.py --mode full` (auto-replaces)

### "Want to compare different models"
**Solution:** 
1. Run with model A, save report as `report_modelA.html`
2. Clean database: `python clean_database.py`
3. Run with model B, save report as `report_modelB.html`
4. Compare reports manually

---

## Summary

**Clean Slate Approach:**
- ✅ Simple and clean
- ✅ Perfect for research paper
- ✅ No versioning complexity
- ✅ Always latest data
- ✅ Easy to understand and debug

**Trade-offs:**
- ❌ No historical data
- ❌ Can't compare model versions automatically
- ✅ But you don't need these for a research paper!

---

## Next Steps

1. **Clean database:** `python clean_database.py`
2. **Run analysis:** `python run_analysis.py --mode full`
3. **Generate report:** `python generate_comparison_report.py`
4. **Use for paper:** Open HTML report and extract insights

**Ready to run your final analysis!** 🚀
