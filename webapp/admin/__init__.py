from jinja2 import TemplateNotFound
import os
from webapp.db import db
from webapp.admin.models import Admin
from webapp.registration.models import User, RegistrationInfo, RegisStatus
from werkzeug.security import generate_password_hash, check_password_hash
from flask import Blueprint, render_template, abort, redirect, url_for, request, session, current_app, flash, jsonify, send_file
from jinja2 import TemplateNotFound
from webapp.admin.forms import RegisForm
from datetime import datetime
from webapp.admin.happy_little_workers import update_or_insert_other_info, update_or_insert_regis_file, update_or_insert_member_other_info, update_or_insert_member_file, integer_validator, parse_file_url, add_file_to_zip, normalize_gender
import pytz
from webapp.login_decor import admin_required_view, super_admin_required_view
from webapp.registration.comp_metadata import competitions
from webapp.registration.utils import base_inputs, extract_public_id, database_naming
from cloudinary.uploader import destroy

from sqlalchemy import func

import zipfile
import io
import requests

import json

JAKARTA_TZ = pytz.timezone('Asia/Jakarta')
ROLE_CHOICES = ["admin", "super_admin"]

COMPETITION_CHOICES = list(competitions.keys())

admin_bp = Blueprint(
    'admin_bp', __name__,
    template_folder='templates',
    static_folder='static',
    static_url_path='/static/admin_bp',
)

# Basic admin login & logout handlers
# @natalius implement Google Login here
@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr)
    if request.method == "POST":
        identifier = request.form.get("username")  # This can be either username or email
        password = request.form.get("password")
        
        # Check if the identifier is an email (contains @)
        if '@' in identifier:
            user = Admin.query.filter_by(email=identifier).first()
        else:
            user = Admin.query.filter_by(username=identifier).first()

        if not user or not check_password_hash(user.password_hash, password):
            flash("Invalid username or password", "error")
            return redirect(url_for('admin_bp.login'))
        
        session["admin_user"] = {"id": user.id, "username": user.username, "email": user.email, "role": user.role}
        
        flash("Login successful", "success")
        
        return redirect(url_for('admin_bp.home'))

    # user = session.get('user', {})
    # if user: return redirect(url_for('admin_bp.home'))
    return render_template("admin/login.html")

@admin_bp.route('/logout')
def logout():
    session.pop('regis_user', None)
    session.pop('admin_user', None)
    session.clear()
    return redirect(url_for('admin_bp.login'))

# Normal Admin Panel Pages
@admin_bp.route('/')
def redirect_home():
    return redirect(url_for('admin_bp.home'))

@admin_bp.route('/panel/')
@admin_required_view
def home():
    user = session.get('admin_user', {})
    username = user.get('username', 'NULL')

    return render_template("admin/dashboard.html", username=username)

@admin_bp.route('/panel/profile')
@admin_required_view
def whoami():
    user = session.get('admin_user', {})
    username = user.get('username', 'NULL')
    role = user.get('role', 'Unknown')
    display_role = "Super Admin" if role == "super_admin" else "Admin"
    return render_template("admin/profile.html", username=username, role=display_role)

@admin_bp.route("/panel/registration/")
@admin_required_view
def regis_panel():
    user = session.get('admin_user', {})
    lomba = request.args.get('lomba')
    jenjang = request.args.get('jenjang')
    status = request.args.get('status')
    sort = request.args.get('sort', 'timestamp')

    # Join User and RegistrationInfo
    query = db.session.query(User).join(RegistrationInfo)

    if lomba:
        query = query.filter(RegistrationInfo.competition_id == lomba)
    if jenjang:
        query = query.filter(func.lower(RegistrationInfo.jenjang) == jenjang.lower())
    if status:
        try:
            status_enum = RegisStatus[status.upper()]
            query = query.filter(RegistrationInfo.status == status_enum)
        except KeyError:
            flash("Invalid status filter", "danger")

    # Sorting
    sort_attr = {
        'timestamp': RegistrationInfo.time_submitted,
        'user_id': User.user_id,
        'name': User.name,
        'status': RegistrationInfo.status
    }.get(sort, RegistrationInfo.time_submitted)

    users = query.order_by(sort_attr).all()

    return render_template(
        "admin/panel_regis.html",
        user=user,
        users=users,
        comp_choices=COMPETITION_CHOICES
    )

