# INIT ADMIN
import os
import psycopg2
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

# Load environment variables
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set!")

# Example: list of admins (replace with your Google Sheets data fetch)
# Each tuple = (username, email, plain_password, role)
admins = [
    ("B", "2415517benedict@kanisius.sch.id", "Fibergy8", "super_admin"),
    ("D", "2415620christian@kanisius.sch.id", "Darrelsuperadmin01", "super_admin"),
    ("DR", "2314980darrel@kanisius.sch.id", "Rondosuperadmin02", "super_admin"),
    # add the users below
    ("benadmin", "benedicthalim1@gmail.com", "Fibergy8", "admin"),
    ("adrian", "2415580adrian@kanisius.sch.id", "AdrianKS01", "admin"),
    ("aji", "2315021johannes@kanisius.sch.id", "Aji01", "admin"),
    ("albertus", "2415615albertus@kanisius.sch.id", "AlbertRocks1", "admin"),
    ("jeremy", "2315060jeremy@kanisius.sch.id", "JeremyCool2", "admin"),
    ("leander", "2314920leander@kanisius.sch.id", "LeanStrong3", "admin"),
    ("samuell", "2415609samuell@kanisius.sch.id", "SamShines4", "admin"),
    ("gregorius", "2315057gregorius@kanisius.sch.id", "GregHero5", "admin"),
    ("ian", "2415530ian@kanisius.sch.id", "IanVibes6", "admin"),
    ("christian", "2315089christian@kanisius.sch.id", "ChrisJoy7", "admin"),
    ("gerald", "2315133gerald@kanisius.sch.id", "GerPower8", "admin"),
    ("aurelius", "2315084aurelius@kanisius.sch.id", "AuriGold9", "admin"),
    ("samuel", "2415507samuel@kanisius.sch.id", "SamWise10", "admin"),
    ("ezra", "2415589ezra@kanisius.sch.id", "EzzyFly11", "admin"),
    ("kenneth", "2516056.kenneth@kanisius.sch.id", "KenStar12", "admin"),
    ("reynold", "2415438reynold@kanisius.sch.id", "ReyShine13", "admin"),
    ("muhammad", "2315034muhammad@kanisius.sch.id", "MomoFire14", "admin"),
    ("kenzie", "2415466kenzie@kanisius.sch.id", "KenZ15", "admin"),
    ("timotius", "2315076timotius@kanisius.sch.id", "TimoRock16", "admin"),
    ("eden", "2515967.eden@kanisius.sch.id", "EdenGlow17", "admin"),
    ("brandon", "2415413brandon@kanisius.sch.id", "BranCool18", "admin"),
    ("daniswara", "2315165daniswara@kanisius.sch.id", "DaniJoy19", "admin"),
    ("ethan", "2415455ethan@kanisius.sch.id", "EthanSky20", "admin"),
    ("armadeo", "2515920.armadeo@kanisius.sch.id", "ArmaWin21", "admin"),
    ("gusta", "2315135gusta@kanisius.sch.id", "GusTop22", "admin"),
    ("armand", "2415446armand@kanisius.sch.id", "Arman23", "admin"),
    ("jordan1", "2314957jordan@kanisius.sch.id", "Jordy24", "admin"),
    ("fransiskus", "2314910fransiskus@kanisius.sch.id", "FranSky25", "admin"),
    ("danendra", "22315164danendra@kanisius.sch.id", "DanCool26", "admin"),
    ("gavin", "2515985gavin@kanisius.sch.id", "GavSun27", "admin"),
    ("geraldus", "2415556geraldus@kanisius.sch.id", "Gerry28", "admin"),
    ("benedict", "2515926.benedict@kanisius.sch.id", "Bene29", "admin"),
    ("declan", "2515959.declan@kanisius.sch.id", "Deco30", "admin"),
    ("ignatius", "2415560ignatius@kanisius.sch.id", "Iggy31", "admin"),
    ("troy", "2315189troy@kanisius.sch.id", "TroyBoy32", "admin"),
    ("javier", "2315059javier@kanisius.sch.id", "JavCool33", "admin"),
    ("naveen", "2516098.naveen@kanisius.sch.id", "Nav34", "admin"),
    ("dawson", "2515958.dawson@kanisius.sch.id", "Daws35", "admin"),
    ("jordan2", "2516040.jordan@kanisius.sch.id", "Jord36", "admin"),
    ("wilbert", "2315079wilbert@kanisius.sch.id", "Wil37", "admin"),
    ("carlo", "2314778carlo@kanisius.sch.id", "CarloAdmin38", "admin"),
    ("jose", "2415320jose@kanisius.sch.id", "JoseAdmin39", "admin"),
    ("nathannael", "2315176nathanael@kanisius.sch.id", "NathanFire40", "admin"),
    ("natgio", "nathannaelgiorgio@cccup.id", "NatGio40", "admin"),

    # SMP
    ("andrew", "2515693.andrew@kanisius.sch.id", "AndrewSpark01", "admin"),
    ("richard", "2314893richard@kanisius.sch.id", "RichardStorm02", "admin"),
    ("erick", "2314717erick@kanisius.sch.id", "ErickFlash03", "admin"),
    ("jeremy2", "2515777.jeremy@kanisius.sch.id", "JeremyBlaze04", "admin"),
    ("joshua1", "2515794.joshua@kanisius.sch.id", "JoshuaQuest05", "admin"),
    ("angelo", "2515697.angelo@kanisius.sch.id", "AngeloWing06", "admin"),
    ("jayden", "2415389jayden@kanisius.sch.id", "JaydenRise07", "admin"),
    ("nelson", "2314895nelson@kanisius.sch.id", "NelsonFire08", "admin"),
    ("dru", "2415312dru@kanisius.sch.id", "DruLight09", "admin"),
    ("baptiste", "2425342baptiste@kanisius.sch.id", "BaptisteFlow10", "admin"),
    ("alexander", "2515684.alexander@kanisius.sch.id", "AlexanderCore11", "admin"),
    ("avniel", "2415271avniel@kanisius.sch.id", "AvnielWave12", "admin"),
    ("john", "2515779.john@kanisius.sch.id", "JohnStone13", "admin"),
    ("roland", "2314899roland@kanisius.sch.id", "RolandEcho14", "admin"),
    ("bastiger", "2314872bastiger@kanisius.sch.id", "BastigerSky15", "admin"),
    ("joshua2", "2415255joshua@kanisius.sch.id", "JoshuaStar16", "admin"),
    ("gerhard", "2314812gerhard@kanisius.sch.id", "GerhardQuest17", "admin"),
    ("nathanael", "2314796nathanael@kanisius.sch.id", "NathanaelWing18", "admin"),
    ("dustin", "2415313dustin@kanisius.sch.id", "DustinFlare19", "admin"),
    ("francis", "2515745.francis.kanisius.sch.id", "FrancisFire20", "admin"),
    ("lennox", "2515807lennox@kanisius.sch.id", "LennoxRise21", "admin"),
    ("fidencio", "2415347fidencio@kanisius.sch.id", "FidencioStorm22", "admin"),
    ("aiden", "2415374aiden@kanisius.sch.id", "AidenGlow23", "admin"),
    ("kenji", "2314853kenji@kanisius.sch.id", "KenjiRock24", "admin"),
    ("xavier", "2314804xavier@kanisius.sch.id", "XavierDash25", "admin"),
    ("ignatius2", "2314816ignatius@kanisius.sch.id", "IgnatiusNova26", "admin"),
    ("xavio", "2314740xavio@kanisius.sch.id", "XavioLight27", "admin"),
    ("edward", "2415242edward@kanisius.sch.id", "EdwardBlaze28", "admin"),
    ("elden", "2515735.elden@kanisius.sch.id", "EldenStorm29", "admin"),
    ("biru", "2415306biru@kanisius.sch.id", "BiruQuest30", "admin"),

    ("nathal", "2415306nathal@kanisius.sch.id", "daddyhenrikus", "admin"),
    ("givy", "2315099gideon@kanisius.sch.id", "marihothothot", "admin"),
    ("kevan", "2415662kevan@kanisius.sch.id ", "Kevandilan249", "super_admin"),
    ("pubmas", "pubmas@cccup.id", "pubmasAdmin33", "admin"),

    ("minsoc", "minsoc@cccup.id", "AMDG1927Minsoc", "admin"),
    ("basket", "basket@cccup.id", "BasketAMDG1927", "admin"),
    ("voli", "voli@cccup.id", "amdg1927CCVoli", "admin"),
    ("tenismj", "tenismj@cccup.id", "amdg1927CCtenismj", "admin"),
    ("bultang", "bultang@cccup.id", "bultangCC1927", "admin"),
    ("pencaksilat", "pencaksilat@cccup.id", "pencaksilatCC1927", "admin"),
]

# Hash passwords
admins_hashed = [
    (username, email, generate_password_hash(password), role)
    for (username, email, password, role) in admins
]

# Connect to Postgres
conn = psycopg2.connect(DATABASE_URL)
cur = conn.cursor()

inserted_ids = []

for username, email, password_hash, role in admins_hashed:
    cur.execute("""
        INSERT INTO admin (username, email, password_hash, role)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (email) DO NOTHING
        RETURNING id
    """, (username, email, password_hash, role))
    
    result = cur.fetchone()
    if result:
        inserted_ids.append(result[0])
        print(f"Inserted admin {username} with ID {result[0]}")
    else:
        print(f"Admin with email {email} already exists, skipping.")

conn.commit()
print("All new admins inserted with IDs:", inserted_ids)

cur.close()
conn.close()