from flask import Blueprint, jsonify, request
from services.order_service import OrderService
from datetime import datetime, timezone, timedelta

order_bp = Blueprint("orders", __name__, url_prefix="/api/orders")
service = OrderService()

PERIOD_DAYS = {"today": 0, "3d": 3, "week": 7, "month": 30, "year": 365}

def parse_date_from(period):
    if not period or period not in PERIOD_DAYS:
        return None
    now = datetime.now(timezone.utc)
    if period == "today":
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    return now - timedelta(days=PERIOD_DAYS[period])


@order_bp.route("", methods=["GET"])
def list_orders():
    page = request.args.get("page", None, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    search = request.args.get("search", None, type=str)
    status = request.args.get("status", None, type=str)
    period = request.args.get("period", None, type=str)
    date_from = parse_date_from(period)
    if page is not None:
        result = service.list_orders_paginated(page, per_page, search=search, status=status, date_from=date_from)
        return jsonify(result)
    return jsonify(service.list_orders(search=search, status=status, date_from=date_from))


@order_bp.route("/<int:order_id>", methods=["GET"])
def get_order(order_id):
    order = service.get_order(order_id)
    if not order:
        return jsonify({"error": "Pedido não encontrado"}), 404
    return jsonify(order)


@order_bp.route("/uuid/<string:uuid>", methods=["GET"])
def get_order_by_uuid(uuid):
    order = service.order_repo.get_by_uuid(uuid)
    if not order:
        return jsonify({"error": "Pedido não encontrado"}), 404
    return jsonify(order.to_dict())


@order_bp.route("", methods=["POST"])
def create_order():
    data = request.get_json()
    if not data or not data.get("items") or not data.get("customer_name") or not data.get("customer_address"):
        return jsonify({"error": "Campos obrigatórios: items, customer_name, customer_address"}), 400
    for item in data["items"]:
        if not item.get("product_id") or not item.get("quantity") or int(item["quantity"]) <= 0:
            return jsonify({"error": "Cada item precisa de product_id e quantity > 0"}), 400
    items = [{"product_id": int(i["product_id"]), "quantity": int(i["quantity"])} for i in data["items"]]
    order, error = service.create_order(
        items=items,
        customer_name=data["customer_name"],
        customer_address=data["customer_address"],
    )
    if error:
        return jsonify({"error": error}), 400
    return jsonify(order), 201


@order_bp.route("/<int:order_id>/advance", methods=["POST"])
def advance_status(order_id):
    order, error = service.advance_status(order_id)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(order)


@order_bp.route("/<int:order_id>/resolucao", methods=["POST"])
def report_issue(order_id):
    data = request.get_json()
    if not data or not data.get("motivo") or not data.get("descricao") or not data.get("categoria"):
        return jsonify({"error": "Campos obrigatórios: motivo, descricao, categoria"}), 400
    order, error = service.report_issue(
        order_id,
        motivo=data["motivo"],
        descricao=data["descricao"],
        sugerida=data.get("sugerida", ""),
        categoria=data["categoria"],
        pode_reprocessar=data.get("pode_reprocessar", False),
    )
    if error:
        return jsonify({"error": error}), 400
    return jsonify(order)


@order_bp.route("/<int:order_id>/cancel", methods=["POST"])
def cancel_order(order_id):
    order, error = service.cancel_order(order_id)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(order)


@order_bp.route("/<int:order_id>/return", methods=["POST"])
def return_order(order_id):
    order, error = service.return_order(order_id)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(order)