@admin_bp.route("/panel/registration/summary")
@admin_required_view
def regis_summary():
    user = session.get('admin_user', {})
    COMPETITION_CHOICES = {k: v.get("name", k) for k, v in competitions.items()}

    # Optional filters
    lomba_filter = request.args.get('lomba')
    jenjang_filter = request.args.get('jenjang')

    # Base query
    query = db.session.query(
        RegistrationInfo.competition_id,
        RegistrationInfo.jenjang,
        RegistrationInfo.status,
        db.func.count(User.id)
    ).join(User).group_by(
        RegistrationInfo.competition_id,
        RegistrationInfo.jenjang,
        RegistrationInfo.status
    )

    if lomba_filter:
        query = query.filter(RegistrationInfo.competition_id == lomba_filter)
    if jenjang_filter:
        query = query.filter(RegistrationInfo.jenjang == jenjang_filter.lower())

    results = query.all()

    # Build nested summary dict: comp_id -> jenjang -> status -> count
    summary = {}
    summary_totals = {}

    for comp_id in competitions.keys():  # pre-populate all competitions
        summary.setdefault(comp_id, {})
        summary_totals.setdefault(comp_id, {})
        for j in competitions[comp_id]["jenjang"]:  # pre-populate all jenjangs
            summary[comp_id].setdefault(j, {})
            summary_totals[comp_id].setdefault(j, 0)
        summary_totals[comp_id]['_comp_total'] = 0

    # Fill in counts from actual results
    for comp_id, jenjang, status, count in results:
        summary[comp_id][jenjang.upper()][status] = count

    # Calculate totals
    for comp_id, jenjangs in summary.items():
        comp_total = 0
        for jenjang, statuses in jenjangs.items():
            jenjang_total = sum(statuses.values()) if statuses else 0
            summary_totals[comp_id][jenjang] = jenjang_total
            comp_total += jenjang_total
        summary_totals[comp_id]['_comp_total'] = comp_total

    return render_template(
        "admin/regis_summary.html",
        user=user,
        summary=summary,
        summary_totals=summary_totals,
        comp_choices=COMPETITION_CHOICES
    )

# --- Register this somewhere in your app startup ---
@admin_bp.app_template_filter('from_json')
def from_json_filter(s):
    try:
        return json.loads(s)
    except Exception:
        return {}

