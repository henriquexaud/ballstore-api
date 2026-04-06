from flask import Blueprint, jsonify, request
from services.stock_service import StockService

stock_bp = Blueprint("stock", __name__, url_prefix="/api/stock")
service = StockService()


@stock_bp.route("", methods=["GET"])
def list_stock():
    return jsonify(service.list_stock())


@stock_bp.route("/<int:product_id>", methods=["PUT"])
def update_stock(product_id):
    data = request.get_json()
    if not data or "quantity" not in data:
        return jsonify({"error": "Campo obrigatório: quantity"}), 400
    quantity = int(data["quantity"])
    if quantity < 0:
        return jsonify({"error": "Quantidade n\u00e3o pode ser negativa"}), 400
    stock = service.update_stock(product_id, quantity)
    if not stock:
        return jsonify({"error": "Estoque não encontrado"}), 404
    return jsonify(stock)


@stock_bp.route("/<int:product_id>/restock", methods=["POST"])
def restock(product_id):
    data = request.get_json()
    if not data or "quantity" not in data:
        return jsonify({"error": "Campo obrigatório: quantity"}), 400
    amount = int(data["quantity"])
    if amount <= 0:
        return jsonify({"error": "Quantidade deve ser > 0"}), 400
    stock = service.restock(product_id, amount)
    if not stock:
        return jsonify({"error": "Estoque não encontrado"}), 404
    return jsonify(stock)
