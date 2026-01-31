#!/usr/bin/env python3
"""
Simple ADE Database Query Tool
Quick access to common queries and custom SQL
"""

import duckdb
import sys

def connect_db():
    """Connect to the ADE database."""
    return duckdb.connect('ade_database.db')

def show_menu():
    """Display query menu."""
    print("\n=== ADE Database Query Tool ===")
    print("1. Show all tables")
    print("2. Patient summary")
    print("3. Medication summary")
    print("4. Find patient by name")
    print("5. Encounters with polypharmacy (3+ meds)")
    print("6. Patients with allergies")
    print("7. Recent encounters (last 30 days)")
    print("8. Custom SQL query")
    print("9. Export data to CSV")
    print("0. Exit")
    print()

def query_1_tables(conn):
    """Show all tables."""
    result = conn.execute("""
        SELECT table_name, table_type 
        FROM information_schema.tables 
        WHERE table_schema = 'main'
        ORDER BY table_type, table_name
    """).df()
    print("\nAvailable Tables and Views:")
    print(result.to_string(index=False))

def query_2_patient_summary(conn):
    """Patient summary statistics."""
    result = conn.execute("""
        SELECT 
            COUNT(*) as total_patients,
            COUNT(CASE WHEN GENDER = 'M' THEN 1 END) as male,
            COUNT(CASE WHEN GENDER = 'F' THEN 1 END) as female,
            ROUND(AVG(DATE_DIFF('year', BIRTHDATE, CURRENT_DATE)), 1) as avg_age,
            COUNT(DISTINCT RACE) as unique_races
        FROM patients
    """).df()
    print("\nPatient Summary:")
    print(result.to_string(index=False))

def query_3_medication_summary(conn):
    """Top medications."""
    result = conn.execute("""
        SELECT 
            DESCRIPTION as medication,
            COUNT(*) as prescriptions,
            COUNT(DISTINCT PATIENT) as patients
        FROM medications
        WHERE DESCRIPTION IS NOT NULL
        GROUP BY DESCRIPTION
        ORDER BY prescriptions DESC
        LIMIT 15
    """).df()
    print("\nTop 15 Medications:")
    print(result.to_string(index=False))

def query_4_find_patient(conn):
    """Find patient by name."""
    search = input("Enter patient name (or part of name): ").strip()
    result = conn.execute(f"""
        SELECT 
            Id as patient_id,
            FIRST || ' ' || LAST as name,
            GENDER,
            BIRTHDATE,
            RACE,
            ETHNICITY
        FROM patients
        WHERE LOWER(FIRST || ' ' || LAST) LIKE LOWER('%{search}%')
    """).df()
    
    if len(result) == 0:
        print(f"\nNo patients found matching '{search}'")
    else:
        print(f"\nFound {len(result)} patient(s):")
        print(result.to_string(index=False))
        
        if len(result) == 1:
            show_patient = input("\nShow full patient history? (y/n): ").strip().lower()
            if show_patient == 'y':
                patient_id = result.iloc[0]['patient_id']
                history = conn.execute(f"""
                    SELECT 
                        encounter_date,
                        encounter_description,
                        medications,
                        conditions
                    FROM ade_analysis
                    WHERE patient_id = '{patient_id}'
                    ORDER BY encounter_date DESC
                    LIMIT 10
                """).df()
                print("\nRecent Encounters:")
                print(history.to_string(index=False))

def query_5_polypharmacy(conn):
    """Encounters with multiple medications."""
    result = conn.execute("""
        SELECT 
            e.Id as encounter_id,
            p.FIRST || ' ' || p.LAST as patient_name,
            DATE(e.START) as date,
            COUNT(DISTINCT m.DESCRIPTION) as med_count,
            STRING_AGG(DISTINCT m.DESCRIPTION, '; ') as medications
        FROM encounters e
        JOIN patients p ON e.PATIENT = p.Id
        JOIN medications m ON e.Id = m.ENCOUNTER
        GROUP BY e.Id, p.FIRST, p.LAST, e.START
        HAVING COUNT(DISTINCT m.DESCRIPTION) >= 3
        ORDER BY med_count DESC
        LIMIT 10
    """).df()
    print("\nTop 10 Polypharmacy Cases:")
    print(result.to_string(index=False))

