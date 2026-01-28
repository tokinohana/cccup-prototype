from sqlalchemy import Column, String, Integer, Date, DateTime, Boolean, ForeignKey, Text, Index
from sqlalchemy import Enum as PgEnum
from sqlalchemy.orm import relationship
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from webapp.db import db
from datetime import datetime
import enum
from webapp.registration.utils import generate_custom_id

class RegisStatus(enum.Enum):
    ACCEPTED = "ACCEPTED"
    PENDING = "PENDING"
    PENDINGTF = "WAITING FOR PAYMENT"
    SUBMITTED = "SUBMITTED"
    REVIEWED = "REVIEWED"
    REJECTED = "OUT OF QUOTA"

class User(db.Model, UserMixin):
    __tablename__ = 'users'

    def __repr__(self):
        return f"<User id={self.id} name={self.name} email={self.email}>"

    id = Column(Integer, primary_key=True)
    user_id = Column(String(64), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    phone = Column(String(30))
    password_hash = Column(String(256), nullable=False)
    user_type = Column(String(20), default='Participant')
    time_submitted = Column(DateTime, nullable=True)

    regis_info = relationship("RegistrationInfo", back_populates="user", uselist=False, cascade="all, delete-orphan", passive_deletes=True)
    regis_files = relationship("RegistrationFile", backref="user", cascade="all, delete-orphan", passive_deletes=True)
    other_info = relationship("OtherInfo", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    members = relationship("Member", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)

    def __init__(self, *args, **kwargs):
        competition = kwargs.pop("competition", None)  # fixed naming
        jenjang = kwargs.pop("jenjang", None)
        super().__init__(*args, **kwargs)

        # Auto-generate user_id if not provided
        if not self.user_id and competition and jenjang:
            self.user_id = self._generate_unique_id(competition, jenjang)

    def _generate_unique_id(self, competition, jenjang):
        """Retry until a unique custom_id is generated."""
        from .utils import generate_custom_id  # import here to avoid circular imports
        custom_id = generate_custom_id(competition, jenjang)
        while User.query.filter_by(user_id=custom_id).first():
            custom_id = generate_custom_id(competition, jenjang)
        return custom_id

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class RegistrationFile(db.Model):
    __tablename__ = 'registration_files'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    file_type = Column(String(50), nullable=False)
    url = Column(Text, nullable=False)
    nickname = Column(String(200), nullable=False)

class MemberFile(db.Model):
    __tablename__ = 'member_files'

    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey('members.id'), nullable=False)
    file_type = Column(String(50), nullable=False)
    url = Column(Text, nullable=False)
    nickname = Column(String(200), nullable=False)

    member = relationship("Member", back_populates="files")

class OtherInfo(db.Model):
    __tablename__ = 'other_info'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    key = Column(String(255), nullable=False)
    value = Column(Text, nullable=True)

    user = relationship("User", back_populates="other_info")

    __table_args__ = (
        db.UniqueConstraint('user_id', 'key', name='uq_user_otherinfo_key'),
        Index('ix_user_otherinfo_key_value', 'key', 'value'),
    )

class Member(db.Model):
    __tablename__ = 'members'

    def __repr__(self):
        return f"<User id={self.id} name={self.name} email={self.email}>"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    name = Column(String(100), nullable=False)
    gender = Column(String(10), nullable=False)
    email = Column(String(100), nullable=True)
    phone = Column(String(50), nullable=True)
    birth = Column(Date, nullable=False)
    grade = Column(String(10), nullable=False)
    nisn = Column(String(10), nullable=False)
    subkategori = Column(String(100), nullable=True)

    files = relationship("MemberFile", back_populates="member", cascade="all, delete-orphan")
    user = relationship("User", back_populates="members")
    other_info = relationship("MemberOtherInfo", back_populates="member", cascade="all, delete-orphan")
    

class MemberOtherInfo(db.Model):
    __tablename__ = 'member_other_info'

    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey('members.id'), nullable=False)
    key = Column(String(255), nullable=False)
    value = Column(Text, nullable=True)

    member = relationship("Member", back_populates="other_info")

    __table_args__ = (
        db.UniqueConstraint('member_id', 'key', name='uq_member_otherinfo_key'),
        Index('ix_member_otherinfo_key_value', 'key', 'value'),
    )

class RegistrationInfo(db.Model):
    __tablename__ = 'registration_info'

    def __repr__(self):
        return f"<User id={self.id} name={self.name} email={self.email}>"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete="CASCADE"), nullable=False)
    teamname = Column(String(100), nullable=False)
    school = Column(String(100), nullable=False)
    competition_id = Column(String(50), nullable=False)
    jenjang = Column(String(10), nullable=False)
    rekening = Column(String(20), nullable=True, default="") 
    bank = Column(String(20), nullable=True, default="") 
    time_submitted = Column(DateTime(timezone=True), server_default=db.func.now())
    status = Column(
    PgEnum(RegisStatus, name="regisstatus"),
    nullable=False,
    default=RegisStatus.PENDING
)
    user = relationship("User", back_populates="regis_info")