@admin_bp.route("/<lomba>/<jenjang>/<id>", methods=['GET', 'POST'])
@admin_required_view
def admin_panel_regis_details(lomba, jenjang, id):
    user = session.get('admin_user', {})
    regis_user = db.session.query(User).filter_by(user_id=id).first()
    if not regis_user or not regis_user.regis_info:
        flash("User not found")
        return redirect(url_for('admin_bp.regis_panel'))

    regis_info = regis_user.regis_info
    if regis_info.competition_id != lomba or regis_info.jenjang != jenjang:
        flash("User not found for this competition/jenjang")
        return redirect(url_for('admin_bp.regis_panel'))

    folder_zip_url = url_for('admin_bp.download_zip', user_id=id)

    # Gather other info
    other_info_dict = {info.key: info.value for info in regis_user.other_info}
    regis_files_dict = {f.file_type: f.url for f in regis_user.regis_files}

    # Competition metadata
    comp_meta = competitions[regis_info.competition_id][regis_info.jenjang.upper()]
    anggota_fields = comp_meta.get("extra", {}).get("anggota", {})
    show_role_field = (lomba == 'short-movie')

    # Members data with cleaned file URLs
    members_data_clean = []
    for m in regis_user.members:
        member_info = {
            'id': m.id,
            'name': m.name,
            'email': m.email,
            'phone': m.phone,
            'birth': m.birth.strftime('%Y-%m-%d') if m.birth else '',
            'grade': m.grade,
            'nisn': m.nisn,
            'gender': m.gender,
            'subkategori': m.subkategori,
            'other_info': {info.key: info.value for info in m.other_info},
            'files': {}
        }

        for f in m.files:
            # Parse Cloudinary JSON if needed
            if f.url.startswith('{') and f.url.endswith('}'):
                try:
                    data = json.loads(f.url)
                    url = data.get("secure_url", "")
                    nickname = data.get("original_filename", f.file_type)
                except Exception:
                    url = f.url
                    nickname = f.file_type
            else:
                url = f.url
                nickname = f.file_type

            member_info['files'][f.file_type] = {'url': url, 'nickname': nickname}

        members_data_clean.append(member_info)

    # --- Form setup ---
    form = RegisForm(
        email=regis_user.email,
        name=regis_user.name,
        phone=regis_user.phone,
        password="",
        user_id=regis_user.user_id,
        user_type=regis_user.user_type,
    )

    # Fill regis_files
    for file_field in ['izin_sekolah','pernyataan','bukti_pembayaran','surat_keterangan','selfie','kartu_pelajar']:
        if hasattr(form.regis_files.form, file_field):
            form.regis_files.form[file_field].data = regis_files_dict.get(file_field, '')

    # Pad members in the form
    for _ in range(len(members_data_clean) - len(form.members.entries)):
        form.members.append_entry()

    if request.method == 'GET':
        # Set regis_info and other_info fields
        form.regis_info.form.school.data = regis_info.school
        form.regis_info.form.status.data = regis_info.status.name
        form.regis_info.form.teamname.data = regis_info.teamname
        form.regis_info.form.rekening.data = regis_info.rekening or ""
        form.regis_info.form.bank.data = regis_info.bank or ""
        form.other_info.form.email_pelatih.data = other_info_dict.get('coach_email', '')
        form.other_info.form.nama_pelatih.data = other_info_dict.get('coach_name', '')
        form.other_info.form.phone_pelatih.data = other_info_dict.get('coach_phone', '')
        form.other_info.form.cube.data = other_info_dict.get('Cube', '')

        # Populate member fields
        for i, m in enumerate(members_data_clean):
            form.members[i].form.member_name.data = m.get("name", "")
            form.members[i].form.email.data = m.get("email", "")
            form.members[i].form.birth.data = m.get("birth", "")
            form.members[i].form.gender.data = normalize_gender(m.get("gender", ""))
            form.members[i].form.grade.data = m.get("grade", "")
            form.members[i].form.phone.data = m.get("phone", "")
            form.members[i].form.nisn.data = m.get("nisn", "")
            form.members[i].form.subkategori.data = m.get("subkategori", "")
            print(normalize_gender(m.get("gender", "")))

            # Populate extra fields
            for field_name, field_type in anggota_fields.items():
                field_key = field_name.lower()
                if hasattr(form.members[i].form, field_key):
                    form.members[i].form[field_key].data = m['other_info'].get(field_name, '')

            if lomba == "short-movie":
                form.members[i].form.role.data = m['other_info'].get("Role", "")

            # Populate file fields
            for file_type, file_info in m['files'].items():
                if hasattr(form.members[i].form, file_type):
                    form.members[i].form[file_type].data = file_info['url']

    if form.validate_on_submit():
        # Process POST similarly (omitted here for brevity)
        pass

    return render_template(
        "admin/regis_details.html",
        form=form,
        user=user,
        lomba=lomba,
        jenjang=jenjang,
        folder_zip_url=folder_zip_url,
        anggota_fields=anggota_fields,
        user_id=id,
        show_role_field=show_role_field,
        members_data=members_data_clean  # pass cleaned member files for template use
    )

@admin_bp.route('/download_zip/<user_id>')
@admin_required_view
def download_zip(user_id):
    regis_user = User.query.filter_by(user_id=user_id).first()
    if not regis_user:
        flash("User not found")
        return redirect(url_for('admin_bp.regis_panel'))

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        # --- Registration-level files ---
        for f in regis_user.regis_files:
            url, filename = parse_file_url(f, use_label=True)
            if url:
                zip_file.writestr(f"Main/{filename}", requests.get(url).content)

        # --- Member files ---
        for m in regis_user.members:
            member_folder = f"{m.name or 'Unnamed_Member'}/"
            for f in m.files:
                url, filename = parse_file_url(f, use_label=True)
                if url:
                    zip_file.writestr(f"{member_folder}{filename}", requests.get(url).content)

    zip_buffer.seek(0)
    return send_file(
        zip_buffer,
        mimetype='application/zip',
        as_attachment=True,
        download_name=f"{regis_user.name}_registration.zip"
    )

