from flask import Blueprint, jsonify, request
from services.financial_service import FinancialService
from datetime import datetime, timezone, timedelta

financial_bp = Blueprint("financial", __name__, url_prefix="/api/financial")
service = FinancialService()

PERIOD_DAYS = {"today": 0, "3d": 3, "week": 7, "month": 30, "year": 365}

def parse_date_from(period):
    if not period or period not in PERIOD_DAYS:
        return None
    now = datetime.now(timezone.utc)
    if period == "today":
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    return now - timedelta(days=PERIOD_DAYS[period])


@financial_bp.route("", methods=["GET"])
def list_entries():
    """
    Lista lançamentos financeiros.
    ---
    tags:
      - Financial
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
      - name: period
        in: query
        type: string
        required: false
        enum: [today, 3d, week, month, year]
    responses:
      200:
        description: Lista de lançamentos (ou objeto paginado)
    """
    page = request.args.get("page", None, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    period = request.args.get("period", None, type=str)
    date_from = parse_date_from(period)
    if page is not None:
        result = service.list_entries_paginated(page, per_page, date_from=date_from)
        return jsonify(result)
    return jsonify(service.list_entries(date_from=date_from))


@financial_bp.route("/balance", methods=["GET"])
def get_balance():
    """
    Retorna o saldo consolidado (entradas - saídas).
    ---
    tags:
      - Financial
    responses:
      200:
        description: Saldo atual
        schema:
          type: object
          properties:
            balance: {type: number, format: float, example: 15230.45}
    """
    return jsonify({"balance": service.get_balance()})


@financial_bp.route("/summary", methods=["GET"])
def get_summary():
    """
    Retorna um resumo financeiro agregado.
    ---
    tags:
      - Financial
    responses:
      200:
        description: Resumo financeiro
        schema:
          type: object
          properties:
            total_entradas: {type: number, format: float}
            total_saidas: {type: number, format: float}
            balance: {type: number, format: float}
    """
    return jsonify(service.get_summary())


@financial_bp.route("", methods=["POST"])
def create_entry():
    """
    Cria um lançamento financeiro manual.
    ---
    tags:
      - Financial
    parameters:
      - name: body
        in: body
        required: true
        schema:
          $ref: '#/definitions/FinancialEntryInput'
    responses:
      201:
        description: Lançamento criado
        schema:
          $ref: '#/definitions/FinancialEntry'
      400:
        description: Dados inválidos
        schema:
          $ref: '#/definitions/Error'
    """
    data = request.get_json()
    if not data or not data.get("type") or not data.get("amount"):
        return jsonify({"error": "Campos obrigatórios: type, amount"}), 400
    if data["type"] not in ("entrada", "saida"):
        return jsonify({"error": "type deve ser 'entrada' ou 'saida'"}), 400
    amount = float(data["amount"])
    if amount <= 0:
        return jsonify({"error": "Valor deve ser maior que zero"}), 400
    entry = service.create_entry(
        order_id=data.get("order_id"),
        entry_type=data["type"],
        amount=amount,
        description=data.get("description", ""),
    )
    return jsonify(entry), 201
