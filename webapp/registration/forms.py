from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[
        DataRequired(message="Email tidak boleh kosong."),
        Email(message="Format email tidak valid."),
        Length(max=100)
    ])
    password = PasswordField('Kata Sandi', validators=[
        DataRequired(message="Kata sandi tidak boleh kosong."),
        Length(min=6, message="Kata sandi minimal 6 karakter.")
    ])
    submit = SubmitField('Login')


class DaftarForm(FlaskForm):
    email = StringField('Email', validators=[
        DataRequired(message="Email tidak boleh kosong."),
        Email(message="Format email tidak valid."),
        Length(max=100)
    ])
    password = PasswordField('Kata Sandi', validators=[
        DataRequired(message="Kata sandi tidak boleh kosong."),
        Length(min=6, message="Kata sandi minimal 6 karakter.")
    ])
    tim = StringField('Nama Tim atau PIC', validators=[
        DataRequired(message="Nama Tim atau Penanggung Jawab tidak boleh kosong."),
        Length(max=100)
    ])
    sekolah = StringField('Sekolah', validators=[
        DataRequired(message="Nama sekolah tidak boleh kosong."),
        Length(max=100)
    ])
    phone = StringField('Nomor Telepon', validators=[
        DataRequired(message="Nomor telepon tidak boleh kosong."),
        Length(max=20)
    ])
    submit = SubmitField('Daftar')

class RegistrationForm(FlaskForm):
    rekening = StringField("Nomor Rekening", validators=[
        DataRequired(message="Nomor rekening tidak boleh kosong."),
        Length(max=20)
    ])
    bank = StringField("Nama Bank", validators=[
        DataRequired(message="Nama bank tidak boleh kosong."),
        Length(max=20)
    ])