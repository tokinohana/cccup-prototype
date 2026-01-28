import cloudinary.uploader
import mimetypes
import re
import requests
from urllib.parse import urlparse
from werkzeug.utils import secure_filename
from datetime import datetime
import random, string
from webapp.registration.comp_metadata import competitions
from cloudinary.uploader import destroy

def generate_custom_id(comp_key: str, jenjang: str) -> str:
    """
    Generate custom user ID of format:
    <short-id>-<jenjang-suffix>-<random6>
    Example: MS-P-5a8DGX
    """
    # 1. Get short-id from metadata
    comp = competitions.get(comp_key)
    if not comp:
        raise ValueError(f"Competition '{comp_key}' not found in competitions (metadata)")
    short_id = comp["short-id"]

    # 2. Map jenjang to suffix (SMP = P, SMA = A)
    jenjang_map = {"SMP": "P", "SMA": "A"}
    suffix = jenjang_map.get(jenjang.upper(), "X")

    # 3. Generate random 6-char alphanumeric string
    random_part = ''.join(random.choices(string.ascii_letters + string.digits, k=6))

    return f"{short_id}-{suffix}-{random_part}"

def extract_public_id(url):
    """
    Extract Cloudinary public_id from the full URL
    """
    # Remove the domain and version
    match = re.search(r'/upload/(?:v\d+/)?(.+)\.\w+$', url)
    if match:
        return match.group(1)
    return None

database_naming = {
    "kartu_pelajar": "Kartu Pelajar",
    "pas_foto": "Pas Foto",
    "tempat_lahir": "Tempat Lahir",
    "izin_sekolah": "Izin Sekolah",
    "coach_name": "Nama Pelatih",
    "coach_email": "Email Pelatih",
    "coach_phone": "Nomor Telepon Pelatih  (62)",
    "akte_kelahiran": "Akte Kelahiran",
    "fotocopy_rapor": "Bukti Foto Copy Rapor (Bagian Identitas)",
    "pernyataan_bukan_atlet": "Surat Pernyataan Bukan Atlet Prestasi",
    "selfie": "Foto Dengan Kartu Pelajar",
    "name": "Nama",
    "phone": "Nomor Telepon",
    "birth": "Tanggal Lahir",
    "grade": "Kelas",
    "pernyataan": "Surat Pernyataan",
    "berat": "Berat Badan (kg)",
    "tinggi": "Tinggi Badan (cm)",
    "sertifikat_sabuk": "Sertifikat Sabuk",
}

base_inputs = {
    "name": {
        "type": "text",
        "label": "Nama"
    },
    "email": {
        "type": "email",
        "label": "Email"
    },
    "phone": {
        "type": "tel",
        "label": "Nomor Telepon (62)"
    },
    "birth": {
        "type": "date",
        "label": "Tanggal Lahir"
    },
    "gender": {
        "type": "select",
        "label": "Gender",
        "options": ["Laki-laki", "Perempuan"]
    },
    "grade": {
        "type": "number",
        "label": "Kelas"
    },
    "nisn": {
        "type": "number",
        "label": "Nomor Induk Siswa Nasional"
    },
}

file_fields = []

def upload_member_file(file_info, file_type, member_name, user_id, member_id=None):
    """
    Process a Cloudinary-uploaded member file (no re-uploading).

    Parameters
    ----------
    file_info : dict or str
        Either a dict like {"secure_url": "...", "original_filename": "..."}
        or just a string secure_url (fallback).
    file_type : str
        The type of file (e.g., 'nisn', 'kartu_pelajar').
    member_name : str
        The name of the member.
    user_id : int
        The ID of the team captain.
    member_id : int, optional
        The ID of the team member (not used here, but kept for consistency).

    Returns
    -------
    dict
        {"url": str, "nickname": str}
    """
    if not file_info:
        raise ValueError("No file info provided for upload_member_file")

    if isinstance(file_info, str):
        # legacy: just a URL string
        secure_url = file_info
        nickname = file_type
    elif isinstance(file_info, dict):
        secure_url = file_info.get("secure_url")
        nickname = file_info.get("original_filename", file_type)
    else:
        raise TypeError("file_info must be a dict or string")

    if not secure_url:
        raise ValueError("File info is missing secure_url")

    return {"url": secure_url, "nickname": nickname}

