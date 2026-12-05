import os
import sys
from sqlalchemy import create_engine, text

# AP 26 Districts data mapping
AP_DISTRICTS_DATA = [
    {
        "district": "Alluri Sitharama Raju",
        "cities": ["Paderu", "Araku Valley", "Rampachodavaram"],
        "mandals": ["Paderu", "Araku Valley", "Ananthagiri", "Rampachodavaram", "Chintapalle", "Maredumilli"]
    },
    {
        "district": "Anakapalli",
        "cities": ["Anakapalli", "Yelamanchili", "Narsipatnam", "Payakaraopeta"],
        "mandals": ["Anakapalli", "Yelamanchili", "Narsipatnam", "Kasimkota", "Parawada", "Achutapuram"]
    },
    {
        "district": "Ananthapuramu",
        "cities": ["Ananthapuramu", "Guntakal", "Tadipatri", "Uravakonda"],
        "mandals": ["Anantapur Urban", "Anantapur Rural", "Guntakal", "Tadipatri", "Uravakonda", "Yadiki"]
    },
    {
        "district": "Annamayya",
        "cities": ["Rayachoti", "Madanapalle", "Rajampet"],
        "mandals": ["Rayachoti", "Madanapalle", "Rajampet", "Railway Kodur", "Galiveedu", "Valmikipuram"]
    },
    {
        "district": "Bapatla",
        "cities": ["Bapatla", "Chirala", "Repalle", "Addanki"],
        "mandals": ["Bapatla", "Chirala", "Repalle", "Addanki", "Vetapalem", "Karamchedu"]
    },
    {
        "district": "Chittoor",
        "cities": ["Chittoor", "Palamaner", "Nagari", "Kuppam"],
        "mandals": ["Chittoor Urban", "Chittoor Rural", "Palamaner", "Nagari", "Kuppam", "Puthalapattu"]
    },
    {
        "district": "Dr. B.R. Ambedkar Konaseema",
        "cities": ["Amalapuram", "Ravulapalem", "Ramachandrapuram", "Razole", "Mandapeta"],
        "mandals": ["Amalapuram", "Ravulapalem", "Ramachandrapuram", "Razole", "Mandapeta", "Kothapeta"]
    },
    {
        "district": "East Godavari",
        "cities": ["Rajahmundry", "Kovvur", "Nidadavolu"],
        "mandals": ["Rajahmundry Urban", "Rajahmundry Rural", "Kovvur", "Nidadavolu", "Kadiam", "Rajanagaram"]
    },
    {
        "district": "Eluru",
        "cities": ["Eluru", "Jangareddygudem", "Nuzvid", "Kaikaluru"],
        "mandals": ["Eluru Urban", "Eluru Rural", "Jangareddygudem", "Nuzvid", "Kaikaluru", "Denduluru"]
    },
    {
        "district": "Guntur",
        "cities": ["Guntur", "Tenali", "Mangalagiri", "Ponnur"],
        "mandals": ["Guntur East", "Guntur West", "Tenali", "Mangalagiri", "Ponnur", "Tadikonda", "Pedakakani"]
    },
    {
        "district": "Kakinada",
        "cities": ["Kakinada", "Samalkota", "Peddapuram", "Pithapuram", "Tuni"],
        "mandals": ["Kakinada Urban", "Kakinada Rural", "Samalkota", "Peddapuram", "Pithapuram", "Tuni", "Karapa"]
    },
    {
        "district": "Krishna",
        "cities": ["Machilipatnam", "Gudivada", "Vuyyuru", "Avanigadda"],
        "mandals": ["Machilipatnam", "Gudivada", "Vuyyuru", "Avanigadda", "Pedana", "Bantumilli"]
    },
    {
        "district": "Kurnool",
        "cities": ["Kurnool", "Adoni", "Yemmiganur", "Kodumur"],
        "mandals": ["Kurnool Urban", "Kurnool Rural", "Adoni", "Yemmiganur", "Kodumur", "Kallur"]
    },
    {
        "district": "Nandyal",
        "cities": ["Nandyal", "Allagadda", "Banaganapalle", "Dhone", "Nandikotkur"],
        "mandals": ["Nandyal Urban", "Nandyal Rural", "Allagadda", "Banaganapalle", "Dhone", "Nandikotkur", "Srisailam"]
    },
    {
        "district": "NTR District",
        "cities": ["Vijayawada", "Ibrahimpatnam", "Jaggayyapeta", "Nandigama", "Mylavaram", "Tiruvuru"],
        "mandals": ["Vijayawada Central", "Vijayawada East", "Vijayawada West", "Vijayawada North", "Ibrahimpatnam", "Jaggayyapeta", "Nandigama", "Mylavaram", "Tiruvuru"]
    },
    {
        "district": "Palnadu",
        "cities": ["Narasaraopet", "Sattenapalle", "Vinukonda", "Chilakaluripet", "Macherla"],
        "mandals": ["Narasaraopet", "Sattenapalle", "Vinukonda", "Chilakaluripet", "Macherla", "Gurazala", "Piduguralla"]
    },
    {
        "district": "Parvathipuram Manyam",
        "cities": ["Parvathipuram", "Salur", "Palakonda"],
        "mandals": ["Parvathipuram", "Salur", "Palakonda", "Kurupam", "Gummalakshmipuram", "Seethampeta"]
    },
    {
        "district": "Prakasam",
        "cities": ["Ongole", "Kandukur", "Markapur", "Giddalur"],
        "mandals": ["Ongole Urban", "Ongole Rural", "Kandukur", "Markapur", "Giddalur", "Singarayakonda", "Chimakurthy"]
    },
    {
        "district": "Sri Potti Sriramulu Nellore",
        "cities": ["Nellore", "Kavali", "Gudur", "Atmakur"],
        "mandals": ["Nellore Urban", "Nellore Rural", "Kavali", "Gudur", "Atmakur", "Kovur", "Indukurpet"]
    },
    {
        "district": "Sri Sathya Sai",
        "cities": ["Puttaparthi", "Dharmavaram", "Kadiri", "Hindupur", "Penukonda"],
        "mandals": ["Puttaparthi", "Dharmavaram", "Kadiri", "Hindupur", "Penukonda", "Bukkapatnam", "Gorantla"]
    },
    {
        "district": "Srikakulam",
        "cities": ["Srikakulam", "Amadalavalasa", "Rajam", "Ichchapuram", "Palasa"],
        "mandals": ["Srikakulam Urban", "Srikakulam Rural", "Amadalavalasa", "Rajam", "Ichchapuram", "Palasa", "Narasannapeta"]
    },
    {
        "district": "Tirupati",
        "cities": ["Tirupati", "Srikalahasti", "Venkatagiri", "Sullurpeta", "Naidupeta"],
        "mandals": ["Tirupati Urban", "Tirupati Rural", "Srikalahasti", "Venkatagiri", "Sullurpeta", "Naidupeta", "Chandragiri", "Renigunta"]
    },
    {
        "district": "Visakhapatnam",
        "cities": ["Visakhapatnam", "Gajuwaka", "Bheemunipatnam", "Pendurthi"],
        "mandals": ["Visakhapatnam Urban", "Gajuwaka", "Bheemunipatnam", "Pendurthi", "Anandapuram", "Padmanabham"]
    },
    {
        "district": "Vizianagaram",
        "cities": ["Vizianagaram", "Bobbili", "Cheepurupalli", "Gajapathinagaram"],
        "mandals": ["Vizianagaram", "Bobbili", "Cheepurupalli", "Gajapathinagaram", "Nellimarla", "Kothavalasa"]
    },
    {
        "district": "West Godavari",
        "cities": ["Bhimavaram", "Tadepalligudem", "Tanuku", "Palakollu", "Narasapuram"],
        "mandals": ["Bhimavaram", "Tadepalligudem", "Tanuku", "Palakollu", "Narasapuram", "Akividu", "Undi"]
    },
    {
        "district": "YSR Kadapa",
        "cities": ["Kadapa", "Proddatur", "Jammalamadugu", "Pulivendula", "Badvel", "Mydukur"],
        "mandals": ["Kadapa Urban", "Kadapa Rural", "Proddatur", "Jammalamadugu", "Pulivendula", "Badvel", "Mydukur", "Kamalapuram"]
    }
]

