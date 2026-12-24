# Schéma Entité-Association (ER Diagram) - GMAO / CMMS

Ce document contient le diagramme entité-association au format Mermaid, illustrant les tables de la base de données et leurs relations.

```mermaid
erDiagram
    users {
        int id PK
        string username
        string email
        string hashed_password
        string full_name
        int role_id FK
        boolean is_active
        datetime created_at
    }

    roles {
        int id PK
        string name
        string permissions
    }

    equipments {
        int id PK
        string equipment_id
        string name
        string qr_code
        string barcode
        string serial_number
        string asset_number
        string photo_main
        string model
        string manufacturer
        int category_id FK
        int department_id FK
        int location_id FK
        string production_line
        int supplier_id FK
        datetime date_manufactured
        datetime date_purchased
        datetime date_installed
        datetime date_warranty_end
        string status
        string description
        string notes
    }

    categories {
        int id PK
        string name
    }

    departments {
        int id PK
        string name
    }

    locations {
        int id PK
        string name
    }

    suppliers {
        int id PK
        string name
        string address
        string contact_name
        string email
        string phone
        string website
        int delivery_time
        float rating
    }

    spare_parts {
        int id PK
        string code
        string name
        string description
        string photo
        int quantity
        int min_stock
        int max_stock
        string location
        float price
        int lead_time
        int supplier_id FK
    }

    equipment_spare_part {
        int equipment_id FK
        int spare_part_id FK
    }

    work_orders {
        int id PK
        string title
        string description
        string type
        string status
        string priority
        datetime scheduled_date
        float estimated_duration
        float actual_duration
        datetime closed_at
        int equipment_id FK
        int assigned_tech_id FK
    }

    checklist_items {
        int id PK
        int work_order_id FK
        string description
        boolean checked
        string type
        float numeric_value
        string numeric_unit
        string pass_fail
        string comment
        string signature_data
        string photo_url
    }

    purchase_orders {
        int id PK
        string order_number
        int supplier_id FK
        datetime order_date
        datetime delivery_date
        string status
        float total_amount
    }

    purchase_order_items {
        int id PK
        int purchase_order_id FK
        int spare_part_id FK
        int quantity
        float unit_price
    }

    maintenance_plans {
        int id PK
        int equipment_id FK
        string title
        int interval_days
        datetime last_done
        datetime next_due
        string checklist_template
    }

    documents {
        int id PK
        int equipment_id FK
        string name
        string type
        string file_url
        datetime uploaded_at
    }

    photos {
        int id PK
        int work_order_id FK
        string file_url
        string description
        datetime uploaded_at
    }

    notifications {
        int id PK
        string type
        string message
        boolean is_read
        datetime created_at
    }

    audit_logs {
        int id PK
        int user_id FK
        string action
        string target_type
        int target_id
        datetime timestamp
    }

    users }|--|| roles : "a"
    equipments }|--|| categories : "appartient à"
    equipments }|--|| departments : "situé dans"
    equipments }|--|| locations : "placé à"
    equipments }|--|| suppliers : "acheté chez"
    equipments ||--o{ work_orders : "a des"
    equipments ||--o{ documents : "possède"
    equipments ||--o{ maintenance_plans : "planifié par"
    
    spare_parts }|--|| suppliers : "fourni par"
    
    equipment_spare_part }|--|| equipments : "lie"
    equipment_spare_part }|--|| spare_parts : "lie"
    
    work_orders ||--o{ checklist_items : "contient"
    work_orders ||--o{ photos : "contient"
    work_orders }|--|| users : "assigné à"
    
    purchase_orders }|--|| suppliers : "adressé à"
    purchase_orders ||--o{ purchase_order_items : "contient"
    purchase_order_items }|--|| spare_parts : "commande"
    
    audit_logs }|--|| users : "généré par"
```
