"""
ADE Reference Database
External knowledge base of known ADEs using SNOMED-CT codes and drug-condition pairs
This serves as ground truth reference, NOT as model features (to avoid data leakage)
"""

from typing import Dict, List, Set, Tuple

# SNOMED-CT codes for adverse drug reactions and related conditions
# Source: SNOMED International, clinical literature
ADE_SNOMED_CODES = {
    # Direct adverse drug reactions
    '62014003': 'Adverse reaction to drug',
    '281647001': 'Adverse reaction',
    '419511003': 'Propensity to adverse reactions to drug',
    '292044008': 'Adverse reaction to component of drug',
    
    # Drug toxicity
    '75004009': 'Drug toxicity',
    '370901008': 'Serious reportable event associated with product use',
    '213257006': 'Drug-induced disorder',
    
    # Allergic reactions to drugs
    '609328004': 'Allergic disposition (finding)',
    '419076005': 'Allergic reaction',
    '416098002': 'Drug allergy',
    '294505008': 'Allergy to antibiotic',
    
    # Common ADE manifestations
    '73879007': 'Nausea and vomiting',
    '271807003': 'Eruption of skin',
    '247472004': 'Wheal (finding)',
    '271757001': 'Papular eruption',
    '418363000': 'Itching of skin',
    '267036007': 'Dyspnea',
    '404640003': 'Dizziness',
    '25064002': 'Headache',
    '62315008': 'Diarrhea',
    '271825005': 'Respiratory distress',
    
    # Severe ADEs
    '39579001': 'Anaphylactic reaction',
    '41291007': 'Angioedema',
    '402387002': 'Allergic angioedema',
    '195967001': 'Asthma',
    '423341008': 'Toxic epidermal necrolysis',
    '73442001': 'Stevens-Johnson syndrome',
    
    # Drug-induced organ damage
    '235856003': 'Drug-induced liver disorder',
    '236425005': 'Drug-induced nephropathy',
    '128188000': 'Drug-induced hepatitis',
    '90708001': 'Drug-induced kidney disease',
    
    # Hematologic ADEs
    '165517008': 'Drug-induced thrombocytopenia',
    '191283003': 'Drug-induced anemia',
    '413322009': 'Drug-induced neutropenia',
    
    # Cardiovascular ADEs
    '698247007': 'Cardiac arrhythmia',
    '49436004': 'Atrial fibrillation',
    '84114007': 'Heart failure',
    
    # Neurological ADEs
    '91175000': 'Seizure disorder',
    '271594007': 'Syncope',
    '419045004': 'Loss of consciousness',
    
    # Gastrointestinal ADEs
    '409586006': 'Nausea and vomiting',
    '62315008': 'Diarrhea',
    '422587007': 'Nausea',
    '422400008': 'Vomiting',
    '271681002': 'Stomach ache',
}

# Known high-risk drug classes and their common ADEs
# Format: {drug_keyword: [common_ade_conditions]}
DRUG_ADE_PATTERNS = {
    # Anticoagulants
    'warfarin': ['bleeding', 'hemorrhage', 'hematoma', 'bruising'],
    'heparin': ['bleeding', 'hemorrhage', 'thrombocytopenia'],
    'rivaroxaban': ['bleeding', 'hemorrhage'],
    'apixaban': ['bleeding', 'hemorrhage'],
    
    # Antibiotics
    'penicillin': ['allergic reaction', 'rash', 'anaphylaxis', 'diarrhea'],
    'amoxicillin': ['allergic reaction', 'rash', 'diarrhea'],
    'cephalosporin': ['allergic reaction', 'rash'],
    'sulfa': ['allergic reaction', 'rash', 'stevens-johnson'],
    'fluoroquinolone': ['tendon rupture', 'neuropathy'],
    'ciprofloxacin': ['tendon rupture', 'neuropathy'],
    
    # NSAIDs
    'ibuprofen': ['gastric ulcer', 'bleeding', 'kidney injury'],
    'naproxen': ['gastric ulcer', 'bleeding', 'kidney injury'],
    'aspirin': ['bleeding', 'gastric ulcer', 'tinnitus'],
    'diclofenac': ['gastric ulcer', 'liver injury'],
    
    # Opioids
    'morphine': ['respiratory depression', 'constipation', 'nausea'],
    'oxycodone': ['respiratory depression', 'constipation', 'nausea'],
    'fentanyl': ['respiratory depression', 'sedation'],
    'codeine': ['constipation', 'nausea', 'respiratory depression'],
    'hydrocodone': ['respiratory depression', 'constipation', 'nausea'],
    
    # Chemotherapy
    'cisplatin': ['nephrotoxicity', 'ototoxicity', 'neuropathy', 'nausea'],
    'paclitaxel': ['neuropathy', 'neutropenia', 'alopecia'],
    'doxorubicin': ['cardiotoxicity', 'neutropenia'],
    
    # Antihypertensives
    'lisinopril': ['cough', 'angioedema', 'hyperkalemia'],
    'amlodipine': ['edema', 'dizziness', 'flushing'],
    'hydrochlorothiazide': ['hypokalemia', 'hyperglycemia', 'photosensitivity'],
    'metoprolol': ['bradycardia', 'fatigue', 'bronchospasm'],
    
    # Diabetes medications
    'metformin': ['lactic acidosis', 'nausea', 'diarrhea'],
    'insulin': ['hypoglycemia', 'weight gain'],
    'glipizide': ['hypoglycemia'],
    
    # Statins
    'atorvastatin': ['myopathy', 'rhabdomyolysis', 'liver injury'],
    'simvastatin': ['myopathy', 'rhabdomyolysis'],
    
    # Antidepressants
    'sertraline': ['serotonin syndrome', 'bleeding', 'hyponatremia'],
    'fluoxetine': ['serotonin syndrome', 'bleeding'],
    'amitriptyline': ['arrhythmia', 'anticholinergic effects'],
    
    # Anticoagulants/Antiplatelets
    'clopidogrel': ['bleeding', 'thrombotic thrombocytopenic purpura'],
    
    # Corticosteroids
    'prednisone': ['hyperglycemia', 'osteoporosis', 'infection'],
    'dexamethasone': ['hyperglycemia', 'psychosis'],
}

