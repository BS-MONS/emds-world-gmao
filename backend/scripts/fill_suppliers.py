import sqlite3

updates = [
    {
        "id": 1,
        "name": "XTLASER",
        "address": "No. 866-1 Chunyuan Road, East High-tech Zone, Jinan City, Shandong Province, China",
        "website": "http://www.xtlaser.com",
        "phone": "+86-531-88558038",
        "email": "manager@xtlaser.com",
        "contact_name": "Sales Dept"
    },
    {
        "id": 2,
        "name": "DMG MORI",
        "address": "Walter-Gropius-Straße 7, 80807 Munich, Germany",
        "website": "http://www.dmgmori.com",
        "phone": "+49 89 2488 35900",
        "email": "info@dmgmori.com",
        "contact_name": "Customer Support"
    },
    {
        "id": 3,
        "name": "CFIMU",
        "address": "136, boulevard Ambassadeur Ben Aïcha, Roches Noires, Casablanca, Maroc",
        "website": "http://www.cfimu.ma",
        "phone": "+212 522 24 77 77",
        "email": "contact@cfimu.ma",
        "contact_name": "Service Commercial"
    },
    {
        "id": 4,
        "name": "ZOLLER",
        "address": "Gottlieb-Daimler-Straße 19, D-74385 Pleidelsheim, Germany",
        "website": "http://www.zoller.info",
        "phone": "+49 7144 8970-0",
        "email": "post@zoller.info",
        "contact_name": "Sales Support"
    },
    {
        "id": 5,
        "name": "ELECTRON",
        "address": "Unit 8, Oak Court, Sandwell Business Park, Smethwick, B66 1QG, United Kingdom",
        "website": "http://www.electron-services.co.uk",
        "phone": "+44 121 552 6262",
        "email": "sales@electron-services.co.uk",
        "contact_name": "Customer Service"
    },
    {
        "id": 6,
        "name": "SHANGHAI GAS WELDING EQUIPEMENT",
        "address": "7177 Waiqingsong Road, Qingpu District, Shanghai, China",
        "website": "http://www.hugongwelds.com",
        "phone": "+86-21-51211666",
        "email": "sales@hugong.com",
        "contact_name": "Sales Team"
    },
    {
        "id": 7,
        "name": "PRECIDENN",
        "address": "1 Rue des Tuiles, 67240 Schirrhoffen, France",
        "website": "http://www.precidenn.fr",
        "phone": "+33 3 88 53 77 40",
        "email": "contact@precidenn.fr",
        "contact_name": "Service Technique"
    },
    {
        "id": 8,
        "name": "ARDA METAL",
        "address": "İkitelli Organize Sanayi Bölgesi, Demirciler Sanayi Sitesi, 20. Blok No:4, Başakşehir, Istanbul, Turkey",
        "website": "http://www.ardametal.net",
        "phone": "+90 212 671 2004",
        "email": "info@ardametal.net",
        "contact_name": "Customer Support"
    },
    {
        "id": 9,
        "name": "SCHUNK",
        "address": "Bahnhofstraße 106–134, 74348 Lauffen/Neckar, Germany",
        "website": "http://www.schunk.com",
        "phone": "+49 7133 103-0",
        "email": "info@de.schunk.com",
        "contact_name": "Technical Support"
    },
    {
        "id": 10,
        "name": "HAAS",
        "address": "2800 Sturgis Road, Oxnard, CA 93030, USA",
        "website": "http://www.haascnc.com",
        "phone": "+1-805-278-1800",
        "email": "info@haascnc.com",
        "contact_name": "Haas Support"
    },
    {
        "id": 11,
        "name": "TROAX",
        "address": "Tyngel 34, 335 74 Hillerstorp, Sweden",
        "website": "http://www.troax.com",
        "phone": "+46 370 828 00",
        "email": "info@troax.com",
        "contact_name": "Sales Support"
    },
    {
        "id": 12,
        "name": "KINGSTON",
        "address": "5421 Business Dr, Huntington Beach, CA 92649, USA",
        "website": "http://www.kingstonmachine.com",
        "phone": "+1 714-894-1648",
        "email": "sales@kingstonmachine.com",
        "contact_name": "Lathe Sales"
    },
    {
        "id": 13,
        "name": "EMDS SARL",
        "address": "Lot 45, Zone Franche d'Exportation, 90000 Tangier, Morocco",
        "website": "http://www.emds-world.com",
        "phone": "+212 539 39 22 22",
        "email": "contact@emds-world.com",
        "contact_name": "Khalid Bennani"
    },
    {
        "id": 14,
        "name": "HANS JURGEN GEIGER",
        "address": "James-Watt-Straße 12, 72555 Metzingen, Germany",
        "website": "http://www.geiger-germany.com",
        "phone": "+49 (0)7123 / 18040",
        "email": "geiger@geiger-germany.com",
        "contact_name": "Geiger Vertrieb"
    },
    {
        "id": 15,
        "name": "AQ FORKLIFTS",
        "address": "Beersebaan 71, 2310 Rijkevorsel, Belgium",
        "website": "http://www.aq-forklifts.com",
        "phone": "+32 3 340 04 95",
        "email": "info@aq-forklifts.com",
        "contact_name": "Logistics Team"
    }
]

import os
db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'gmao.db')
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

for item in updates:
    cursor.execute('''
        UPDATE suppliers
        SET address = ?, website = ?, phone = ?, email = ?, contact_name = ?
        WHERE id = ?
    ''', (item['address'], item['website'], item['phone'], item['email'], item['contact_name'], item['id']))

conn.commit()
print("Updated all 15 suppliers in the database successfully.")
