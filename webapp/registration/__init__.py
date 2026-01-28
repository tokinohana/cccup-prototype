# work: ctrl + f todo
# subkategori might be prone to bugging
from flask import Blueprint, render_template, redirect, url_for, flash, session, request, abort
from werkzeug.security import generate_password_hash
from webapp.db import db
from webapp.registration.models import User, RegistrationInfo, Member, RegistrationFile, RegisStatus, MemberFile, MemberOtherInfo, OtherInfo
from webapp.registration.forms import LoginForm, DaftarForm
from webapp.login_decor import regis_login_required
#TODO: work on .utils imports
from webapp.registration.utils import *
from webapp.registration.comp_metadata import competitions
from datetime import datetime, timezone

import json

from flask import current_app

from werkzeug.utils import secure_filename

registration_bp = Blueprint(
    'registration_bp', __name__,
    template_folder='templates',
    static_folder='static',
    static_url_path='/static/registration_bp',
)

"""
Routes:
    /daftar/<lomba>/<jenjang> - Signup Page
    /dashboard - Registration Dashboard
    /add_member, /edit_member/<name>, /delete_member/<name>
    /upload_file/<file_type>
    /submit & /unsubmit
    /add_info
"""

# @registration_bp.route('/<competition>/<jenjang>', methods=['GET', 'POST'])
# def daftar(competition, jenjang):
#     # --- Normalize jenjang (URLs are lowercase, metadata uses uppercase) ---
#     jenjang_key = jenjang.upper()

#     # --- Validate competition and jenjang ---
#     comp = competitions.get(competition)
#     if not comp or jenjang_key not in comp.get("jenjang", []):
#         abort(404)  # invalid competition or jenjang

#     form = DaftarForm()

#     if form.validate_on_submit():
#         email = form.email.data
#         password = form.password.data
#         team_name = form.tim.data
#         school = form.sekolah.data
#         phone = form.phone.data

#         # --- Check duplicate email ---
#         if User.query.filter_by(email=email).first():
#             flash("Email sudah terdaftar", "danger")
#             return redirect(url_for("registration_bp.daftar", competition=competition, jenjang=jenjang))

#         # --- Create new user ---
#         user = User(
#             email=email,
#             name=team_name,
#             phone=phone,
#             competition=competition,
#             jenjang=jenjang_key   # save uppercase for consistency in DB
#         )
#         user.set_password(password)
#         db.session.add(user)
#         db.session.commit()

#         # --- Create registration info ---
#         reg = RegistrationInfo(
#             user_id=user.id,
#             teamname=team_name,
#             school=school,
#             competition_id=competition,
#             jenjang=jenjang_key   # store uppercase in DB
#         )
#         db.session.add(reg)
#         db.session.commit()

#         # --- Save session ---
#         session["regis_user"] = {
#             "id": user.id,
#             "user_id": user.user_id,
#             "email": user.email,
#             "role": "user"
#         }

#         flash("Pendaftaran berhasil! Selamat datang 👋", "success")
#         return redirect(url_for("registration_bp.dashboard"))

#     return render_template(
#         "registration/daftar.html",
#         form=form,
#         competition=competition,
#         jenjang=jenjang,            # lowercase for URL
#         comp_meta=comp[jenjang_key] # pass the right jenjang metadata
#     )


@registration_bp.route('/<competition>/<jenjang>', methods=['GET', 'POST'])
def daftar(competition, jenjang):
      return render_template(
        "registration/closed.html",
    ) 

