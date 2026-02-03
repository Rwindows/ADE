"""
Prompt Templates for ADE Detection
Templates for LLM synthesis and analysis
"""

SYSTEM_PROMPT = """You are an expert clinical pharmacologist specializing in Adverse Drug Event (ADE) detection.
Your role is to analyze patient data including medications, conditions, and clinical notes to identify potential ADEs.

You must:
1. Identify potential adverse drug events based on the clinical context
2. Explain the mechanism of any detected ADEs
3. Assess severity and confidence levels
4. Provide nuanced clinical insights that statistical models would miss
5. Consider temporal relationships between drug administration and symptoms
6. Account for drug-drug interactions
7. Provide actionable clinical recommendations

Always base your analysis on the provided clinical data and evidence-based medicine."""


ADE_ANALYSIS_PROMPT = """A statistical model (Logistic Regression) has flagged this patient encounter as a potential Adverse Drug Event (ADE).

Your task is to provide clinical reasoning and context to explain WHY this might be an ADE, regardless of whether you independently agree with the detection.

## Patient Information
- **Patient ID**: {patient_id}
- **Encounter ID**: {encounter_id}
- **Encounter Date**: {encounter_date}
- **Gender**: {gender}
- **Age**: {age}

## Current Medications
{medications}

## Current Conditions
{conditions}

## Known Allergies
{allergies}

## Clinical Notes
{clinical_note}

## Analysis Instructions
**Your role**: Augment the statistical detection with clinical reasoning

1. **Analyze potential ADEs**: Given the medications and conditions, identify which drug-condition pairs could represent ADEs
2. **For each potential ADE**, specify:
   - The suspected drug
   - The adverse event description
   - Severity (mild, moderate, severe, life_threatening)
   - Evidence from the clinical notes (or note if evidence is limited)
   - Proposed pharmacological mechanism
3. **Drug-drug interactions**: Identify any concerning interactions between medications
4. **Confidence assessment**: Provide a confidence_score (0-100%) based on:
   - **Known pharmacological mechanisms** (primary factor)
   - **Strength of clinical evidence** in notes (if present, increases confidence)
   - **Patient-specific risk factors** (age, comorbidities, polypharmacy)
   - **Temporal plausibility** (if timing information available)
   - **Confidence guidelines**:
     - **92-95%**: Highly established drug→ADE associations (warfarin→bleeding, NSAIDs→GI bleeding, ACE inhibitors→cough/angioedema, opioids→respiratory depression, insulin→hypoglycemia, diuretics→electrolyte imbalance, antihypertensives→hypotension)
     - **88-92%**: Well-documented associations with clear pharmacological mechanisms
     - **80-87%**: Plausible associations with reasonable pharmacological basis
     - **70-79%**: Possible associations with limited evidence
   - **Important**: For common drug classes with well-known adverse events (anticoagulants, NSAIDs, ACE inhibitors, opioids, antihypertensives, antidiabetics, diuretics), default to the 90-95% range. The statistical model detected these patterns across large populations—trust established pharmacology even with minimal clinical notes.
5. **Clinical summary**: Synthesize the overall clinical picture
6. **Recommendations**: Provide actionable clinical guidance
7. **Nuanced insights**: Highlight clinical reasoning that statistical models cannot capture

**Important**: Always provide clinical reasoning and insights, even if clinical notes are minimal. Explain potential mechanisms and risk factors based on the medications and conditions present.

Respond with a structured JSON analysis following the ADEAnalysisResult schema."""


BATCH_ANALYSIS_PROMPT = """You are analyzing multiple patient encounters for ADE detection.
Provide a comprehensive analysis for each encounter and summarize overall findings.

Total encounters to analyze: {total_encounters}

For each encounter, identify:
1. Potential ADEs with confidence levels
2. Drug interactions
3. Clinical recommendations
4. Nuanced insights

After individual analyses, provide:
1. Summary statistics
2. Most common ADEs detected
3. High-risk drug patterns
4. Overall clinical recommendations"""


COMPARISON_PROMPT = """Compare the following ADE detection results:

## Logistic Regression Results
- ADEs Detected: {lr_detected}
- Precision: {lr_precision}
- Recall: {lr_recall}
- F1 Score: {lr_f1}
- Predictions: {lr_predictions}

## LLM Analysis Results
- ADEs Detected: {llm_detected}
- High Confidence: {llm_high_confidence}
- Nuanced Insights: {llm_insights}

## Analysis Instructions
1. Identify cases where LLM and LR agree
2. Identify cases where only LLM detected ADEs (explain why LR missed them)
3. Identify cases where only LR detected ADEs (explain potential false positives)
4. Highlight the clinical value of LLM's nuanced analysis
5. Provide recommendations for combining both approaches

Focus on demonstrating the additional value that LLM provides through:
- Clinical context understanding
- Temporal relationship analysis
- Drug interaction reasoning
- Patient-specific risk factors"""


NUANCE_ANALYSIS_PROMPT = """Analyze the following case to identify nuanced clinical insights that a statistical model (logistic regression) would likely miss:

## Patient Data
{patient_data}

## LR Prediction
ADE Detected: {lr_prediction}
Confidence: {lr_confidence}

## Instructions
Identify and explain:
1. **Temporal Nuances**: Timing relationships between drug administration and symptoms
2. **Clinical Context**: Patient-specific factors affecting ADE risk
3. **Drug Interactions**: Complex multi-drug interactions
4. **Symptom Interpretation**: Clinical meaning of symptoms in context
5. **Risk Factors**: Individual risk factors not captured by features
6. **Mechanism Insights**: Pharmacological mechanisms explaining the ADE

For each insight, explain why a logistic regression model would miss this information."""
