from webapp.db import db
from sqlalchemy import Enum as PgEnum
import enum

class JenjangStatus(enum.Enum):
    OPEN = "open"
    CLOSE = "close"

class Competition(db.Model):
    __tablename__ = "competitions"

    id = db.Column(db.String, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    sop_filename = db.Column(db.String, nullable=True)

    is_smp = db.Column(db.Boolean, nullable=False)
    is_sma = db.Column(db.Boolean, nullable=False)

    smp_status = db.Column(
        PgEnum(JenjangStatus, name="jenjang_status_enum", native_enum=True, create_type=False), 
        nullable=False,
        default=JenjangStatus.OPEN
    )
    sma_status = db.Column(
        PgEnum(JenjangStatus, name="jenjang_status_enum", native_enum=True, create_type=False), 
        nullable=False,
        default=JenjangStatus.OPEN
    )

    def get_jenjang_list(self):
        jenjang = []
        if self.is_smp:
            jenjang.append("SMP")
        if self.is_sma:
            jenjang.append("SMA")
        return jenjang