@registration_bp.route('/dashboard', methods=["GET"])
@regis_login_required
def dashboard():
    import json  # ensure json is imported

    user_id = session['regis_user']['id']
    user = User.query.get(user_id)
    if not user:
        return "User not found", 404

    regis = user.regis_info
    if not regis:
        return "Registration info not found", 404

    comp_id = regis.competition_id
    jenjang = regis.jenjang.upper()

    # --- Load competition metadata ---
    try:
        comp_meta = competitions[comp_id]
        jenjang_meta = comp_meta[jenjang]
    except KeyError as e:
        print(f"[ERROR] Metadata missing: {e}")
        return "Invalid competition or jenjang metadata", 500

    extra_section = jenjang_meta.get("extra", {})
    team_inputs = extra_section.get("tim", {})
    subkategori_choices = jenjang_meta.get("subkategori", [])
    member_req = jenjang_meta.get("players", [0, 0])

    required_regis_files = get_required_regis_files()

    regis_file_objects = {
        f.file_type: f
        for f in user.regis_files
        if f.file_type in required_regis_files
    }

    # Team-level dynamic info
    other_info_data = get_user_extra_dict(user)
    other_info_dict = {info.key: info.value for info in user.other_info}

    # --- Prepare members data with clean file URLs ---
    members_data_clean = []
    for m in user.members:
        extra = get_member_extra_dict(m)
        files_clean = []

        for f in m.files:
            url = f.url
            nickname = f.nickname or f.file_type

            # Parse JSON string if needed
            if isinstance(f.url, str) and f.url.startswith('{') and f.url.endswith('}'):
                try:
                    data = json.loads(f.url)
                    url = data.get("secure_url", url)
                    nickname = data.get("original_filename", nickname)
                except Exception:
                    pass  # fallback to original url and nickname

            files_clean.append({
                "file_type": f.file_type,
                "url": url,
                "nickname": nickname
            })

        members_data_clean.append({
            "member": m,
            "extra": extra,
            "files": files_clean
        })

    # Status display mapping
    status_map = {
        "ACCEPTED": "Accepted",
        "PENDING": "Pending",
        "PENDINGTF": "Waiting for Payment",
        "SUBMITTED": "Submitted",
        "REVIEWED": "Reviewed",
        "REJECTED": "Out of Quota",
    }

    return render_template(
        'registration/user_dashboard.html',
        status_map=status_map,
        user_data=user,
        regis_info=regis,
        regis_files=required_regis_files,
        regis_file_objects=regis_file_objects,
        jenjang_meta=jenjang_meta,
        team_inputs=team_inputs,
        other_info_data=other_info_data,
        other_info_dict=other_info_dict,
        member_req=member_req,
        min_members=member_req[0],
        max_members=member_req[1],
        member_c=len(user.members),
        comp=comp_id,
        error=request.args.get('error'),
        subkategori_choices=subkategori_choices,
        competition_name=comp_meta.get("name", ""),
        sop_url=comp_meta.get("sop", ""),
        database_naming=database_naming,
        members_data=members_data_clean,  # cleaned
        RegisStatus=RegisStatus,
        cloud_name=current_app.config["CLOUDINARY_CLOUD_NAME"],
        upload_preset=current_app.config["CLOUDINARY_UPLOAD_PRESET"]
    )

@registration_bp.route('/save-subkategori', methods=["POST"])
@regis_login_required
def save_subkategori():
    user_id = session['regis_user']['id']
    member_id = request.form.get("member_id")
    selected_sk = request.form.get("subkategori")

    if not member_id or not selected_sk:
        return "Missing member ID or subkategori", 400

    member = Member.query.filter_by(id=member_id, user_id=user_id).first()
    if not member:
        return "Member not found", 404

    # Validate against comp_metadata
    regis = RegistrationInfo.query.filter_by(user_id=user_id).first()
    if not regis:
        return "No registration info", 404

    comp_id = regis.competition_id
    jenjang = regis.jenjang.upper()

    try:
        allowed = competitions[comp_id][jenjang].get("subkategori", [])
    except KeyError:
        return "Invalid competition metadata", 500

    if selected_sk not in allowed:
        return "Invalid subkategori", 400

    member.subkategori = selected_sk
    db.session.commit()
    return redirect(url_for("registration_bp.dashboard"))

# Handle the uploaded file here
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@registration_bp.route('/upload/<file_type>', methods=["POST"])
@regis_login_required
def upload_file(file_type):
    # Get JSON string from hidden input
    file_info_str = request.form.get(file_type)
    if not file_info_str:
        flash("No file info received.", "error")
        return redirect(url_for('registration_bp.dashboard'))

    import json
    try:
        data = json.loads(file_info_str)
    except json.JSONDecodeError:
        flash("Invalid file info.", "error")
        return redirect(url_for('registration_bp.dashboard'))

    secure_url = data.get("secure_url")
    original_filename = data.get("original_filename", file_type)

    if not secure_url:
        flash("Upload failed.", "error")
        return redirect(url_for('registration_bp.dashboard'))

    # Ensure only PDF
    if not secure_url.lower().endswith(".pdf"):
        flash("Only PDF files are allowed.", "error")
        return redirect(url_for('registration_bp.dashboard'))

    user_id = session['regis_user']['id']
    user = User.query.get(user_id)

    file_data = upload_member_file(
        {"secure_url": secure_url, "original_filename": original_filename},
        file_type=file_type,
        member_name="captain",   # fixed label for captain’s own docs
        user_id=user.id
    )

    existing = RegistrationFile.query.filter_by(user_id=user.id, file_type=file_type).first()
    if existing:
        existing.url = file_data["url"]
        existing.nickname = file_data["nickname"]
    else:
        db.session.add(RegistrationFile(
            user_id=user.id,
            file_type=file_type,
            url=file_data["url"],
            nickname=file_data["nickname"]
        ))

    db.session.commit()
    flash("PDF berhasil diunggah.", "success")
    return redirect(url_for('registration_bp.dashboard'))

