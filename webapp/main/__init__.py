from flask import Blueprint, render_template, abort, redirect, url_for, flash, request
from jinja2 import TemplateNotFound
from webapp.main.models import Competition

main_bp = Blueprint(
    'main_bp', __name__,
    template_folder='templates',
    static_folder='static',
    static_url_path='/static/main_bp',
)

@main_bp.route('/')
def home():
    try:
        return render_template(f'main/landing.html')
    except TemplateNotFound:
        abort(404)


@main_bp.route('/about')
def about():
    return render_template('main/about.html')

@main_bp.route('/landing')
def redirect_landing():
    return redirect(url_for('main_bp.home'))

@main_bp.route('/merchandise')
def merchandise():
    return render_template('main/merch.html')

@main_bp.route('/test')
def boilerplate():
    return render_template('main/tests.html')

@main_bp.route('/competition')
def competition():
    return render_template('main/competition.html')

@main_bp.route('/perlombaan')
def perlombaan():
    competitions = Competition.query.all()
    comps_list = []
    date_mapping = {
        "mini-soccer": {
            "SMP": {"M": {"full": "20-26 September 2024", "short": "20-25 Sep"}},
            "SMA": {"M": {"full": "20-26 September 2024", "short": "20-25 Sep"}}
        },
        "basket-putra": {
            "SMP": {"M": {"full": "20-26 September 2024", "short": "20-26 Sep"}},
            "SMA": {"M": {"full": "20-26 September 2024", "short": "20-26 Sep"}}
        },
        "basket-putri": {
            "SMP": {"F": {"full": "20-26 September 2024", "short": "20-26 Sep"}},
            "SMA": {"F": {"full": "20-26 September 2024", "short": "20-26 Sep"}}
        },
        "voli-putra": {
            "SMP": {"M": {"full": "20-26 September 2024", "short": "20-26 Sep"}},
            "SMA": {"M": {"full": "20-26 September 2024", "short": "20-26 Sep"}}
        },
        "voli-putri": {
            "SMP": {"F": {"full": "20-26 September 2024", "short": "20-26 Sep"}},
            "SMA": {"F": {"full": "20-26 September 2024", "short": "20-26 Sep"}}
        },
        "bulu-tangkis": {
            "SMP": {"M": {"full": "21-24 September 2024", "short": "21-24 Sep"}},
            "SMA": {"M": {"full": "21-24 September 2024", "short": "21-24 Sep"}}
        },
        "tenis-meja": {
            "SMP": {"M": {"full": "22-25 September 2024", "short": "20-23 Sep"}},
            "SMA": {"M": {"full": "22-25 September 2024", "short": "20-23 Sep"}}
        },
        "taekwondo": {
            "SMA": {
                "M": {"full": "20 September 2024", "short": "20 Sep"}
            }
        },
        "karate-kyokushin": {
            "SMA": {
                "M": {"full": "23-24 September 2024", "short": "23-24 Sep"},
                "F": {"full": "23-24 September 2024", "short": "23-24 Sep"}
            }
        },
        "pencak-silat": {
            "SMP": {"M": {"full": "20-21 September 2024", "short": "20-21 Sep"}},
            "SMA": {"M": {"full": "20-21 September 2024", "short": "20-21 Sep"}}
        },
        "wall-climbing": {
            "SMA": {
                "M": {"full": "21-23, 25 September 2024", "short": "21-23,25 Sep"},
                "F": {"full": "21-23, 25 September 2024", "short": "21-23,25 Sep"}
            }
        },
        "catur": {
            "SMP": {"U": {"full": "20-24 September 2024", "short": "20-24 Sep"}},
            "SMA": {"U": {"full": "20-24 September 2024", "short": "20-24 Sep"}}
        },
        "modern-dance": {
            "SMP": {"U": {"full": "25-26 September 2024", "short": "25-26 Sep"}},
            "SMA": {"U": {"full": "25-26 September 2024", "short": "25-26 Sep"}}
        },
        "band": {
            "SMP": {"U": {"full": "20-21 September 2024", "short": "20-21 Sep"}},
            "SMA": {"U": {"full": "20-21 September 2024", "short": "20-21 Sep"}}
        },
        "fotografi": {
            "SMP": {"U": {"full": "20-25 September 2024", "short": "20-25 Sep"}},
            "SMA": {"U": {"full": "20-25 September 2024", "short": "20-25 Sep"}}
        },
        "english-debate": {
            "SMP": {"U": {"full": "22-26 September 2024", "short": "22-26 Sep"}},
            "SMA": {"U": {"full": "22-26 September 2024", "short": "22-26 Sep"}}
        },
        "debat": {
            "SMP": {"U": {"full": "23-25 September 2024", "short": "23-25 Sep"}},
            "SMA": {"U": {"full": "23-25 September 2024", "short": "23-25 Sep"}}
        },
        "short-movie": {
            "SMA": {"U": {"full": "22-24 September 2024", "short": "22-24 Sep"}}
        },
        "cubing": {
            "SMP": {"U": {"full": "20-21 September 2024", "short": "20-21 Sep"}},
            "SMA": {"U": {"full": "20-21 September 2024", "short": "20-21 Sep"}}
        },
        "paduan-suara": {
            "SMP": {"U": {"full": "22 September 2024", "short": "22 Sep"}}
        },
        "digital-painting": {
            "SMP": {"U": {"full": "21-22 September 2024", "short": "21-22 Sep"}}
        },
        "cerdas-cermat": {
            "SMP": {"U": {"full": "22-25 September 2024", "short": "22-25 Sep"}}
        }
    }

    
    for comp in competitions:
        # Get the competition data using the ID as the key
        comp_dates = date_mapping.get(comp.id, {})
        
        comp_info = {
            'id': comp.id,
            'name': comp.name,
            'icon': url_for('main_bp.static', filename=f"icons/comp_thumbnail/{comp.id}.webp"),
            'info_url': url_for('main_bp.tentang_lomba', comp_id=comp.id),
            'jenjang': comp.get_jenjang_list(),
            'dates': comp_dates  # Use the structured dates dictionary
        }
        comps_list.append(comp_info)
    
    return render_template('main/perlombaan.html', comps_list=comps_list)

@main_bp.route('/tentang-lomba/<comp_id>')
def tentang_lomba(comp_id):
    comp_obj = Competition.query.get_or_404(comp_id)

    comp = {
        'name': comp_obj.name,
        'icon': url_for('main_bp.static', filename=f"icons/comp_icon/{comp_id}.webp"),
        'sop': url_for('main_bp.static', filename=f"sop/{comp_obj.sop_filename}"),
        'jenjang': comp_obj.get_jenjang_list()
    }

    if comp_obj.is_smp:
        comp['SMP'] = {
            'status': comp_obj.smp_status
        }
        comp['regis_url_smp'] = url_for('registration_bp.daftar', competition=comp_id, jenjang='smp')

    if comp_obj.is_sma:
        comp['SMA'] = {
            'status': comp_obj.sma_status
        }
        comp['regis_url_sma'] = url_for('registration_bp.daftar', competition=comp_id, jenjang='sma')

    return render_template("main/info_lomba.html", comp=comp, comp_id=comp_id)

@main_bp.route('/panduan')
def panduan():
    return render_template('main/SOP.html')

@main_bp.route('/peraturan')
def peraturan():
    return render_template('main/peraturan.html')