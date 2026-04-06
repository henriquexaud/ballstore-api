from flask import Blueprint, jsonify
from services.event_tracker import get_timestamps

events_bp = Blueprint("events", __name__, url_prefix="/api/events")


@events_bp.route("/updates", methods=["GET"])
def last_updates():
    return jsonify(get_timestamps())