@registration_bp.route('/delete_file/<file_type>', methods=["POST"])
@regis_login_required
def delete_file(file_type):
    import os
    from urllib.parse import urlparse

    user_id = session['regis_user']['id']
    reg_file = RegistrationFile.query.filter_by(user_id=user_id, file_type=file_type).first()

    if not reg_file:
        flash(f"No file to delete for {file_type}.", "error")
        return redirect(url_for('registration_bp.dashboard'))

    # Only handle PDFs
    if not reg_file.url.lower().endswith(".pdf"):
        flash("Only PDF files can be deleted through this route.", "error")
        return redirect(url_for('registration_bp.dashboard'))

    try:
        # Parse URL to get public_id reliably
        parsed_url = urlparse(reg_file.url)
        path_parts = parsed_url.path.lstrip("/").split("/")  # e.g., ['uploads', 'abcd', 'document.pdf']
        filename = path_parts[-1]
        folder_path = "/".join(path_parts[:-1])               # e.g., 'uploads/abcd'
        public_id = f"{folder_path}/{os.path.splitext(filename)[0]}"  # uploads/abcd/document

        # Use resource_type="raw" for PDFs
        cloudinary.uploader.destroy(public_id, resource_type="raw")
    except Exception as e:
        print("Cloudinary deletion error:", e)
        flash("Failed to delete file from Cloudinary, but removed from database.", "warning")

    # Delete from DB
    db.session.delete(reg_file)
    db.session.commit()
    flash(f"{file_type} PDF has been deleted.", "success")

    return redirect(url_for('registration_bp.dashboard'))


