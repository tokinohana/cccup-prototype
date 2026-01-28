from flask import request
from webapp.db import db
from webapp.admin.models import AdminLog
from webapp.registration.models import RegistrationFile, MemberOtherInfo, MemberFile, OtherInfo
from webapp.registration.utils import database_naming

import requests
import json

def log_admin_action(admin_id, action):
    log_entry = AdminLog(
        admin_id=admin_id,
        action=action,
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent')
    )
    db.session.add(log_entry)
    db.session.commit()

def update_or_insert_other_info(user, key, value):
    info = next((i for i in user.other_info if i.key == key), None)
    if info:
        info.value = value
    else:
        db.session.add(OtherInfo(user=user, key=key, value=value))

def update_or_insert_regis_file(user, file_type, url):
    f = next((f for f in user.regis_files if f.file_type == file_type), None)
    if f:
        f.url = url
    else:
        db.session.add(RegistrationFile(user=user, file_type=file_type, url=url, nickname=file_type))

def update_or_insert_member_other_info(member, key, value):
    info = next((i for i in member.other_info if i.key == key), None)
    if info:
        info.value = value
    else:
        db.session.add(MemberOtherInfo(member=member, key=key, value=value))

def update_or_insert_member_file(member, file_type, url):
    f = next((f for f in member.files if f.file_type == file_type), None)
    if f:
        f.url = url
    else:
        db.session.add(MemberFile(member=member, file_type=file_type, url=url, nickname=file_type))

def integer_validator(data_dict, key, default=0):
    try:
        return int(data_dict.get(key, default))
    except (ValueError, TypeError):
        return default

def parse_file_url(file_obj, use_label=False):
    """
    Parse Cloudinary URL (json/plain) and return (url, filename).
    If use_label=True, filename is based on file_type mapping.
    """
    try:
        if file_obj.url.strip().startswith('{'):
            data = json.loads(file_obj.url)
            url = data.get("secure_url")
        else:
            url = file_obj.url

        if use_label:
            # map to human-readable label
            base_name = database_naming.get(file_obj.file_type, file_obj.file_type).replace(" ", "_")
        else:
            # fallback to stored nickname or file_type
            base_name = getattr(file_obj, "nickname", file_obj.file_type)

        if not base_name.lower().endswith(".pdf"):
            base_name += ".pdf"

        return url, base_name
    except Exception as e:
        print(f"[ERROR] Parsing file URL for {file_obj}: {e}")
        return None, None

def add_file_to_zip(zip_file, url, filename):
    """
    Download file content and write into ZIP.
    """
    try:
        resp = requests.get(url)
        if resp.status_code == 200:
            zip_file.writestr(filename, resp.content)
        else:
            print(f"[WARN] Could not download {url}, status code {resp.status_code}")
    except Exception as e:
        print(f"[ERROR] Could not fetch {url}: {e}")

# EVAL: Tahun depan normalize the database ya. Biar gk kyk gini.
def normalize_gender(value: str) -> str:
    if not value:
        return ""
    value = value.strip()
    if value in ["M", "Laki-laki", "Male"]:
        return "Laki-laki"
    if value in ["F", "Perempuan", "Female"]:
        return "Perempuan"
    return value  # fallback, so it doesn’t crash
