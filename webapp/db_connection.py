import os
import psycopg2
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not set in environment")

# Parse the URL to check host
parsed_url = urlparse(DATABASE_URL)

# If connecting to localhost, disable SSL automatically
if parsed_url.hostname in ("localhost", "127.0.0.1"):
    if "?" in DATABASE_URL:
        DATABASE_URL += "&sslmode=disable"
    else:
        DATABASE_URL += "?sslmode=disable"

# Create the connection
try:
    connection = psycopg2.connect(DATABASE_URL)
    print(f"Connected successfully to {parsed_url.hostname}")
except psycopg2.OperationalError as e:
    print(f"Failed to connect to {parsed_url.hostname}: {e}")
    raise