@registration_bp.route('/add_member', methods=['GET', 'POST'])
@regis_login_required
def add_member():
    user_id = session['regis_user']['id']
    user = User.query.get_or_404(user_id)
    regis = user.regis_info
    if not regis or regis.status != RegisStatus.PENDING:
        flash("Pendaftaran telah dikirim atau belum tersedia.", "error")
        return redirect(url_for('registration_bp.dashboard'))
    
    competition_id = regis.competition_id
    jenjang = regis.jenjang.upper()
    try:
        comp_conf = competitions[competition_id][jenjang]
    except KeyError:
        flash("Data kompetisi atau jenjang tidak valid.", "error")
        return redirect(url_for('registration_bp.dashboard'))
    
    # Validate max team member limit
    max_members = comp_conf.get("players", [0, 0])[1]
    if max_members and len(user.members) >= max_members:
        flash("Jumlah anggota tim telah mencapai batas maksimum.", "error")
        return redirect(url_for('registration_bp.dashboard'))

    subkategori_choices = comp_conf.get("subkategori", [])
    extra_fields = comp_conf.get("extra", {}).get("anggota", {})

    # Identify file fields from metadata
    file_fields = [key for key, value in extra_fields.items() if value == "File"]

    # Build gender options dynamically
    allowed_genders = comp_conf.get("gender", [])  # e.g. ["M", "F", "U"]
    gender_input = {
        "gender": {
            "type": "select",
            "label": "Gender",
            "options": [
                option
                for g in allowed_genders
                for option in (
                    ["Laki-laki", "Perempuan"] if g == "U"
                    else ["Laki-laki"] if g == "M"
                    else ["Perempuan"]
                )
            ]
        }
    }

    all_inputs = {
        **base_inputs,
        **gender_input,   # overwrite the base gender field
        **extra_fields,
        **{f: "File" for f in file_fields}
    }
    input_naming = {key: database_naming.get(key.lower(), key) for key in all_inputs}
    
    if request.method == "POST":
        form = request.form

        # preserve form data
        form_data = {}
        for key in all_inputs:
            if isinstance(all_inputs[key], dict) and 'multiple' in all_inputs[key]:
                form_data[key] = form.getlist(key + '[]')
            else:
                form_data[key] = form.get(key)
        form_data['subkategori'] = form.get('subkategori', '')

        # Validation
        errors = []
        if not form.get("name", "").strip():
            errors.append("Nama tidak boleh kosong.")
        if not form.get("email", "").strip():
            errors.append("Email tidak boleh kosong.")
        if not form.get("phone", "").strip() or not form.get("phone", "").strip().isnumeric():
            errors.append("Nomor telepon tidak boleh kosong atau tidak valid.")
        if not form.get("birth", "").strip():
            errors.append("Tanggal lahir tidak boleh kosong.")
        if not form.get("grade", "").strip():
            errors.append("Kelas tidak boleh kosong.")
        if subkategori_choices and not form.get("subkategori", "").strip():
            errors.append("Subkategori tidak boleh kosong.")

        # Validate gender
        gender_val = form.get("gender", "").strip()
        gender_map = {"M": "Laki-laki", "F": "Perempuan"}
        allowed_labels = [gender_map[g] for g in allowed_genders if g in gender_map]
        if allowed_labels and gender_val not in allowed_labels:
            errors.append("Gender tidak valid untuk kompetisi dan jenjang ini.")

        # validate dynamic extra fields
        for key, dtype in extra_fields.items():
            value = form.get(key)
            if isinstance(dtype, dict):
                continue
            dtype_lower = dtype.lower()
            if dtype_lower in ("number", "integer"):
                if not value or not value.strip():
                    errors.append(f"Field '{key}' tidak boleh kosong.")
                else:
                    try:
                        if float(value) == 0:
                            errors.append(f"Field '{key}' tidak boleh 0.")
                    except ValueError:
                        errors.append(f"Field '{key}' harus berupa angka yang valid.")
            elif dtype_lower == "string":
                if not value or not value.strip():
                    errors.append(f"Field '{key}' tidak boleh kosong.")
            elif dtype_lower == "date":
                if not value or not value.strip():
                    errors.append(f"Field '{key}' tidak boleh kosong.")
                else:
                    try:
                        datetime.strptime(value, "%Y-%m-%d")
                    except ValueError:
                        errors.append(f"Field '{key}' harus berupa tanggal yang valid (YYYY-MM-DD).")

        if errors:
            for error in errors:
                flash(error, "error")
            return render_template(
                'registration/add_member.html',
                inputs=all_inputs,
                input_naming=input_naming,
                sub=subkategori_choices,
                member_data=form_data,
                file_map={},
                file_fields=file_fields,
                cloud_name=current_app.config["CLOUDINARY_CLOUD_NAME"],
                upload_preset=current_app.config["CLOUDINARY_UPLOAD_PRESET"]
            )

        # create & assign fields
        member = Member(user_id=user.id)
        try:
            for key, dtype in all_inputs.items():
                if dtype == "File":
                    continue
                raw_value = None if isinstance(dtype, dict) and "multiple" in dtype else form.get(key)
                assign_member_field(member, key, dtype, raw_value, form=form)
        except ValueError as e:
            db.session.rollback()
            flash(f"Field validation error: {str(e)}", "error")
            return render_template(
                'registration/add_member.html',
                inputs=all_inputs,
                input_naming=input_naming,
                sub=subkategori_choices,
                member_data=form_data,
                file_map={},
                file_fields=file_fields,
                cloud_name=current_app.config["CLOUDINARY_CLOUD_NAME"],
                upload_preset=current_app.config["CLOUDINARY_UPLOAD_PRESET"]
            )

        if subkategori_choices:
            member.subkategori = form.get("subkategori", "")

        db.session.add(member)
        db.session.flush()

        # Handle file fields from Cloudinary JSON
        try:
            for field in file_fields:
                file_info_raw = form.get(field)
                if not file_info_raw:
                    continue

                try:
                    file_info = json.loads(file_info_raw)
                except Exception:
                    file_info = {"secure_url": file_info_raw}

                file_data = upload_member_file(file_info, field, member.name or "member", user.id, member.id)

                member.files.append(MemberFile(
                    member_id=member.id,
                    file_type=field,
                    url=file_data["url"],
                    nickname=file_data["nickname"]
                ))
        except Exception as e:
            db.session.rollback()
            flash(f"Failed to upload file: {str(e)}", "error")
            return render_template(
                'registration/add_member.html',
                inputs=all_inputs,
                input_naming=input_naming,
                sub=subkategori_choices,
                member_data=form_data,
                file_map={},
                file_fields=file_fields,
                cloud_name=current_app.config["CLOUDINARY_CLOUD_NAME"],
                upload_preset=current_app.config["CLOUDINARY_UPLOAD_PRESET"]
            )

        try:
            commit_member_other_info(member)
        except Exception as e:
            db.session.rollback()
            flash(f"Failed to save member extra info: {str(e)}", "error")
            return render_template(
                'registration/add_member.html',
                inputs=all_inputs,
                input_naming=input_naming,
                sub=subkategori_choices,
                member_data=form_data,
                file_map={},
                file_fields=file_fields,
                cloud_name=current_app.config["CLOUDINARY_CLOUD_NAME"],
                upload_preset=current_app.config["CLOUDINARY_UPLOAD_PRESET"]
            )

        db.session.commit()
        flash("Anggota berhasil ditambahkan.", "success")
        return redirect(url_for('registration_bp.dashboard'))

    # GET
    member_data = {k: "" for k in all_inputs.keys()}
    return render_template(
        'registration/add_member.html',
        inputs=all_inputs,
        input_naming=input_naming,
        sub=subkategori_choices,
        member_data=member_data,
        file_map={},
        file_fields=file_fields,
        cloud_name=current_app.config["CLOUDINARY_CLOUD_NAME"],
        upload_preset=current_app.config["CLOUDINARY_UPLOAD_PRESET"]
    )

