import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add backend directory to path
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal
from app.models import models
from app.core.auth import get_password_hash

def seed_safe():
    db = SessionLocal()
    try:
        print("Starting safe seed of mock equipments and support data...")
        
        # 1. Roles
        roles = {}
        for role_name, permissions in [
            ("Admin", "all"),
            ("Responsable Maintenance", "create,read,update,delete_equipments,assign_tech,validate"),
            ("Technicien", "read_work_orders,check_list,close_work_order")
        ]:
            role = db.query(models.Role).filter(models.Role.name == role_name).first()
            if not role:
                role = models.Role(name=role_name, permissions=permissions)
                db.add(role)
                db.commit()
                db.refresh(role)
                print(f"Created role: {role_name}")
            roles[role_name] = role

        # 2. Users
        users = {}
        credentials = [
            ("admin", "admin@gmao-system.com", "Jean Administrateur", "admin", "Admin"),
            ("manager", "manager@gmao-system.com", "Pierre Responsable", "manager", "Responsable Maintenance"),
            ("tech1", "tech1@gmao-system.com", "Lucas Technicien", "tech", "Technicien"),
            ("tech2", "tech2@gmao-system.com", "Sophie Technicienne", "tech", "Technicien"),
        ]
        for username, email, full_name, password, role_name in credentials:
            user = db.query(models.User).filter(models.User.username == username).first()
            if not user:
                user = models.User(
                    username=username,
                    email=email,
                    hashed_password=get_password_hash(password),
                    full_name=full_name,
                    role_id=roles[role_name].id
                )
                db.add(user)
                db.commit()
                db.refresh(user)
                print(f"Created user: {username}")
            users[username] = user

        # 3. Categories
        cats = {}
        for name in ["Moteurs & Pompes", "Électronique & Automatisme", "Chauffage & Vapeur", "Convoyeurs & Logistique"]:
            cat = db.query(models.Category).filter(models.Category.name == name).first()
            if not cat:
                cat = models.Category(name=name)
                db.add(cat)
                db.commit()
                db.refresh(cat)
                print(f"Created category: {name}")
            cats[name] = cat

        # 4. Departments
        deps = {}
        for name in ["Atelier Assemblage", "Atelier Emballage", "Centrale Énergétique", "Entrepôt Logistique"]:
            dep = db.query(models.Department).filter(models.Department.name == name).first()
            if not dep:
                dep = models.Department(name=name)
                db.add(dep)
                db.commit()
                db.refresh(dep)
                print(f"Created department: {name}")
            deps[name] = dep

        # 5. Locations
        locs = {}
        for name in ["Zone A1", "Zone A2", "Local Technique 1", "Hangar B"]:
            loc = db.query(models.Location).filter(models.Location.name == name).first()
            if not loc:
                loc = models.Location(name=name)
                db.add(loc)
                db.commit()
                db.refresh(loc)
                print(f"Created location: {name}")
            locs[name] = loc

        # 6. Suppliers
        sups = {}
        supplier_data = [
            ("Atlas Copco Service", "10 Rue des Compresseurs, Paris", "Marc Lambert", "contact@atlascopco.fr", "01 45 88 90 22", "https://www.atlascopco.com", 4, 4.8),
            ("Schneider Parts", "25 Boulevard de l'Électricité, Lyon", "Julie Martin", "support@schneider-electric.fr", "04 72 15 30 40", "https://www.se.com", 3, 4.5),
            ("KSB France", "4 Avenue des Pompes, Lille", "Alain Dupont", "service@ksb-france.fr", "03 20 55 11 00", "https://www.ksb.com", 6, 4.2)
        ]
        for name, address, contact, email, phone, web, del_time, rating in supplier_data:
            sup = db.query(models.Supplier).filter(models.Supplier.name == name).first()
            if not sup:
                sup = models.Supplier(
                    name=name, address=address, contact_name=contact, email=email,
                    phone=phone, website=web, delivery_time=del_time, rating=rating
                )
                db.add(sup)
                db.commit()
                db.refresh(sup)
                print(f"Created supplier: {name}")
            sups[name] = sup

        # 7. Spare Parts
        parts = {}
        parts_data = [
            ("SP-001", "Roulement à billes SKF 6204", "Roulement à billes haute vitesse pour moteurs et pompes", 25, 10, 100, "Étagère A - Tiroir 3", 15.50, 3, "KSB France"),
            ("SP-002", "Filtre à huile Atlas Copco 1613", "Filtre à huile d'origine pour compresseur AC-2000X", 4, 5, 30, "Étagère B - Tiroir 1", 45.00, 4, "Atlas Copco Service"),
            ("SP-003", "Relais Thermique Schneider LRD08", "Relais thermique de protection moteur 2.5-4A", 12, 5, 25, "Étagère C - Armoire Électrique", 32.80, 2, "Schneider Parts"),
            ("SP-004", "Joint d'étanchéité Viton 80mm", "Joint haute température pour pompes centrifuges", 8, 10, 50, "Étagère A - Tiroir 12", 8.90, 5, "KSB France")
        ]
        for code, name, desc, qty, min_s, max_s, loc, price, lead, sup_name in parts_data:
            part = db.query(models.SparePart).filter(models.SparePart.code == code).first()
            if not part:
                part = models.SparePart(
                    code=code, name=name, description=desc, quantity=qty, min_stock=min_s,
                    max_stock=max_s, location=loc, price=price, lead_time=lead,
                    supplier_id=sups[sup_name].id
                )
                db.add(part)
                db.commit()
                db.refresh(part)
                print(f"Created spare part: {code}")
            parts[code] = part

        # 8. Equipments
        eqs = {}
        eq1 = db.query(models.Equipment).filter(models.Equipment.equipment_id == "EQ-001").first()
        if not eq1:
            eq1 = models.Equipment(
                equipment_id="EQ-001",
                name="Compresseur d'Air AC-2000X",
                qr_code="EQ-001",
                barcode="100000001",
                serial_number="SN-2000X-9982",
                asset_number="AS-10029",
                model="AC-2000X",
                manufacturer="Atlas Copco",
                category_id=cats["Moteurs & Pompes"].id,
                department_id=deps["Centrale Énergétique"].id,
                location_id=locs["Local Technique 1"].id,
                production_line="Ligne Utilités",
                supplier_id=sups["Atlas Copco Service"].id,
                date_manufactured=datetime(2023, 5, 12),
                date_purchased=datetime(2023, 6, 20),
                date_installed=datetime(2023, 7, 1),
                date_warranty_end=datetime(2026, 7, 1),
                status="En marche",
                description="Fournit l'air comprimé pour toute l'usine.",
                notes="Vérifier la pression d'huile tous les lundis."
            )
            db.add(eq1)
            db.commit()
            db.refresh(eq1)
            eq1.spare_parts.append(parts["SP-002"])
            db.commit()
            print("Created equipment: EQ-001")
        eqs["EQ-001"] = eq1

        eq2 = db.query(models.Equipment).filter(models.Equipment.equipment_id == "EQ-002").first()
        if not eq2:
            eq2 = models.Equipment(
                equipment_id="EQ-002",
                name="Pompe Centrifuge KSB",
                qr_code="EQ-002",
                barcode="100000002",
                serial_number="SN-KSB-38291",
                asset_number="AS-10030",
                model="P-300 Centrifugal",
                manufacturer="KSB",
                category_id=cats["Moteurs & Pompes"].id,
                department_id=deps["Atelier Assemblage"].id,
                location_id=locs["Zone A1"].id,
                production_line="Ligne Assemblage A",
                supplier_id=sups["KSB France"].id,
                date_manufactured=datetime(2022, 10, 5),
                date_purchased=datetime(2022, 11, 10),
                date_installed=datetime(2022, 11, 15),
                date_warranty_end=datetime(2025, 11, 15),
                status="En maintenance",
                description="Pompe de circulation du circuit de refroidissement.",
                notes="Sensible aux vibrations à haute vitesse."
            )
            db.add(eq2)
            db.commit()
            db.refresh(eq2)
            eq2.spare_parts.append(parts["SP-001"])
            eq2.spare_parts.append(parts["SP-004"])
            db.commit()
            print("Created equipment: EQ-002")
        eqs["EQ-002"] = eq2

        eq3 = db.query(models.Equipment).filter(models.Equipment.equipment_id == "EQ-003").first()
        if not eq3:
            eq3 = models.Equipment(
                equipment_id="EQ-003",
                name="Bras Robotisé ABB",
                qr_code="EQ-003",
                barcode="100000003",
                serial_number="SN-ABB-4421-2",
                asset_number="AS-10031",
                model="IRB 2600",
                manufacturer="ABB",
                category_id=cats["Électronique & Automatisme"].id,
                department_id=deps["Atelier Emballage"].id,
                location_id=locs["Zone A2"].id,
                production_line="Ligne Emballage B",
                supplier_id=sups["Schneider Parts"].id,
                date_manufactured=datetime(2024, 1, 10),
                date_purchased=datetime(2024, 2, 15),
                date_installed=datetime(2024, 2, 28),
                date_warranty_end=datetime(2027, 2, 28),
                status="En panne",
                description="Robot de palettisation automatique en bout de ligne.",
                notes="Lubrifier les axes de rotation tous les 6 mois."
            )
            db.add(eq3)
            db.commit()
            db.refresh(eq3)
            eq3.spare_parts.append(parts["SP-003"])
            db.commit()
            print("Created equipment: EQ-003")
        eqs["EQ-003"] = eq3

        eq4 = db.query(models.Equipment).filter(models.Equipment.equipment_id == "EQ-004").first()
        if not eq4:
            eq4 = models.Equipment(
                equipment_id="EQ-004",
                name="Convoyeur principal",
                qr_code="EQ-004",
                barcode="100000004",
                serial_number="SN-SHN-9902",
                asset_number="AS-10032",
                model="Conv-Belt-v4",
                manufacturer="Schneider Electric",
                category_id=cats["Convoyeurs & Logistique"].id,
                department_id=deps["Atelier Assemblage"].id,
                location_id=locs["Zone A1"].id,
                production_line="Ligne Assemblage A",
                supplier_id=sups["Schneider Parts"].id,
                date_manufactured=datetime(2021, 8, 12),
                date_purchased=datetime(2021, 9, 2),
                date_installed=datetime(2021, 9, 15),
                date_warranty_end=datetime(2024, 9, 15),
                status="En marche",
                description="Tapis roulant d'approvisionnement des pièces d'assemblage.",
                notes="Bruit anormal signalé récemment au niveau du roulement moteur."
            )
            db.add(eq4)
            db.commit()
            db.refresh(eq4)
            eq4.spare_parts.append(parts["SP-001"])
            eq4.spare_parts.append(parts["SP-003"])
            db.commit()
            print("Created equipment: EQ-004")
        eqs["EQ-004"] = eq4

        # 9. Work Orders
        now = datetime(2026, 7, 2, 11, 0, 0)
        
        # Check and add Work Orders
        wo1 = db.query(models.WorkOrder).filter(models.WorkOrder.title == "Entretien trimestriel compresseur").first()
        if not wo1:
            wo1 = models.WorkOrder(
                title="Entretien trimestriel compresseur",
                description="Vidange d'huile, remplacement du filtre à huile SP-002, nettoyage des filtres à air.",
                type="Préventive",
                status="Terminée",
                priority="Moyenne",
                scheduled_date=now - timedelta(days=5),
                estimated_duration=3.0,
                actual_duration=2.5,
                closed_at=now - timedelta(days=5),
                equipment_id=eqs["EQ-001"].id,
                assigned_tech_id=users["tech1"].id
            )
            db.add(wo1)
            db.commit()
            db.refresh(wo1)
            wo1_items = [
                models.ChecklistItem(work_order_id=wo1.id, description="Vérification visuelle générale", checked=True, type="checkbox"),
                models.ChecklistItem(work_order_id=wo1.id, description="Vidange d'huile usagée", checked=True, type="checkbox"),
                models.ChecklistItem(work_order_id=wo1.id, description="Remplacement du filtre à huile SP-002", checked=True, type="checkbox"),
                models.ChecklistItem(work_order_id=wo1.id, description="Mesure de température de fonctionnement", checked=True, type="number", numeric_value=68.5, numeric_unit="°C"),
                models.ChecklistItem(work_order_id=wo1.id, description="Test de pression après démarrage", checked=True, type="pass_fail", pass_fail="Pass"),
                models.ChecklistItem(work_order_id=wo1.id, description="Signature technicien", checked=True, type="signature", signature_data="[SIGNATURE_LUCAS]")
            ]
            db.add_all(wo1_items)
            db.commit()
            print("Created work order 1")

        wo2 = db.query(models.WorkOrder).filter(models.WorkOrder.title == "Remplacement roulement pompe centrifuge").first()
        if not wo2:
            wo2 = models.WorkOrder(
                title="Remplacement roulement pompe centrifuge",
                description="Le roulement SKF 6204 fait un bruit métallique. Démonter la pompe, remplacer la pièce SP-001 et remonter.",
                type="Corrective",
                status="En cours",
                priority="Haute",
                scheduled_date=now,
                estimated_duration=4.0,
                equipment_id=eqs["EQ-002"].id,
                assigned_tech_id=users["tech2"].id
            )
            db.add(wo2)
            db.commit()
            db.refresh(wo2)
            wo2_items = [
                models.ChecklistItem(work_order_id=wo2.id, description="Consignation électrique de la pompe", checked=True, type="checkbox"),
                models.ChecklistItem(work_order_id=wo2.id, description="Démontage du carter de protection", checked=True, type="checkbox"),
                models.ChecklistItem(work_order_id=wo2.id, description="Remplacement du roulement défectueux", checked=False, type="checkbox"),
                models.ChecklistItem(work_order_id=wo2.id, description="Vérification de l'alignement de l'arbre", checked=False, type="pass_fail"),
                models.ChecklistItem(work_order_id=wo2.id, description="Signature numérique de clôture", checked=False, type="signature")
            ]
            db.add_all(wo2_items)
            db.commit()
            print("Created work order 2")

        wo3 = db.query(models.WorkOrder).filter(models.WorkOrder.title == "Calibration capteurs robot ABB").first()
        if not wo3:
            wo3 = models.WorkOrder(
                title="Calibration capteurs robot ABB",
                description="Recalibrer les axes rotatifs suite à une dérive mineure constatée lors de la palettisation.",
                type="Prédictive",
                status="Planifiée",
                priority="Moyenne",
                scheduled_date=now + timedelta(days=4),
                estimated_duration=2.0,
                equipment_id=eqs["EQ-003"].id,
                assigned_tech_id=users["tech1"].id
            )
            db.add(wo3)
            db.commit()
            db.refresh(wo3)
            wo3_items = [
                models.ChecklistItem(work_order_id=wo3.id, description="Nettoyage des axes du bras", checked=False, type="checkbox"),
                models.ChecklistItem(work_order_id=wo3.id, description="Mesure d'écart de positionnement (X, Y, Z)", checked=False, type="number", numeric_unit="mm"),
                models.ChecklistItem(work_order_id=wo3.id, description="Chargement du nouveau profil de calibration", checked=False, type="checkbox"),
                models.ChecklistItem(work_order_id=wo3.id, description="Signature de conformité", checked=False, type="signature")
            ]
            db.add_all(wo3_items)
            db.commit()
            print("Created work order 3")

        wo4 = db.query(models.WorkOrder).filter(models.WorkOrder.title == "Dépannage arrêt critique bras robotisé ABB").first()
        if not wo4:
            wo4 = models.WorkOrder(
                title="Dépannage arrêt critique bras robotisé ABB",
                description="Le bras robotisé ABB s'est arrêté brusquement en affichant un code d'erreur électrique. Production bloquée.",
                type="Urgente",
                status="Planifiée",
                priority="Critique",
                scheduled_date=now,
                estimated_duration=2.0,
                equipment_id=eqs["EQ-003"].id,
                assigned_tech_id=users["tech2"].id
            )
            db.add(wo4)
            db.commit()
            db.refresh(wo4)
            wo4_items = [
                models.ChecklistItem(work_order_id=wo4.id, description="Vérification des fusibles de l'armoire électrique", checked=False, type="checkbox"),
                models.ChecklistItem(work_order_id=wo4.id, description="Mesure de tension de commande (24Vcc)", checked=False, type="number", numeric_unit="Vcc"),
                models.ChecklistItem(work_order_id=wo4.id, description="Remplacement du relais défectueux", checked=False, type="checkbox"),
                models.ChecklistItem(work_order_id=wo4.id, description="Test de redémarrage complet", checked=False, type="pass_fail"),
                models.ChecklistItem(work_order_id=wo4.id, description="Signature de clôture", checked=False, type="signature")
            ]
            db.add_all(wo4_items)
            db.commit()
            print("Created work order 4")

        # 10. Notifications
        n1 = db.query(models.Notification).filter(models.Notification.message.like("%Filtre à huile Atlas Copco 1613%")).first()
        if not n1:
            n1 = models.Notification(
                type="stock_low",
                message="Stock bas détecté pour la pièce 'Filtre à huile Atlas Copco 1613' (SP-002). Restant: 4 (Seuil: 5)."
            )
            db.add(n1)
            db.commit()
            print("Created notification 1")

        n2 = db.query(models.Notification).filter(models.Notification.message.like("%Bras Robotisé ABB%")).first()
        if not n2:
            n2 = models.Notification(
                type="machine_down",
                message="Panne critique sur équipement : Bras Robotisé ABB (EQ-003). Ligne de production arrêtée !"
            )
            db.add(n2)
            db.commit()
            print("Created notification 2")

        n3 = db.query(models.Notification).filter(models.Notification.message.like("%Bon de Commande BC-20260702-2%")).first()
        if not n3:
            n3 = models.Notification(
                type="approval_required",
                message="Demande d'approbation d'achat requise pour Bon de Commande BC-20260702-2 (Ravitaillement SP-002)."
            )
            db.add(n3)
            db.commit()
            print("Created notification 3")

        # 11. Purchase Order
        po1 = db.query(models.PurchaseOrder).filter(models.PurchaseOrder.order_number == "BC-20260702-2").first()
        if not po1:
            po1 = models.PurchaseOrder(
                order_number="BC-20260702-2",
                supplier_id=sups["Atlas Copco Service"].id,
                status="Besoin",
                total_amount=1170.0
            )
            db.add(po1)
            db.commit()
            db.refresh(po1)
            
            po1_item = models.PurchaseOrderItem(
                purchase_order_id=po1.id,
                spare_part_id=parts["SP-002"].id,
                quantity=26,
                unit_price=45.0
            )
            db.add(po1_item)
            db.commit()
            print("Created purchase order 1")

        print("Database safe seeding completed successfully!")
    except Exception as e:
        db.rollback()
        print(f"Error during safe seeding: {e}", file=sys.stderr)
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_safe()
