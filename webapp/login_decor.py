from functools import wraps
from flask import session, flash, redirect, url_for, request

# --- Admin decorators ---
def admin_required_view(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('admin_user', {}).get('role') not in ['admin', 'super_admin']:
            flash('You do not have permission to access this page.', 'danger')
            return redirect(url_for('admin_bp.login'))
        session.pop('regis_user', None)
        return f(*args, **kwargs)
    return decorated_function

def super_admin_required_view(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('admin_user', {}).get('role') != 'super_admin':
            flash('You do not have permission to access this page.', 'danger')
            return redirect(url_for('admin_bp.login'))
        session.pop('regis_user', None)
        return f(*args, **kwargs)
    return decorated_function

# --- Registrant decorator ---
def regis_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_role = session.get('regis_user', {}).get('role')
        if user_role != 'user':
            if request.endpoint != 'registration_bp.login':  # don't redirect login to login
                flash('Silakan login untuk mengakses halaman ini.', 'danger')
                return redirect(url_for('registration_bp.login', next=request.url))
        session.pop('admin_user', None)
        return f(*args, **kwargs)
    return decorated_function