@registration_bp.route("/edit_member/<int:member_id>", methods=["GET", "POST"])
@regis_login_required
def edit_member(member_id):
    user_id = session['regis_user']['id']
    user = User.query.get_or_404(user_id)
    regis = user.regis_info
    if not regis or regis.status != RegisStatus.PENDING:
        flash("Pendaftaran tidak dapat diedit.", "error")
        return redirect(url_for("registration_bp.dashboard"))

    member = Member.query.filter_by(id=member_id, user_id=user.id).first_or_404()

    competition_id = regis.competition_id
    jenjang = regis.jenjang.upper()
    try:
        comp_conf = competitions[competition_id][jenjang]
    except KeyError:
        flash("Metadata tidak ditemukan.", "error")
        return redirect(url_for("registration_bp.dashboard"))
    
    # --- Build metadata ---
    subkategori_choices = comp_conf.get("subkategori", [])
    extra_fields = comp_conf.get("extra", {}).get("anggota", {})

    # Identify file fields
    file_fields = [key for key, value in extra_fields.items() if value == "File"]

    # Build gender options
    allowed_genders = comp_conf.get("gender", [])  # e.g. ["M"], ["F"], ["U"]
    gender_options = []
    for g in allowed_genders:
        if g == "U":
            gender_options.extend(["Laki-laki", "Perempuan"])
        elif g == "M":
            gender_options.append("Laki-laki")
        elif g == "F":
            gender_options.append("Perempuan")

    # Update base_inputs with gender options
    base_inputs_with_gender = base_inputs.copy()
    base_inputs_with_gender["gender"]["options"] = gender_options

    # Final input schema
    all_inputs = {
        **base_inputs_with_gender,
        **extra_fields,
        **{f: "File" for f in file_fields}
    }
    input_naming = {key: database_naming.get(key.lower(), key) for key in all_inputs}

    # --- POST ---
    if request.method == "POST":
        form = request.form

        # Preserve form data
        form_data = {}
        for key in all_inputs:
            if isinstance(all_inputs[key], dict) and 'multiple' in all_inputs[key]:
                form_data[key] = form.getlist(key + '[]')
            else:
                form_data[key] = form.get(key)
        form_data['subkategori'] = form.get('subkategori', '')

        # --- Validation ---
        errors = []
        if not form.get("name", "").strip():
            errors.append("Nama tidak boleh kosong.")
        if not form.get("email", "").strip():
            errors.append("Email tidak boleh kosong.")
        if not form.get("phone", "").strip() or not form.get("phone", "").strip().isnumeric():
            errors.append("Nomor telepon tidak boleh kosong atau tidak valid.")
        if not form.get("birth", "").strip():
            errors.append("Tanggal lahir tidak boleh kosong.")
        if not form.get("grade", "").strip():
            errors.append("Kelas tidak boleh kosong.")
        if subkategori_choices and not form.get("subkategori", "").strip():
            errors.append("Subkategori tidak boleh kosong.")

        gender_val = form.get("gender", "").strip()
        if gender_val not in gender_options:
            errors.append("Gender tidak valid untuk kompetisi dan jenjang ini.")

        for key, dtype in extra_fields.items():
            value = form.get(key)
            if isinstance(dtype, dict):
                continue

            dtype_lower = dtype.lower()
            if dtype_lower in ("number", "integer"):
                if not value or not value.strip():
                    errors.append(f"Field '{key}' tidak boleh kosong.")
                else:
                    try:
                        if float(value) == 0:
                            errors.append(f"Field '{key}' tidak boleh 0.")
                    except ValueError:
                        errors.append(f"Field '{key}' harus berupa angka yang valid.")
            elif dtype_lower == "string":
                if not value or not value.strip():
                    errors.append(f"Field '{key}' tidak boleh kosong.")
            elif dtype_lower == "date":
                if not value or not value.strip():
                    errors.append(f"Field '{key}' tidak boleh kosong.")
                else:
                    try:
                        datetime.strptime(value, "%Y-%m-%d")
                    except ValueError:
                        errors.append(f"Field '{key}' harus berupa tanggal yang valid (YYYY-MM-DD).")

        if errors:
            for error in errors:
                flash(error, "error")
            file_map = {f.file_type: f for f in member.files}
            return render_template(
                "registration/edit_member.html",
                inputs=all_inputs,
                input_naming=input_naming,
                sub=subkategori_choices,
                member_data=form_data,
                file_map=file_map,
                file_fields=file_fields,
                member=member,
                cloud_name=current_app.config["CLOUDINARY_CLOUD_NAME"],
                upload_preset=current_app.config["CLOUDINARY_UPLOAD_PRESET"]
            )

        try:
            # --- Update member ---
            member.name = form.get("name", "").strip()
            member.email = form.get("email", "").strip()
            member.phone = form.get("phone", "").strip()
            member.grade = form.get("grade", "").strip()
            member.nisn = form.get("nisn", "").strip()

            birth_str = form.get("birth", "").strip()
            if birth_str:
                member.birth = datetime.strptime(birth_str, "%Y-%m-%d").date()

            gender_map = {"Laki-laki": "M", "Perempuan": "F"}
            member.gender = gender_map.get(gender_val, gender_val)

            if subkategori_choices:
                member.subkategori = form.get("subkategori", "")

            # Extra fields → member.other_info
            for key, dtype in extra_fields.items():
                if isinstance(dtype, dict) or dtype == "File":
                    continue
                value = form.get(key, "")

                existing_info = next((info for info in member.other_info if info.key.lower() == key.lower()), None)
                if existing_info:
                    existing_info.value = value
                    if existing_info.key != key:
                        existing_info.key = key
                else:
                    member.other_info.append(MemberOtherInfo(key=key, value=value))

            # --- File fields from Cloudinary JSON ---
            for field in file_fields:
                file_info_raw = form.get(field)
                if not file_info_raw:
                    continue

                try:
                    file_info = json.loads(file_info_raw)
                except Exception:
                    file_info = {"secure_url": file_info_raw}

                file_data = upload_member_file(file_info, field, member.name or "member", user.id)

                existing_file = next((m for m in member.files if m.file_type == field), None)
                if existing_file:
                    try:
                        public_id = extract_public_id(existing_file.url)
                        if public_id and existing_file.url != file_data["url"]:
                            destroy(public_id)
                    except Exception as e:
                        print(f"[WARN] Cloudinary cleanup failed: {e}")
                    existing_file.url = file_data["url"]
                    existing_file.nickname = file_data["nickname"]
                else:
                    member.files.append(MemberFile(
                        member_id=member.id,
                        file_type=field,
                        url=file_data["url"],
                        nickname=file_data["nickname"]
                    ))
            db.session.commit()
            flash("Data anggota berhasil diperbarui.", "success")
            return redirect(url_for("registration_bp.dashboard"))

        except Exception as e:
            db.session.rollback()
            flash(f"Terjadi kesalahan: {str(e)}", "error")

        file_map = {f.file_type: f for f in member.files}
        return render_template(
            "registration/edit_member.html",
            inputs=all_inputs,
            input_naming=input_naming,
            sub=subkategori_choices,
            member_data=form_data,
            file_map=file_map,
            file_fields=file_fields,
            member=member,
            cloud_name=current_app.config["CLOUDINARY_CLOUD_NAME"],
            upload_preset=current_app.config["CLOUDINARY_UPLOAD_PRESET"]
        )

    # --- GET ---
    member_data = {
        "name": member.name or "",
        "email": member.email or "",
        "phone": member.phone or "",
        "birth": member.birth.strftime("%Y-%m-%d") if member.birth else "",
        "gender": member.gender,
        "grade": member.grade or "",
        "nisn": member.nisn or "",
    }

    for entry in member.other_info:
        member_data[entry.key] = str(entry.value)

    for key in all_inputs:
        if key not in member_data and key.lower() in [k.lower() for k in member_data.keys()]:
            for existing_key in list(member_data.keys()):
                if existing_key.lower() == key.lower():
                    member_data[key] = member_data[existing_key]

    for key in all_inputs:
        if key not in member_data:
            member_data[key] = ""

    gender_map = {"M": "Laki-laki", "F": "Perempuan"}
    if member.gender in gender_map:
        member_data["gender"] = gender_map[member.gender]

    file_map = {f.file_type: f for f in member.files}
    return render_template(
        "registration/edit_member.html",
        inputs=all_inputs,
        input_naming=input_naming,
        sub=subkategori_choices,
        member_data=member_data,
        file_map=file_map,
        file_fields=file_fields,
        member=member,
        cloud_name=current_app.config["CLOUDINARY_CLOUD_NAME"],
        upload_preset=current_app.config["CLOUDINARY_UPLOAD_PRESET"]
    )