@admin_bp.route('/panel/competition-status', methods=['GET'])
@admin_required_view
def competition_status():
    
    # Retrieve query parameters for filtering
    competition_id = request.args.get('competition_id')
    jenjang = request.args.get('jenjang')

    # Prepare query
    query = {}
    if competition_id:
        query["regis_info.competition_id"] = competition_id
    if jenjang:
        query["regis_info.jenjang"] = jenjang

    # mongo_main = current_app.extensions['mongo_main']
    # collection = mongo_main.db.users

    # Aggregation query to group by competition_id, jenjang, and status, and count the users in each status
    # pipeline = [
    #     {"$match": query},
    #     {
    #         "$group": {
    #             "_id": {
    #                 "competition_id": "$regis_info.competition_id",
    #                 "jenjang": "$regis_info.jenjang",
    #                 "status": "$regis_info.status"
    #             },
    #             "count": {"$sum": 1}
    #         }
    #     },
    #     {
    #         "$sort": {
    #             "_id.competition_id": 1,
    #             "_id.jenjang": 1,
    #             "_id.status": 1
    #         }
    #     }
    # ]

    # Execute the aggregation pipeline
    # results = list(collection.aggregate(pipeline))

    # Prepare the response data
    # response_data = {}
    # Initialize response_data with 0 counts for all statuses for every competition/jenjang pair
    # for competition_key, competition_data in competitions.items():
    #     comp_name = competition_data["name"]
    #     response_data[comp_name] = {}
    #     for jenjang_level in competition_data["jenjang"]:
    #         response_data[comp_name][jenjang_level] = {
    #             "Pending": 0,
    #             "Submitted": 0,
    #             "Confirmed": 0,
    #             "Waitlisted": 0,
    #             "Rejected": 0
    #         }
    # # Populate response_data with actual counts from the database
    # for result in results:
    #     comp_id = result['_id']['competition_id']
    #     jenjang_level = result['_id']['jenjang']
    #     status = result['_id']['status']
    #     count = result['count']

    #     # Find the competition name by competition_id
    #     for competition_key, competition_data in competitions.items():
    #         if competition_key == comp_id:
    #             comp_name = competition_data["name"]
    #             if jenjang_level in response_data[comp_name]:
    #                 response_data[comp_name][jenjang_level][status] = count

    # Render the results in the template
    # return render_template("admin/competition_status.html", data=response_data, competition_id=competition_id, jenjang=jenjang)
    return render_template("admin/competition_status.html")


# Super Admin(👑) Pages
# Define SQLAlchemy Model
@admin_bp.route('/signup', methods=["GET", "POST"])
@super_admin_required_view
def super_signup():
    user = session.get('admin_user', {})
    role = user.get('role')
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        email = request.form.get("email")
        role = request.form.get("role")
        created_at = datetime.now(JAKARTA_TZ)
        
        if not username or not password or not role or not email:
            flash("All fields are required", "error")
            return jsonify({"error": "All fields are required"}), 400
        
        if role not in ROLE_CHOICES:
            flash("Invalid role provided", "error")
            return jsonify({"error": "Invalid role"}), 400
        
        existing_user = Admin.query.filter_by(username=username).first()
        if existing_user:
            flash("Username already exists", "error")
            return jsonify({"error": "Username already exists"}), 400
        
        hashed_password = generate_password_hash(password)
        new_user = Admin(username=username, email=email, password_hash=hashed_password, role=role, created_at=created_at)
        
        db.session.add(new_user)
        db.session.commit()
        flash("User successfully created", "success")
        
    return render_template("admin/signup.html", role=role, choices=ROLE_CHOICES)

@admin_bp.route('/panel/admin/')
@super_admin_required_view
def super_home():
    # user = session.get('user', {})
    # role = user.get('role')
    # if not user or role != 'super_admin': return redirect(url_for('admin_bp.login'))
    
    
    return render_template("admin/super_admin.html")

@admin_bp.route('/panel/admins', methods=["GET"])
@super_admin_required_view
def get_admins():
    # user = session.get('user', {})
    # role = user.get('role')
    # if not user or role != 'super_admin': return redirect(url_for('admin_bp.login'))
    
    
    # admins = list(collection.find())
    # admins = [serialize_document(admin) for admin in admins]
    # return jsonify(admins), 200
    pass
    