def assign_member_field(member, key, dtype, value, form=None):
    """
    Assigns a value to a member field based on its data type.
    Works for both base_inputs and dynamic extra fields.
    """
    key_lower = key.lower()
    field_def = base_inputs.get(key_lower)  # Get definition if in base_inputs

    # Figure out actual field type
    if isinstance(dtype, dict):
        field_type = dtype.get("type", "").lower()
    elif isinstance(field_def, dict):
        field_type = field_def.get("type", "").lower()
    else:
        field_type = str(dtype).lower()

    # --- Handle base inputs ---
    if key_lower in base_inputs:
        if value is None or value == "":
            return  # skip empty values for required fields, let form validation catch it

        try:
            if field_type in ("text", "email", "tel"):
                setattr(member, key_lower, value.strip())

            elif field_type == "date":
                setattr(member, key_lower, datetime.strptime(value, "%Y-%m-%d"))

            elif field_type == "number":
                setattr(member, key_lower, int(value))

            elif field_type == "select":
                setattr(member, key_lower, value.strip())

            else:
                # fallback: just set as string
                setattr(member, key_lower, value.strip())

        except Exception as e:
            raise ValueError(f"Invalid value for '{key}' ({field_type}): {value} → {e}")

    # --- Handle extra fields ---
    else:
        member._other_info_updates = getattr(member, "_other_info_updates", {})

        if isinstance(dtype, dict):
            if dtype.get("multiple"):
                if not form:
                    raise ValueError(f"Form object is required for multiple-select field '{key}'")
                values = form.getlist(f"{key}[]")
                member._other_info_updates[key_lower] = ",".join(v.strip() for v in values if v)
            elif dtype.get("select"):
                member._other_info_updates[key_lower] = value.strip() if value else ""
            else:
                member._other_info_updates[key_lower] = value.strip() if value else ""
        else:
            member._other_info_updates[key_lower] = value.strip() if value else ""

def commit_member_other_info(member):
    """
    Save dynamic fields to MemberOtherInfo.
    Updates existing keys if present, inserts otherwise.
    """
    from webapp.registration.models import MemberOtherInfo, db

    if not hasattr(member, '_other_info_updates'):
        return

    if not member.id:
        raise ValueError("Member ID must exist before committing other_info.")

    for key, value in member._other_info_updates.items():
        if not isinstance(key, str):
            raise TypeError(f"Dynamic field key must be string, got {type(key)}")

        if value is not None and not isinstance(value, str):
            raise TypeError(f"Dynamic field '{key}' value must be str or None, got {type(value)}")

        # update-or-insert
        existing = next((info for info in member.other_info if info.key == key), None)
        if existing:
            existing.value = value or ""
        else:
            db.session.add(MemberOtherInfo(
                member_id=member.id,
                key=key,
                value=value or ""
            ))

        # Optional debug
        print(f"[Member:{member.id}] {key} -> {value!r}")

    # cleanup temp attr
    del member._other_info_updates

def get_member_extra_field(member, key):
    return next((info.value for info in member.other_info if info.key == key), None)

def get_member_extra_dict(member):
    return {info.key: info.value for info in member.other_info}

def get_user_extra_field(user, key):
    """
    Returns the value of a specific dynamic field from user.other_info, or None.
    """
    return next((info.value for info in user.other_info if info.key == key), None)

def get_user_extra_dict(user):
    """
    Returns a dict of key-value pairs from user's `other_info` (dynamic fields).
    """
    return {info.key: info.value for info in user.other_info}

def get_required_regis_files():
    return {
        "bukti_pembayaran": "Bukti Pembayaran (*.pdf)",
        "kartu_pelajar": "Kartu Pelajar (*.pdf)",
        "selfie": "Selfie dengan Kartu Pelajar (*.pdf)",
        "pernyataan": "Surat Pernyataan (*.pdf)",
        "izin_sekolah": "Izin Sekolah (*.pdf)",
        "surat_keterangan": "Surat Keterangan Siswa (*.pdf)",
    }

def preprocess_comp_inputs(comp_conf, extra_key=None, base=None, file_fields=None):
    """
    Merge base inputs + extra inputs under extra_key + file_fields into a single dict.

    Args:
        comp_conf (dict): The competition config dictionary for one jenjang.
        extra_key (str, optional): The key inside comp_conf for extra inputs (e.g. "anggota").
        base (dict, optional): Base inputs dict {key: dtype}.
        file_fields (list[str], optional): List of keys to mark as "File".

    Returns:
        dict: Merged {key: dtype} dictionary.
    """
    base = base or {}
    file_fields = file_fields or []

    # Start with base inputs copy to avoid mutation
    inputs = base.copy()

    # Merge extra inputs from comp_conf if extra_key is provided
    if extra_key and extra_key in comp_conf:
        extra_inputs = comp_conf.get(extra_key, {})
        inputs.update(extra_inputs)

    # Add file fields as "File"
    for f in file_fields:
        inputs[f] = "File"

    return inputs