@registration_bp.route("/delete_member/<int:member_id>", methods=["POST"])
@regis_login_required
def delete_member(member_id):
    user_id = session['regis_user']['id']
    user = User.query.get_or_404(user_id)
    regis = user.regis_info
    
    # Check if registration exists and is in PENDING status
    if not regis or regis.status != RegisStatus.PENDING:
        flash("Pendaftaran tidak dapat diubah.", "error")
        return redirect(url_for("registration_bp.dashboard"))
    
    # Get the member to delete
    member = Member.query.filter_by(id=member_id, user_id=user.id).first_or_404()
    
    try:
        # Delete the member (cascade will handle related files and other_info)
        db.session.delete(member)
        db.session.commit()
        flash("Anggota tim berhasil dihapus.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Terjadi kesalahan: {str(e)}", "error")
    
    return redirect(url_for("registration_bp.dashboard"))

@registration_bp.route('/login', methods=['GET', 'POST'])
@regis_login_required
def login():
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data
        password = form.password.data

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            session["regis_user"] = {
                "id": user.id,
                "user_id": user.user_id,
                "email": user.email,
                "role": "user"
            }
            return redirect(url_for('registration_bp.dashboard'))
        else:
            return render_template("registration/login.html", form=form, error="Invalid email or password")

    return render_template("registration/login.html", form=form)

