import sqlite3
import json
from datetime import datetime, timedelta

def seed_plans():
    conn = sqlite3.connect("gmao.db")
    cursor = conn.cursor()
    
    # 1. Find all equipments
    cursor.execute("SELECT id, equipment_id, name FROM equipments")
    equipments = cursor.fetchall()
    
    # 2. Find equipments with plans
    cursor.execute("SELECT DISTINCT equipment_id FROM maintenance_plans")
    placed_eqs = {row[0] for row in cursor.fetchall()}
    
    # 3. Identify missing equipments
    missing_eqs = [eq for eq in equipments if eq[0] not in placed_eqs]
    print(f"Found {len(equipments)} total equipments, {len(missing_eqs)} missing plans.")
    
    if not missing_eqs:
        print("No missing plans found.")
        conn.close()
        return

    # 4. Insert plans
    # Standard monthly weeks: 2, 6, 10, 14, 18, 22, 26, 30, 34, 38, 42, 46, 50
    standard_weeks = [2, 6, 10, 14, 18, 22, 26, 30, 34, 38, 42, 46, 50]
    
    for eq_id, code, name in missing_eqs:
        print(f"Seeding maintenance plan for Eq ID {eq_id} ({code} - {name})")
        
        # Build checklist template JSON
        events = []
        for week in standard_weeks:
            m_code = "MPT" if week in [14, 26, 50] else "MPM"
            m_label = "Maintenance preventive trimestrielle" if m_code == "MPT" else "Maintenance preventive mensuelle"
            events.append({
                "week": week,
                "maintenance_type": "Preventif",
                "code": m_code,
                "label": m_label
            })
            
        template_data = {
            "source": "Auto-généré pour conformité plan",
            "sheet": "Standard",
            "source_year": 2026,
            "recurring_annually": True,
            "events": events,
            "items": [
                {"position": 1, "description": "Contrôle visuel général et nettoyage", "tools": "Chiffon + Soufflette", "type": "checkbox"},
                {"position": 2, "description": "Vérification des fixations et serrage mécanique", "tools": "Clés plates", "type": "checkbox"},
                {"position": 3, "description": "Contrôle des lubrifiants et niveaux", "tools": "Burette d'huile", "type": "checkbox"},
                {"position": 4, "description": "Test de fonctionnement et mesures de performances", "tools": "Multimètre / Thermomètre", "type": "pass_fail"}
            ]
        }
        
        template_str = json.dumps(template_data, ensure_ascii=False)
        
        # Insert statement (set next_due to end of July 2026)
        next_due_str = (datetime.now() + timedelta(days=20)).strftime("%Y-%m-%d %H:%M:%S")
        
        cursor.execute("""
            INSERT INTO maintenance_plans (equipment_id, title, interval_days, next_due, checklist_template)
            VALUES (?, ?, ?, ?, ?)
        """, (
            eq_id,
            "Planning annuel preventif et predictif (2026)",
            30,
            next_due_str,
            template_str
        ))
        
    conn.commit()
    print("Database updated successfully!")
    conn.close()

if __name__ == "__main__":
    seed_plans()
