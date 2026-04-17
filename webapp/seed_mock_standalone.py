import os
import random
import string
from datetime import datetime, date
import psycopg2
from werkzeug.security import generate_password_hash
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("DATABASE_URL not set. Please set it in .env or environment.")
    exit(1)

def generate_custom_id(comp_prefix, jenjang):
    suffix = "A" if jenjang == "SMA" else "P"
    random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"{comp_prefix}-{suffix}-{random_part}"

def seed():
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        print("Connected to database.")

        # 1. Create Mock Admin
        admin_pass = generate_password_hash("admin123")
        cur.execute("""
            INSERT INTO admin (username, email, password_hash, role)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (email) DO NOTHING
            RETURNING id
        """, ("admin_mock", "admin@cccup.id", admin_pass, "super_admin"))
        res = cur.fetchone()
        if res:
            print(f"Created admin_mock (ID: {res[0]})")
        else:
            print("admin_mock already exists.")

        # 2. Mock Teams
        mock_teams = [
            {
                "name": "Budi Santoso", "email": "budi@sma1.sch.id", "phone": "628123456789",
                "teamname": "SMA 1 Tigers", "school": "SMA Negeri 1 Jakarta",
                "comp_id": "mini-soccer", "comp_prefix": "MS", "jenjang": "SMA",
                "status": "PENDING",
                "members": [
                    {"name": "Budi Santoso", "gender": "Laki-laki", "grade": "11", "nisn": "1234567890"},
                    {"name": "Anas Perkasa", "gender": "Laki-laki", "grade": "11", "nisn": "1234567891"},
                    {"name": "Candra Wijaya", "gender": "Laki-laki", "grade": "10", "nisn": "1234567892"},
                ]
            },
            {
                "name": "Siti Aminah", "email": "siti@smp2.sch.id", "phone": "628987654321",
                "teamname": "SMP 2 Melati", "school": "SMP Negeri 2 Jakarta",
                "comp_id": "modern-dance", "comp_prefix": "MD", "jenjang": "SMP",
                "status": "ACCEPTED",
                "members": [
                    {"name": "Siti Aminah", "gender": "Perempuan", "grade": "8", "nisn": "2234567890"},
                    {"name": "Rina Rose", "gender": "Perempuan", "grade": "9", "nisn": "2234567891"},
                ]
            },
            {
                "name": "Kevin Sanjaya", "email": "kevin@sma3.sch.id", "phone": "628111222333",
                "teamname": "SMA 3 Smashers", "school": "SMA Negeri 3 Jakarta",
                "comp_id": "basket-putra", "comp_prefix": "BA", "jenjang": "SMA",
                "status": "SUBMITTED",
                "members": [
                    {"name": "Kevin Sanjaya", "gender": "Laki-laki", "grade": "12", "nisn": "3234567890"},
                    {"name": "Marcus Gideon", "gender": "Laki-laki", "grade": "12", "nisn": "3234567891"},
                ]
            }
        ]

        for team in mock_teams:
            user_id_custom = generate_custom_id(team["comp_prefix"], team["jenjang"])
            pass_hash = generate_password_hash("password123")
            
            # Insert User
            cur.execute("""
                INSERT INTO users (user_id, name, email, phone, password_hash, user_type)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (email) DO NOTHING
                RETURNING id
            """, (user_id_custom, team["name"], team["email"], team["phone"], pass_hash, 'Participant'))
            
            user_res = cur.fetchone()
            if not user_res:
                print(f"User {team['email']} already exists.")
                continue
            
            u_id = user_res[0]
            print(f"Inserted user {team['email']} (ID: {u_id})")

            # Insert Registration Info
            cur.execute("""
                INSERT INTO registration_info (user_id, teamname, school, competition_id, jenjang, status, bank)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (u_id, team["teamname"], team["school"], team["comp_id"], team["jenjang"], team["status"], "BCA"))

            # Insert Members
            for m in team["members"]:
                cur.execute("""
                    INSERT INTO members (user_id, name, gender, birth, grade, nisn)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (u_id, m["name"], m["gender"], date(2008, 1, 1), m["grade"], m["nisn"]))
                m_id = cur.fetchone()[0]

                # Member File
                cur.execute("""
                    INSERT INTO member_files (member_id, file_type, url, nickname)
                    VALUES (%s, %s, %s, %s)
                """, (m_id, "kartu_pelajar", "https://res.cloudinary.com/dummy/kp.pdf", "kp.pdf"))

            # Team File
            cur.execute("""
                INSERT INTO registration_files (user_id, file_type, url, nickname)
                VALUES (%s, %s, %s, %s)
            """, (u_id, "bukti_pembayaran", "https://res.cloudinary.com/dummy/tf.pdf", "tf.pdf"))

        conn.commit()
        print("Done Seeding Standalone!")
        cur.close()
        conn.close()

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    seed()
