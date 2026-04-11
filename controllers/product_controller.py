from flask import Blueprint, jsonify, request
from services.product_service import ProductService

product_bp = Blueprint("products", __name__, url_prefix="/api/products")
service = ProductService()


@product_bp.route("", methods=["GET"])
def list_products():
    """
    Lista todos os produtos.
    ---
    tags:
      - Products
    parameters:
      - name: active_only
        in: query
        type: boolean
        required: false
        default: false
        description: Se true, retorna apenas produtos ativos.
    responses:
      200:
        description: Lista de produtos
        schema:
          type: array
          items:
            $ref: '#/definitions/Product'
    """
    active_only = request.args.get("active_only", "false").lower() == "true"
    return jsonify(service.list_products(active_only=active_only))


@product_bp.route("/<int:product_id>", methods=["GET"])
def get_product(product_id):
    """
    Retorna um produto pelo ID.
    ---
    tags:
      - Products
    parameters:
      - name: product_id
        in: path
        type: integer
        required: true
        description: ID do produto.
    responses:
      200:
        description: Produto encontrado
        schema:
          $ref: '#/definitions/Product'
      404:
        description: Produto não encontrado
        schema:
          $ref: '#/definitions/Error'
    """
    product = service.get_product(product_id)
    if not product:
        return jsonify({"error": "Produto não encontrado"}), 404
    return jsonify(product)


@product_bp.route("", methods=["POST"])
def create_product():
    """
    Cria um novo produto.
    ---
    tags:
      - Products
    parameters:
      - name: body
        in: body
        required: true
        schema:
          $ref: '#/definitions/ProductInput'
    responses:
      201:
        description: Produto criado
        schema:
          $ref: '#/definitions/Product'
      400:
        description: Dados inválidos
        schema:
          $ref: '#/definitions/Error'
    """
    data = request.get_json()
    if not data or not data.get("name") or not data.get("name", "").strip() or not data.get("price"):
        return jsonify({"error": "Campos obrigat\u00f3rios: name, price"}), 400
    price = float(data["price"])
    volume_factor = float(data.get("volume_factor", 1.0))
    initial_stock = int(data.get("initial_stock", 0))
    if price <= 0:
        return jsonify({"error": "Pre\u00e7o deve ser maior que zero"}), 400
    if volume_factor <= 0:
        return jsonify({"error": "Fator de volume deve ser maior que zero"}), 400
    if initial_stock < 0:
        return jsonify({"error": "Estoque inicial n\u00e3o pode ser negativo"}), 400
    product = service.create_product(
        name=data["name"].strip(),
        price=price,
        volume_factor=volume_factor,
        image_url=data.get("image_url", ""),
        initial_stock=initial_stock,
    )
    return jsonify(product), 201


@product_bp.route("/<int:product_id>", methods=["PUT"])
def update_product(product_id):
    """
    Atualiza dados de um produto.
    ---
    tags:
      - Products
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
          properties:
            name: {type: string}
            price: {type: number, format: float}
            volume_factor: {type: number, format: float}
            image_url: {type: string}
    responses:
      200:
        description: Produto atualizado
        schema:
          $ref: '#/definitions/Product'
      400:
        description: Dados inválidos
        schema:
          $ref: '#/definitions/Error'
      404:
        description: Produto não encontrado
        schema:
          $ref: '#/definitions/Error'
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "Dados inválidos"}), 400
    allowed = {}
    for field in ("name", "price", "volume_factor", "image_url"):
        if field in data:
            allowed[field] = data[field]
    if "name" in allowed and not str(allowed["name"]).strip():
        return jsonify({"error": "Nome não pode ser vazio"}), 400
    if "price" in allowed and float(allowed["price"]) <= 0:
        return jsonify({"error": "Preço deve ser maior que zero"}), 400
    if "volume_factor" in allowed and float(allowed["volume_factor"]) <= 0:
        return jsonify({"error": "Fator de volume deve ser maior que zero"}), 400
    if "name" in allowed:
        allowed["name"] = str(allowed["name"]).strip()
    product = service.update_product(product_id, **allowed)
    if not product:
        return jsonify({"error": "Produto não encontrado"}), 404
    return jsonify(product)


@product_bp.route("/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):
    """
    Desativa um produto (soft delete).
    ---
    tags:
      - Products
    parameters:
      - name: product_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Produto desativado
        schema:
          type: object
          properties:
            message: {type: string, example: "Produto desativado"}
      404:
        description: Produto não encontrado
        schema:
          $ref: '#/definitions/Error'
    """
    result = service.delete_product(product_id)
    if not result:
        return jsonify({"error": "Produto não encontrado"}), 404
    return jsonify({"message": "Produto desativado"})


@product_bp.route("/freight", methods=["POST"])
def calculate_freight():
    """
    Calcula o frete para um carrinho de itens.
    ---
    tags:
      - Products
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [items]
          properties:
            items:
              type: array
              items:
                $ref: '#/definitions/OrderItemInput'
    responses:
      200:
        description: Valor do frete
        schema:
          type: object
          properties:
            freight: {type: number, format: float, example: 15.50}
      400:
        description: Dados inválidos
        schema:
          $ref: '#/definitions/Error'
      404:
        description: Produto não encontrado
        schema:
          $ref: '#/definitions/Error'
    """
    data = request.get_json()
    if not data or not data.get("items"):
        return jsonify({"error": "Campo obrigatório: items"}), 400
    items = [{"product_id": int(i["product_id"]), "quantity": int(i["quantity"])} for i in data["items"]]
    freight = service.calculate_freight_for_cart(items)
    if freight is None:
        return jsonify({"error": "Produto não encontrado"}), 404
    return jsonify({"freight": freight})
