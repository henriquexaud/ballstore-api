from flask import Blueprint, jsonify, request
from services.stock_service import StockService

stock_bp = Blueprint("stock", __name__, url_prefix="/api/stock")
service = StockService()


@stock_bp.route("", methods=["GET"])
def list_stock():
    """
    Lista o estoque de todos os produtos.
    ---
    tags:
      - Stock
    responses:
      200:
        description: Lista de registros de estoque
        schema:
          type: array
          items:
            $ref: '#/definitions/Stock'
    """
    return jsonify(service.list_stock())


@stock_bp.route("/<int:product_id>", methods=["PUT"])
def update_stock(product_id):
    """
    Atualiza a quantidade absoluta em estoque de um produto.
    ---
    tags:
      - Stock
    parameters:
      - name: product_id
        in: path
        type: integer
        required: true
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [quantity]
          properties:
            quantity: {type: integer, example: 150}
    responses:
      200:
        description: Estoque atualizado
        schema:
          $ref: '#/definitions/Stock'
      400:
        description: Dados inválidos
        schema:
          $ref: '#/definitions/Error'
      404:
        description: Estoque não encontrado
        schema:
          $ref: '#/definitions/Error'
    """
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
    """
    Adiciona quantidade ao estoque de um produto (reposição).
    ---
    tags:
      - Stock
    parameters:
      - name: product_id
        in: path
        type: integer
        required: true
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [quantity]
          properties:
            quantity:
              type: integer
              example: 50
              description: Quantidade a adicionar (deve ser > 0).
    responses:
      200:
        description: Estoque reposto
        schema:
          $ref: '#/definitions/Stock'
      400:
        description: Dados inválidos
        schema:
          $ref: '#/definitions/Error'
      404:
        description: Estoque não encontrado
        schema:
          $ref: '#/definitions/Error'
    """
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