# Condition keywords that suggest ADEs (for text matching)
ADE_CONDITION_KEYWORDS = [
    'adverse', 'reaction', 'allerg', 'toxic', 'poisoning',
    'drug-induced', 'medication-induced', 'iatrogenic',
    'hypersensitivity', 'intolerance', 'side effect',
    'overdose', 'toxicity', 'anaphyla'
]

# Temporal window for ADE detection (days)
# If condition appears within this window after medication start, consider as potential ADE
ADE_TEMPORAL_WINDOW_DAYS = 30

# Exclusion patterns - conditions that are NOT ADEs (treatment targets)
EXCLUSION_PATTERNS = [
    'medication review', 'checkup', 'wellness', 'screening',
    'follow-up', 'routine', 'preventive', 'maintenance',
    'monitoring', 'assessment', 'evaluation'
]


def is_ade_snomed_code(code: str) -> bool:
    """Check if a SNOMED code indicates an ADE"""
    return str(code) in ADE_SNOMED_CODES


def is_ade_condition_text(condition_text: str) -> bool:
    """Check if condition text suggests an ADE using keywords"""
    if not condition_text:
        return False
    
    condition_lower = condition_text.lower()
    
    # Check exclusions first
    for exclusion in EXCLUSION_PATTERNS:
        if exclusion in condition_lower:
            return False
    
    # Check for ADE keywords
    for keyword in ADE_CONDITION_KEYWORDS:
        if keyword in condition_lower:
            return True
    
    return False


def check_drug_condition_pair(medication: str, condition: str) -> bool:
    """
    Check if a medication-condition pair matches known ADE patterns
    
    Args:
        medication: Medication description
        condition: Condition description
    
    Returns:
        True if this is a known ADE pair
    """
    if not medication or not condition:
        return False
    
    med_lower = medication.lower()
    cond_lower = condition.lower()
    
    # Check against known drug-ADE patterns
    for drug_keyword, ade_conditions in DRUG_ADE_PATTERNS.items():
        if drug_keyword in med_lower:
            for ade_condition in ade_conditions:
                if ade_condition in cond_lower:
                    return True
    
    return False


def get_ade_risk_score(
    has_ade_snomed: bool,
    has_ade_text: bool,
    has_known_pair: bool,
    has_temporal_relationship: bool,
    has_allergies: bool,
    medication_count: int,
    age: int
) -> float:
    """
    Calculate ADE risk score based on multiple factors
    
    Returns:
        Risk score between 0 and 1
    """
    score = 0.0
    
    # Strong indicators
    if has_ade_snomed:
        score += 0.40
    if has_known_pair:
        score += 0.30
    if has_ade_text:
        score += 0.20
    
    # Supporting factors
    if has_temporal_relationship:
        score += 0.15
    if has_allergies:
        score += 0.10
    if medication_count >= 5:  # Polypharmacy
        score += 0.10
    if age >= 65:  # Elderly
        score += 0.05
    
    return min(score, 1.0)


def get_reference_summary() -> Dict:
    """Get summary of reference database"""
    return {
        'total_ade_snomed_codes': len(ADE_SNOMED_CODES),
        'total_drug_patterns': len(DRUG_ADE_PATTERNS),
        'total_ade_keywords': len(ADE_CONDITION_KEYWORDS),
        'temporal_window_days': ADE_TEMPORAL_WINDOW_DAYS
    }


if __name__ == "__main__":
    # Print reference summary
    summary = get_reference_summary()
    print("=== ADE Reference Database Summary ===")
    print(f"SNOMED-CT ADE codes: {summary['total_ade_snomed_codes']}")
    print(f"Drug-ADE patterns: {summary['total_drug_patterns']}")
    print(f"ADE keywords: {summary['total_ade_keywords']}")
    print(f"Temporal window: {summary['temporal_window_days']} days")
    
    # Test examples
    print("\n=== Test Examples ===")
    print(f"Is '62014003' an ADE code? {is_ade_snomed_code('62014003')}")
    print(f"Is 'Adverse reaction to drug' an ADE? {is_ade_condition_text('Adverse reaction to drug')}")
    print(f"Is Warfarin-Bleeding a known pair? {check_drug_condition_pair('Warfarin', 'Bleeding')}")
