from flask import Blueprint, jsonify
from services.event_tracker import get_timestamps

events_bp = Blueprint("events", __name__, url_prefix="/api/events")


@events_bp.route("/updates", methods=["GET"])
def last_updates():
    """
    Retorna os timestamps da última atualização de cada recurso.
    ---
    tags:
      - Events
    responses:
      200:
        description: Timestamps de últimas atualizações por recurso
        schema:
          type: object
          additionalProperties:
            type: string
            format: date-time
    """
    return jsonify(get_timestamps())
