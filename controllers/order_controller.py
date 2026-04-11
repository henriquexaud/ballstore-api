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
    """
    Lista pedidos com filtros opcionais.
    ---
    tags:
      - Orders
    parameters:
      - name: page
        in: query
        type: integer
        required: false
        description: Se informado, ativa paginação.
      - name: per_page
        in: query
        type: integer
        required: false
        default: 20
      - name: search
        in: query
        type: string
        required: false
        description: Busca por nome do cliente ou endereço.
      - name: uuid
        in: query
        type: string
        required: false
      - name: status
        in: query
        type: string
        required: false
        enum: [conferencia, nota_fiscal, etiqueta, aguardando_resolucao, pronto_envio, enviado, entregue, cancelado, devolvido]
      - name: period
        in: query
        type: string
        required: false
        enum: [today, 3d, week, month, year]
    responses:
      200:
        description: Lista de pedidos (ou objeto paginado se page for informado)
    """
    page = request.args.get("page", None, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    search = request.args.get("search", None, type=str)
    uuid = request.args.get("uuid", None, type=str)
    status = request.args.get("status", None, type=str)
    period = request.args.get("period", None, type=str)
    date_from = parse_date_from(period)
    if page is not None:
        result = service.list_orders_paginated(page, per_page, search=search, status=status, date_from=date_from, uuid=uuid)
        return jsonify(result)
    return jsonify(service.list_orders(search=search, status=status, date_from=date_from, uuid=uuid))


@order_bp.route("/<int:order_id>", methods=["GET"])
def get_order(order_id):
    """
    Retorna um pedido pelo ID.
    ---
    tags:
      - Orders
    parameters:
      - name: order_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Pedido encontrado
        schema:
          $ref: '#/definitions/Order'
      404:
        description: Pedido não encontrado
        schema:
          $ref: '#/definitions/Error'
    """
    order = service.get_order(order_id)
    if not order:
        return jsonify({"error": "Pedido não encontrado"}), 404
    return jsonify(order)


@order_bp.route("/uuid/<string:uuid>", methods=["GET"])
def get_order_by_uuid(uuid):
    """
    Retorna um pedido pelo UUID público.
    ---
    tags:
      - Orders
    parameters:
      - name: uuid
        in: path
        type: string
        required: true
    responses:
      200:
        description: Pedido encontrado
        schema:
          $ref: '#/definitions/Order'
      404:
        description: Pedido não encontrado
        schema:
          $ref: '#/definitions/Error'
    """
    order = service.order_repo.get_by_uuid(uuid)
    if not order:
        return jsonify({"error": "Pedido não encontrado"}), 404
    return jsonify(order.to_dict())


@order_bp.route("", methods=["POST"])
def create_order():
    """
    Cria um novo pedido.
    ---
    tags:
      - Orders
    parameters:
      - name: Idempotency-Key
        in: header
        type: string
        required: false
        description: Chave de idempotência para evitar duplicação.
      - name: body
        in: body
        required: true
        schema:
          $ref: '#/definitions/OrderInput'
    responses:
      201:
        description: Pedido criado
        schema:
          $ref: '#/definitions/Order'
      400:
        description: Dados inválidos
        schema:
          $ref: '#/definitions/Error'
    """
    data = request.get_json()
    if not data or not data.get("items") or not data.get("customer_name") or not data.get("customer_address"):
        return jsonify({"error": "Campos obrigatórios: items, customer_name, customer_address"}), 400
    for item in data["items"]:
        if not item.get("product_id") or not item.get("quantity") or int(item["quantity"]) <= 0:
            return jsonify({"error": "Cada item precisa de product_id e quantity > 0"}), 400
    items = [{"product_id": int(i["product_id"]), "quantity": int(i["quantity"])} for i in data["items"]]
    idempotency_key = request.headers.get("Idempotency-Key") or (data.get("idempotency_key") if isinstance(data, dict) else None)
    order, error = service.create_order(
        items=items,
        customer_name=data["customer_name"],
        customer_address=data["customer_address"],
        idempotency_key=idempotency_key,
    )
    if error:
        return jsonify({"error": error}), 400
    return jsonify(order), 201


@order_bp.route("/<int:order_id>/advance", methods=["POST"])
def advance_status(order_id):
    """
    Avança o pedido para o próximo status do fluxo.
    ---
    tags:
      - Orders
    parameters:
      - name: order_id
        in: path
        type: integer
        required: true
      - name: body
        in: body
        required: false
        schema:
          type: object
          properties:
            expected_status:
              type: string
              description: Status atual esperado (controle de concorrência otimista).
    responses:
      200:
        description: Pedido com status avançado
        schema:
          $ref: '#/definitions/Order'
      400:
        description: Erro de transição
        schema:
          $ref: '#/definitions/Error'
      409:
        description: Conflito - status já foi alterado
        schema:
          $ref: '#/definitions/Error'
    """
    data = request.get_json(silent=True) or {}
    expected_status = data.get("expected_status")
    order, error = service.advance_status(order_id, expected_status=expected_status)
    if error:
        return jsonify({"error": error}), 409 if "Status mudou" in error else 400
    return jsonify(order)


@order_bp.route("/<int:order_id>/resolucao", methods=["POST"])
def report_issue(order_id):
    """
    Registra uma pendência / issue de resolução no pedido.
    ---
    tags:
      - Orders
    parameters:
      - name: order_id
        in: path
        type: integer
        required: true
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [motivo, descricao, categoria]
          properties:
            motivo: {type: string, example: "FALHA_GERACAO_NFE"}
            descricao: {type: string, example: "Erro na geração da NFe (timeout SEFAZ)"}
            sugerida: {type: string, example: "Reprocessar envio da NFe"}
            categoria:
              type: string
              enum: [FISCAL, TRANSPORTE, ESTOQUE, INTEGRACAO, OPERACIONAL]
            pode_reprocessar: {type: boolean, example: true}
    responses:
      200:
        description: Pedido atualizado com dados de resolução
        schema:
          $ref: '#/definitions/Order'
      400:
        description: Dados inválidos
        schema:
          $ref: '#/definitions/Error'
    """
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
    """
    Cancela um pedido e estorna os valores financeiros.
    ---
    tags:
      - Orders
    parameters:
      - name: order_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Pedido cancelado
        schema:
          $ref: '#/definitions/Order'
      400:
        description: Pedido não pode ser cancelado
        schema:
          $ref: '#/definitions/Error'
    """
    order, error = service.cancel_order(order_id)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(order)


@order_bp.route("/<int:order_id>/return", methods=["POST"])
def return_order(order_id):
    """
    Marca um pedido como devolvido.
    ---
    tags:
      - Orders
    parameters:
      - name: order_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Pedido devolvido
        schema:
          $ref: '#/definitions/Order'
      400:
        description: Pedido não pode ser devolvido
        schema:
          $ref: '#/definitions/Error'
    """
    order, error = service.return_order(order_id)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(order)