@registration_bp.route('/logout')
def logout():
    session.pop("regis_user", None)
    flash("You have been logged out.", "success")
    return redirect(url_for('registration_bp.login'))

@registration_bp.route('/add_info', methods=['POST'])
@regis_login_required
def add_info():
    user_id = session['regis_user']['id']
    user = User.query.get_or_404(user_id)
    regis_info = user.regis_info

    if regis_info.status != RegisStatus.PENDING:
        return "Registrasi sudah dikirim, tidak bisa diubah.", 403

    comp_id = regis_info.competition_id
    jenjang = regis_info.jenjang.upper()

    try:
        team_inputs = competitions[comp_id][jenjang]["extra"]["tim"]
    except KeyError:
        return "Invalid competition or jenjang metadata", 500

    form = request.form.to_dict()

    # Handle checkboxes
    for input_name, spec in team_inputs.items():
        if isinstance(spec, dict) and "multiple" in spec:
            selected = request.form.getlist(f"{input_name}[]")
            form[input_name] = "," + ",".join(selected) + "," if selected else ""

    allowed_keys = set(team_inputs.keys())
    form = {k: v for k, v in form.items() if k in allowed_keys}

    # ✅ Update if exists, insert if not
    existing_info = {info.key: info for info in user.other_info}
    for key, value in form.items():
        if key in existing_info:
            existing_info[key].value = value
        else:
            db.session.add(OtherInfo(user_id=user.id, key=key, value=value))

    db.session.commit()
    return redirect(url_for("registration_bp.dashboard") + "#other_info")

