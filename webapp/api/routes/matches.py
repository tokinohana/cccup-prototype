from flask import request, jsonify
from webapp.db import db
from webapp.matches.models import Match
from webapp.api import api_bp

def serialize_match(match):
    return {
        "id": match.id,
        "competition": match.competition,
        "team1": match.team1,
        "team2": match.team2,
        "team1_score": match.team1_score,
        "team2_score": match.team2_score,
        "status": match.status,
        "venue": match.venue,
        "stage": match.stage,
        "level": match.level,
        "streaming_link": match.streaming_link,
        "time": match.time.strftime("%d %b %Y %H:%M") if match.time else "",
        "last_updated": match.last_updated.strftime("%Y-%m-%d %H:%M:%S") if match.last_updated else "",
        "team1_set": match.team1_set,
        "team2_set": match.team2_set,
    }


@api_bp.route("/matches", methods=["GET"])
def get_matches():
    """
    Get all matches
    """
    matches = Match.query.all()
    return jsonify([serialize_match(m) for m in matches])


@api_bp.route("/matches/<int:id>", methods=["GET"])
def get_match(id):
    """
    Get match details by id
    """
    match = Match.query.get_or_404(id)
    return jsonify(serialize_match(match))


@api_bp.route("/matches/", methods=["POST"])
def create_match():
    """
    Create new match
    """
    data = request.get_json()
    try:
        match = Match(**data)
        db.session.add(match)
        db.session.commit()
        return jsonify(serialize_match(match)), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400


@api_bp.route("/matches/<int:id>", methods=["PUT"])
def update_match(id):
    """
    Update match details by id
    """
    match = Match.query.get_or_404(id)
    data = request.get_json()
    for key, value in data.items():
        setattr(match, key, value)
    db.session.commit()
    return jsonify(serialize_match(match))


@api_bp.route("/matches/<int:id>", methods=["DELETE"])
def delete_match(id):
    """
    Delete match by id
    """
    match = Match.query.get_or_404(id)
    db.session.delete(match)
    db.session.commit()
    return jsonify({"message": "Match deleted"})