@admin_bp.route('/panel/admin/<username>')
@super_admin_required_view
def find_admin(username):
    # user = session.get('user', {})
    # if not user: return redirect(url_for('admin_bp.login'))
    
    # mongo_main = current_app.extensions['mongo_main']
    # collection = mongo_main.db.admin_user
    
    # query = {'username': username}
    # user = serialize_document(collection.find_one(query))
    
    # if user:
    #     return jsonify(user), 200
    # return jsonify({"error": "User not found"}), 404
    pass

@admin_bp.route('/panel/admin/<username>/update', methods=['PUT'])
@super_admin_required_view
def update_admin():
    # user = session.get('user', {})
    # role = user.get('role')
    # if not user: return redirect(url_for('admin_bp.login'))
    pass

@admin_bp.route('/admin/<username>/delete', methods=['POST'])
@super_admin_required_view
def delete_admin(username):
    admin = db.session.query(AdminUser).filter_by(username=username).first()
    if not admin:
        return jsonify({"error": "Admin not found"}), 404

    db.session.delete(admin)
    db.session.commit()

    return jsonify({"deleted_count": 1}), 200


@admin_bp.route('/user/<user_id>/delete', methods=['POST'])
@admin_required_view
def delete_user(user_id):
    user = User.query.filter_by(user_id=user_id).first()

    if not user:
        flash("User not found", "error")
        return redirect(url_for("admin_bp.user_list"))

    # Capture info before deletion
    regis_info_data = None
    if user.regis_info:
        regis_info_data = {
            "id": user.user_id,
            "jenjang": user.regis_info.jenjang,
            "lomba": user.regis_info.competition_id
        }

    try:
        # --- Delete cloudinary files ---
        for rfile in user.regis_files:
            public_id = extract_public_id(rfile.url)
            if public_id:
                destroy(public_id)

        for member in user.members:
            for mfile in member.files:
                public_id = extract_public_id(mfile.url)
                if public_id:
                    destroy(public_id)

        # --- Delete user (cascade will delete related data) ---
        db.session.delete(user)
        db.session.commit()
        flash("User and all related data have been deleted.", "success")

    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting user: {str(e)}", "error")

    # Redirect safely using captured info
    if regis_info_data:
        return redirect(url_for(
            "admin_bp.admin_panel_regis_details",
            id=regis_info_data["id"],
            jenjang=regis_info_data["jenjang"],
            lomba=regis_info_data["lomba"]
        ))
    else:
        return redirect(url_for("admin_bp.user_list"))


@admin_bp.route("/update-status/<user_id>", methods=['GET', 'POST'])
@admin_required_view
def update_status(user_id):
    # Get user and registration info
    user = db.session.query(User).filter_by(user_id=user_id).first()

    if not user or not user.regis_info:
        flash("User not found")
        return redirect(url_for('admin_bp.regis_panel'))

    regis_info = user.regis_info

    # Extract for display
    name = user.name or 'N/A'
    school = regis_info.school or 'N/A'
    competition = regis_info.competition_id or 'N/A'
    jenjang = regis_info.jenjang or 'N/A'
    email = user.email or 'N/A'
    current_status = regis_info.status.value if regis_info.status else 'PENDING'

    # Handle form submission
    if request.method == 'POST':
        print("Session at POST:", session.get("admin_user"))

        new_status_raw = request.form.get('status')  # e.g. "PENDINGTF"
        regis_info.status = new_status_raw  # already matches DB enum
        try:
            new_status = RegisStatus[new_status_raw]
            regis_info.status = new_status
            db.session.commit()
            flash(f"Status for {name} updated to {new_status.value}")
            return redirect(url_for('admin_bp.admin_panel_regis_details', lomba=competition, jenjang=jenjang, id=user_id))
        except KeyError:
            flash("Invalid status selected")

    return render_template('admin/update_status.html',
                            name=name, school=school,
                            competition=competition, jenjang=jenjang,
                            email=email, current_status=current_status,
                            user_id=user_id,
                            RegisStatus=RegisStatus
                            )