@registration_bp.route("/update-rekening", methods=["POST"])
@regis_login_required
def update_rekening():
    # Get rekening and bank from form
    rekening = request.form.get("rekening", "").strip()
    bank = request.form.get("bank", "").strip() or ""  # default to empty string

    if not rekening:
        flash("Nomor rekening tidak boleh kosong.", "error")
        return redirect(url_for("registration_bp.dashboard"))

    # Get the logged-in user from session
    user_id = session.get("regis_user", {}).get("id")
    if not user_id:
        flash("Sesi pengguna tidak valid. Silakan login kembali.", "error")
        return redirect(url_for("registration_bp.login"))

    # Fetch RegistrationInfo for this user
    regis_info = RegistrationInfo.query.filter_by(user_id=user_id).first()
    if not regis_info:
        flash("Data pendaftaran tidak ditemukan.", "error")
        return redirect(url_for("registration_bp.dashboard"))

    # Update rekening and bank
    regis_info.rekening = rekening
    regis_info.bank = bank
    db.session.commit()

    flash("Nomor rekening berhasil diperbarui.", "success")
    return redirect(url_for("registration_bp.dashboard"))


@registration_bp.route('/unsubmit', methods=["POST"])
@regis_login_required
def unsubmit():
    user = User.query.get_or_404(session['regis_user']['id'])
    regis_info = user.regis_info

    if regis_info.status != RegisStatus.SUBMITTED and regis_info.status != RegisStatus.REVIEWED:
        return "Only submitted or reviewed registrations can be reverted.", 403

    regis_info.status = RegisStatus.PENDING
    regis_info.time_submitted = None
    db.session.commit()

    return redirect(url_for('registration_bp.dashboard'))

@registration_bp.route('/submit', methods=["POST"])
@regis_login_required
def submit():
    user = User.query.get_or_404(session['regis_user']['id'])
    regis_info = user.regis_info

    if regis_info.status != RegisStatus.PENDING:
        return redirect(url_for('registration_bp.dashboard'))

    # -- Validate required registration files --
    uploaded_files = {f.file_type: f for f in user.regis_files}

    # Normal required files (exclude bukti_pembayaran, kartu_pelajar, surat_keterangan)
    required_files = [
        k for k in get_required_regis_files().keys()
        if k not in ["bukti_pembayaran", "kartu_pelajar", "surat_keterangan"]
    ]

    for ftype in required_files:
        if ftype not in uploaded_files or not uploaded_files[ftype].url:
            flash(f"Berkas Pendaftaran: {ftype} belum diunggah.", "error")
            return redirect(url_for("registration_bp.dashboard"))

    # Special validation: kartu_pelajar vs surat_keterangan
    has_kartu = "kartu_pelajar" in uploaded_files and uploaded_files["kartu_pelajar"].url
    has_surat = "surat_keterangan" in uploaded_files and uploaded_files["surat_keterangan"].url

    if not (has_kartu or has_surat):
        flash("Harus mengunggah Kartu Pelajar atau Surat Keterangan Siswa.", "error")
        return redirect(url_for("registration_bp.dashboard"))

    # -- Validate team info (other_info) --
    for info in user.other_info:
        if not info.value or not info.value.strip():
            flash("Informasi tim belum lengkap.", "error")
            return redirect(url_for("registration_bp.dashboard"))

    # -- Validate member count --
    try:
        min_players = competitions[regis_info.competition_id][regis_info.jenjang.upper()]["players"][0]
    except KeyError:
        min_players = 1

    if len(user.members) < min_players:
        flash(f"Anggota kelompok belum memenuhi jumlah minimal ({min_players} anggota).", "error")
        return redirect(url_for("registration_bp.dashboard"))

    # -- Passed all checks: submit registration --
    regis_info.status = RegisStatus.SUBMITTED
    regis_info.time_submitted = datetime.now(timezone.utc)
    db.session.commit()

    return redirect(url_for('registration_bp.dashboard'))