def query_6_allergies(conn):
    """Patients with allergies."""
    result = conn.execute("""
        SELECT 
            p.FIRST || ' ' || p.LAST as patient_name,
            STRING_AGG(DISTINCT a.DESCRIPTION, '; ') as allergies,
            COUNT(DISTINCT m.DESCRIPTION) as current_medications
        FROM patients p
        JOIN allergies a ON p.Id = a.PATIENT
        LEFT JOIN medications m ON p.Id = m.PATIENT AND m.STOP IS NULL
        GROUP BY p.Id, p.FIRST, p.LAST
    """).df()
    print("\nPatients with Allergies:")
    print(result.to_string(index=False))

def query_7_recent_encounters(conn):
    """Recent encounters."""
    result = conn.execute("""
        SELECT 
            patient_name,
            encounter_date,
            encounter_description,
            medications,
            conditions
        FROM ade_analysis
        WHERE encounter_date >= CURRENT_DATE - INTERVAL '30 days'
        ORDER BY encounter_date DESC
        LIMIT 20
    """).df()
    print(f"\nRecent Encounters (last 30 days): {len(result)} found")
    print(result.to_string(index=False))

def query_8_custom(conn):
    """Execute custom SQL."""
    print("\nEnter SQL query (or 'cancel' to go back):")
    print("Example: SELECT * FROM ade_analysis LIMIT 5")
    query = input("SQL> ").strip()
    
    if query.lower() == 'cancel':
        return
    
    try:
        result = conn.execute(query).df()
        print(f"\nQuery returned {len(result)} rows:")
        print(result.to_string(index=False))
    except Exception as e:
        print(f"\nError executing query: {e}")

def query_9_export(conn):
    """Export data to CSV."""
    print("\nExport Options:")
    print("1. All ADE analysis data")
    print("2. Medication encounters")
    print("3. Custom query")
    
    choice = input("Select option (1-3): ").strip()
    filename = input("Output filename (e.g., export.csv): ").strip()
    
    if not filename.endswith('.csv'):
        filename += '.csv'
    
    try:
        if choice == '1':
            conn.execute(f"""
                COPY (SELECT * FROM ade_analysis) 
                TO '{filename}' (HEADER, DELIMITER ',')
            """)
        elif choice == '2':
            conn.execute(f"""
                COPY (SELECT * FROM medication_encounters) 
                TO '{filename}' (HEADER, DELIMITER ',')
            """)
        elif choice == '3':
            query = input("Enter SQL query: ").strip()
            conn.execute(f"""
                COPY ({query}) 
                TO '{filename}' (HEADER, DELIMITER ',')
            """)
        else:
            print("Invalid option")
            return
        
        print(f"\n✓ Data exported to {filename}")
    except Exception as e:
        print(f"\nError exporting data: {e}")

def main():
    """Main query loop."""
    conn = connect_db()
    
    print("Connected to ade_database.db")
    
    while True:
        show_menu()
        choice = input("Select option (0-9): ").strip()
        
        try:
            if choice == '0':
                print("Goodbye!")
                break
            elif choice == '1':
                query_1_tables(conn)
            elif choice == '2':
                query_2_patient_summary(conn)
            elif choice == '3':
                query_3_medication_summary(conn)
            elif choice == '4':
                query_4_find_patient(conn)
            elif choice == '5':
                query_5_polypharmacy(conn)
            elif choice == '6':
                query_6_allergies(conn)
            elif choice == '7':
                query_7_recent_encounters(conn)
            elif choice == '8':
                query_8_custom(conn)
            elif choice == '9':
                query_9_export(conn)
            else:
                print("Invalid option. Please select 0-9.")
        except Exception as e:
            print(f"\nError: {e}")
        
        input("\nPress Enter to continue...")
    
    conn.close()

if __name__ == "__main__":
    main()