def seed_db(db_url: str, label: str):
    print(f"\n==========================================")
    print(f"Connecting to {label} database...")
    print(f"URL: {db_url.split('@')[-1] if '@' in db_url else db_url}")
    print(f"==========================================")

    # Convert async postgresql driver prefix to psycopg2 for synchronous script
    sync_url = db_url.replace("postgresql+asyncpg://", "postgresql://").replace("sqlite+aiosqlite://", "sqlite://")
    engine = create_engine(sync_url)

    with engine.begin() as conn:
        # 1. Verify / Get India country_id
        res = conn.execute(text("SELECT id FROM countries WHERE name = 'India' OR iso2 = 'IN' LIMIT 1")).fetchone()
        if not res:
            print("ERROR: India not found in countries table!")
            return
        india_id = res[0]
        print(f"Found India (ID: {india_id})")

        # 2. Verify / Get Andhra Pradesh state_id
        res = conn.execute(text("SELECT id, name FROM states_provinces WHERE (name LIKE '%Andhra%' OR code = 'AP') AND country_id = :cid LIMIT 1"), {"cid": india_id}).fetchone()
        if not res:
            print("Creating Andhra Pradesh in states_provinces...")
            conn.execute(text("INSERT INTO states_provinces (country_id, name, code, is_active) VALUES (:cid, 'Andhra Pradesh', 'AP', true)"), {"cid": india_id})
            res = conn.execute(text("SELECT id, name FROM states_provinces WHERE name = 'Andhra Pradesh' AND country_id = :cid LIMIT 1"), {"cid": india_id}).fetchone()
        
        ap_state_id = res[0]
        print(f"Using Andhra Pradesh (ID: {ap_state_id}, Name: {res[1]})")

        # 3. Seed 26 Districts
        districts_seeded = 0
        cities_seeded = 0
        mandals_seeded = 0

        for item in AP_DISTRICTS_DATA:
            d_name = item["district"]
            # Find or insert district
            d_res = conn.execute(
                text("SELECT id FROM districts WHERE state_id = :sid AND name = :dname"),
                {"sid": ap_state_id, "dname": d_name}
            ).fetchone()

            if not d_res:
                # Handle possible alternative names (e.g. Vijayawada (NTR) -> NTR District)
                if d_name == "NTR District":
                    alt_res = conn.execute(
                        text("SELECT id FROM districts WHERE state_id = :sid AND name LIKE '%Vijayawada%'"),
                        {"sid": ap_state_id}
                    ).fetchone()
                    if alt_res:
                        conn.execute(
                            text("UPDATE districts SET name = 'NTR District' WHERE id = :id"),
                            {"id": alt_res[0]}
                        )
                        dist_id = alt_res[0]
                    else:
                        conn.execute(
                            text("INSERT INTO districts (state_id, name, is_active) VALUES (:sid, :dname, true)"),
                            {"sid": ap_state_id, "dname": d_name}
                        )
                        dist_id = conn.execute(
                            text("SELECT id FROM districts WHERE state_id = :sid AND name = :dname"),
                            {"sid": ap_state_id, "dname": d_name}
                        ).fetchone()[0]
                else:
                    conn.execute(
                        text("INSERT INTO districts (state_id, name, is_active) VALUES (:sid, :dname, true)"),
                        {"sid": ap_state_id, "dname": d_name}
                    )
                    dist_id = conn.execute(
                        text("SELECT id FROM districts WHERE state_id = :sid AND name = :dname"),
                        {"sid": ap_state_id, "dname": d_name}
                    ).fetchone()[0]
                districts_seeded += 1
            else:
                dist_id = d_res[0]

            # Seed Cities for this district
            for city_name in item["cities"]:
                c_res = conn.execute(
                    text("SELECT id FROM cities_towns WHERE state_id = :sid AND district_id = :did AND name = :cname"),
                    {"sid": ap_state_id, "did": dist_id, "cname": city_name}
                ).fetchone()

                if not c_res:
                    existing_res = conn.execute(
                        text("SELECT id FROM cities_towns WHERE state_id = :sid AND name = :cname"),
                        {"sid": ap_state_id, "did": dist_id, "cname": city_name}
                    ).fetchone()
                    if existing_res:
                        conn.execute(
                            text("UPDATE cities_towns SET district_id = :did WHERE id = :cid"),
                            {"did": dist_id, "cid": existing_res[0]}
                        )
                    else:
                        conn.execute(
                            text("INSERT INTO cities_towns (state_id, district_id, name, is_active) VALUES (:sid, :did, :cname, true)"),
                            {"sid": ap_state_id, "did": dist_id, "cname": city_name}
                        )
                        cities_seeded += 1
                else:
                    conn.execute(
                        text("UPDATE cities_towns SET district_id = :did, is_active = true WHERE id = :cid"),
                        {"did": dist_id, "cid": c_res[0]}
                    )

            # Seed Mandals for this district
            for mandal_name in item["mandals"]:
                m_res = conn.execute(
                    text("SELECT id FROM mandals_tehsils WHERE district_id = :did AND name = :mname"),
                    {"did": dist_id, "mname": mandal_name}
                ).fetchone()

                if not m_res:
                    conn.execute(
                        text("INSERT INTO mandals_tehsils (district_id, name, is_active) VALUES (:did, :mname, true)"),
                        {"did": dist_id, "mname": mandal_name}
                    )
                    mandals_seeded += 1

        # Summary check
        total_districts = conn.execute(text("SELECT count(*) FROM districts WHERE state_id = :sid"), {"sid": ap_state_id}).scalar()
        total_cities = conn.execute(text("SELECT count(*) FROM cities_towns WHERE state_id = :sid"), {"sid": ap_state_id}).scalar()
        total_mandals = conn.execute(text("SELECT count(*) FROM mandals_tehsils m JOIN districts d ON m.district_id = d.id WHERE d.state_id = :sid"), {"sid": ap_state_id}).scalar()

        print(f"Successfully verified {label} AP Locations:")
        print(f"  - Districts in AP: {total_districts} (target: 26)")
        print(f"  - Cities/Towns in AP: {total_cities}")
        print(f"  - Mandals in AP: {total_mandals}")

if __name__ == "__main__":
    supabase_url = os.environ.get("SUPABASE_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not supabase_url:
        try:
            from app.core.config import settings
            supabase_url = settings.DATABASE_URL
        except Exception:
            supabase_url = None
    sqlite_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "velvorax-careers.db"))
    if not os.path.exists(sqlite_path):
        sqlite_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "test_app.db"))

    # Seed configured PostgreSQL/Supabase database
    if supabase_url:
        try:
            seed_db(supabase_url, "Configured PostgreSQL")
        except Exception as e:
            print(f"Error seeding configured PostgreSQL: {e}")

    # Seed Local SQLite if exists
    if os.path.exists(sqlite_path):
        try:
            seed_db(f"sqlite:///{sqlite_path}", "Local SQLite")
        except Exception as e:
            print(f"Error seeding SQLite: {e}")
