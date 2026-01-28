from flask import request
from webapp.db import db
from webapp.admin.models import AdminLog
from webapp.registration.models import RegistrationFile, MemberOtherInfo, MemberFile, OtherInfo, RegisStatus
from flask_wtf.file import FileField, FileAllowed, FileRequired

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

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, IntegerField, FormField, FieldList
from wtforms.validators import DataRequired, Email, Optional

# ---- Subforms ----

class RegisFilesForm(FlaskForm):
    kartu_pelajar = StringField("Kartu Pelajar", validators=[Optional()])
    izin_sekolah = StringField("Izin Sekolah", validators=[Optional()])
    pernyataan = StringField("Surat Pernyataan", validators=[Optional()])
    bukti_pembayaran = StringField("Bukti Pembayaran", validators=[Optional()])
    selfie = StringField("Selfie", validators=[Optional()])
    surat_keterangan = StringField("Surat Keterangan", validators=[Optional()])

class RegisInfoForm(FlaskForm):
    school = StringField("Asal Sekolah", validators=[DataRequired()])
    rekening = StringField("Rekening", validators=[Optional()])
    bank = StringField("Bank", validators=[Optional()])
    status = SelectField(
        "Status",
        choices=[(status.name, status.value) for status in RegisStatus],  # stores name, shows value
        validators=[DataRequired()]
    )
    teamname = StringField("Nama Tim", validators=[Optional()])

class OtherInfoForm(FlaskForm):
    email_pelatih = StringField("Email Pelatih", validators=[Optional(), Email()])
    nama_pelatih = StringField("Nama Pelatih", validators=[Optional()])
    phone_pelatih = StringField("Nomor Telepon Pelatih", validators=[Optional()])
    cube = StringField("Cube", validators=[Optional()])

class MemberForm(FlaskForm):
    member_name = StringField("Nama", validators=[Optional()])
    email = StringField("Email", validators=[Optional(), Email()])
    phone = StringField("Telepon", validators=[Optional()])
    birth = StringField("Tanggal Lahir", validators=[Optional()])
    grade = IntegerField("Kelas", validators=[Optional()])
    gender = SelectField("Jenis Kelamin", choices=[("Laki-laki", "Laki-laki"), ("Perempuan", "Perempuan")], validators=[Optional()])
    subkategori = StringField("Subkategori", validators=[Optional()])
    berat = IntegerField("Berat", validators=[Optional()])
    tinggi = IntegerField("Tinggi", validators=[Optional()])
    tempat_lahir = StringField("Tempat Lahir", validators=[Optional()])
    nisn = StringField("NISN", validators=[Optional()])
    akte_kelahiran = FileField("Akte Kelahiran", validators=[Optional()])
    atlet = FileField("Pernyataan Bukan Atlet", validators=[Optional()])
    surat = FileField("Surat Pernyataan", validators=[Optional()])
    izin = FileField("Izin Sekolah", validators=[Optional()])
    fotocopy_rapor = FileField("Rapor", validators=[Optional()])
    kartu_pelajar = FileField("Kartu Pelajar", validators=[Optional()])
    pas_foto = FileField("Pas Foto", validators=[Optional()])
    selfie = FileField("Selfie", validators=[Optional()])
    sertifikat_sabuk = FileField("Sertifikat Sabuk", validators=[Optional()])
    role = StringField("Role", validators=[Optional()])

# ---- Main Admin Form ----

class RegisForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    name = StringField("Nama", validators=[DataRequired()])
    phone = StringField("Nomor Telepon", validators=[Optional()])
    password = PasswordField("Password", validators=[Optional()])
    user_id = StringField("User ID", validators=[DataRequired()])
    user_type = StringField("User Type", validators=[Optional()])

    regis_info = FormField(RegisInfoForm)
    regis_files = FormField(RegisFilesForm)
    other_info = FormField(OtherInfoForm)
    members = FieldList(FormField(MemberForm), min_entries=1)
