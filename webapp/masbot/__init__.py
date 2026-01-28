from flask import (
    Blueprint, 
)

masbot_bp = Blueprint(
    "masbot_bp", __name__,
    template_folder='templates',
    static_folder='static',
    static_url_path='/static/masbot_bp',
)

from . import views