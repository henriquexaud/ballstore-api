import argparse
import os

from flask import Flask
from flask_cors import CORS
from flasgger import Swagger
from models.database import db
from models.product import Product
from models.stock import Stock
from models.order import Order
from models.order_item import OrderItem
from models.financial_entry import FinancialEntry
from controllers.product_controller import product_bp
from controllers.order_controller import order_bp
from controllers.stock_controller import stock_bp
from controllers.financial_controller import financial_bp
from controllers.events_controller import events_bp
import math
import random
from datetime import datetime, timezone, timedelta


def create_app(seed_orders_on_start=False):
    app = Flask(__name__)

    db_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "db")
    os.makedirs(db_dir, exist_ok=True)
    db_path = os.path.join(db_dir, "ecomlogiserp.db")

    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    CORS(app)
    db.init_app(app)

    swagger_template = {
        "swagger": "2.0",
        "info": {
            "title": "Ballstore API",
            "description": "API do ERP/Logística/E-commerce da Ballstore. Gerencia produtos, estoque, pedidos e movimentações financeiras.",
            "version": "1.0.0",
            "contact": {"name": "Ballstore"},
        },
        "basePath": "/",
        "schemes": ["http"],
        "tags": [
            {"name": "Products", "description": "Catálogo de produtos e cálculo de frete"},
            {"name": "Stock", "description": "Gestão de estoque"},
            {"name": "Orders", "description": "Pedidos, fluxo de status e resoluções"},
            {"name": "Financial", "description": "Movimentações financeiras"},
            {"name": "Events", "description": "Eventos de atualização do sistema"},
        ],
        "definitions": {
            "Product": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer", "example": 1},
                    "name": {"type": "string", "example": "Bola de Futebol"},
                    "price": {"type": "number", "format": "float", "example": 89.90},
                    "volume_factor": {"type": "number", "format": "float", "example": 1.0},
                    "image_url": {"type": "string", "example": "https://exemplo.com/bola.png"},
                    "active": {"type": "boolean", "example": True},
                },
            },
            "ProductInput": {
                "type": "object",
                "required": ["name", "price"],
                "properties": {
                    "name": {"type": "string", "example": "Bola de Futebol"},
                    "price": {"type": "number", "format": "float", "example": 89.90},
                    "volume_factor": {"type": "number", "format": "float", "example": 1.0},
                    "image_url": {"type": "string", "example": "https://exemplo.com/bola.png"},
                    "initial_stock": {"type": "integer", "example": 100},
                },
            },
            "Stock": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "integer", "example": 1},
                    "product_name": {"type": "string", "example": "Bola de Futebol"},
                    "quantity": {"type": "integer", "example": 200},
                },
            },
            "OrderItemInput": {
                "type": "object",
                "required": ["product_id", "quantity"],
                "properties": {
                    "product_id": {"type": "integer", "example": 1},
                    "quantity": {"type": "integer", "example": 2},
                },
            },
            "OrderInput": {
                "type": "object",
                "required": ["items", "customer_name", "customer_address"],
                "properties": {
                    "customer_name": {"type": "string", "example": "Carlos Silva"},
                    "customer_address": {"type": "string", "example": "Rua das Flores, 100 - São Paulo"},
                    "items": {"type": "array", "items": {"$ref": "#/definitions/OrderItemInput"}},
                    "idempotency_key": {"type": "string", "example": "abc-123"},
                },
            },
            "Order": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer", "example": 1},
                    "uuid": {"type": "string", "example": "3f2a1b8c-..."},
                    "customer_name": {"type": "string"},
                    "customer_address": {"type": "string"},
                    "freight": {"type": "number", "format": "float"},
                    "total": {"type": "number", "format": "float"},
                    "status": {
                        "type": "string",
                        "enum": ["conferencia", "nota_fiscal", "etiqueta", "aguardando_resolucao", "pronto_envio", "enviado", "entregue", "cancelado", "devolvido"],
                    },
                    "created_at": {"type": "string", "format": "date-time"},
                    "updated_at": {"type": "string", "format": "date-time"},
                    "items": {"type": "array", "items": {"type": "object"}},
                },
            },
            "FinancialEntry": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "order_id": {"type": "integer"},
                    "type": {"type": "string", "enum": ["entrada", "saida"]},
                    "amount": {"type": "number", "format": "float"},
                    "description": {"type": "string"},
                    "created_at": {"type": "string", "format": "date-time"},
                },
            },
            "FinancialEntryInput": {
                "type": "object",
                "required": ["type", "amount"],
                "properties": {
                    "type": {"type": "string", "enum": ["entrada", "saida"], "example": "saida"},
                    "amount": {"type": "number", "format": "float", "example": 150.00},
                    "description": {"type": "string", "example": "Despesa com manutenção"},
                    "order_id": {"type": "integer", "example": 10},
                },
            },
            "Error": {
                "type": "object",
                "properties": {"error": {"type": "string"}},
            },
        },
    }

    swagger_config = {
        "headers": [],
        "specs": [
            {
                "endpoint": "apispec",
                "route": "/apispec.json",
                "rule_filter": lambda rule: True,
                "model_filter": lambda tag: True,
            }
        ],
        "static_url_path": "/flasgger_static",
        "swagger_ui": True,
        "specs_route": "/apidocs/",
    }

    Swagger(app, template=swagger_template, config=swagger_config)

    app.register_blueprint(product_bp)
    app.register_blueprint(order_bp)
    app.register_blueprint(stock_bp)
    app.register_blueprint(financial_bp)
    app.register_blueprint(events_bp)

    with app.app_context():
        db.create_all()
        migrate_schema()
        seed_base_data()
        if seed_orders_on_start:
            seed_orders()

    return app


def migrate_schema():
    cols = {row[1] for row in db.session.execute(db.text("PRAGMA table_info(orders)"))}
    if "idempotency_key" not in cols:
        db.session.execute(db.text("ALTER TABLE orders ADD COLUMN idempotency_key VARCHAR(64)"))
        db.session.execute(db.text("CREATE UNIQUE INDEX IF NOT EXISTS ix_orders_idempotency_key ON orders(idempotency_key)"))
        db.session.commit()


def seed_base_data():
    if Product.query.count() > 0:
        return

    products = [
        Product(name="Bola de Futebol", price=89.90, volume_factor=1.0, image_url="https://img.icons8.com/emoji/96/soccer-ball-emoji.png"),
        Product(name="Bola de Basquete", price=119.90, volume_factor=1.2, image_url="https://img.icons8.com/emoji/96/basketball-emoji.png"),
        Product(name="Bola de Vôlei", price=99.90, volume_factor=0.95, image_url="https://img.icons8.com/emoji/96/volleyball-emoji.png"),
    ]
    db.session.add_all(products)
    db.session.flush()

    for p in products:
        db.session.add(Stock(product_id=p.id, quantity=200))

    db.session.commit()


def seed_orders():
    if Order.query.count() > 0:
        return

    products = Product.query.all()
    if not products:
        return

    random.seed(42)

    first_names = [
        "Carlos", "Ana", "Pedro", "Mariana", "Lucas", "Juliana", "Roberto", "Fernanda",
        "Gabriel", "Beatriz", "Rafael", "Camila", "Thiago", "Larissa", "Bruno", "Isabela",
        "Diego", "Amanda", "Vinícius", "Patrícia", "Gustavo", "Letícia", "Matheus", "Renata",
        "Felipe", "Daniela", "Leonardo", "Tatiana", "André", "Vanessa", "Rodrigo", "Aline",
        "Marcelo", "Carolina", "Eduardo", "Natália", "Henrique", "Priscila", "Fábio", "Mônica",
        "Ricardo", "Simone", "Caio", "Bianca", "Leandro", "Marina", "Alexandre", "Raquel",
        "Tiago", "Elaine",
    ]
    last_names = [
        "Silva", "Oliveira", "Santos", "Souza", "Pereira", "Costa", "Almeida", "Ferreira",
        "Rodrigues", "Martins", "Araújo", "Barbosa", "Ribeiro", "Lima", "Carvalho", "Gomes",
        "Melo", "Nascimento", "Moreira", "Teixeira", "Vieira", "Monteiro", "Cardoso", "Nunes",
        "Correia", "Pinto", "Ramos", "Lopes", "Braga", "Duarte",
    ]
    streets = [
        "Rua das Flores", "Av. Brasil", "Rua Esperança", "Rua do Comércio", "Av. Paulista",
        "Rua XV de Novembro", "Rua das Acácias", "Av. Atlântica", "Rua Amazonas", "Rua Bahia",
        "Av. Beira-Mar", "Rua Santos Dumont", "Rua Tiradentes", "Av. Rio Branco", "Rua Paraná",
        "Rua Minas Gerais", "Av. Getúlio Vargas", "Rua São Paulo", "Rua Goiás", "Av. Independência",
        "Rua Sete de Setembro", "Rua Marechal Deodoro", "Av. JK", "Rua Dom Pedro II",
    ]
    cities = [
        "São Paulo", "Rio de Janeiro", "Belo Horizonte", "Curitiba", "Porto Alegre",
        "Florianópolis", "Salvador", "Recife", "Fortaleza", "Brasília",
        "Goiânia", "Manaus", "Belém", "Campinas", "Vitória",
    ]

    status_distribution = (
        ["conferencia"] * 14 +
        ["nota_fiscal"] * 10 +
        ["etiqueta"] * 8 +
        ["aguardando_resolucao"] * 6 +
        ["pronto_envio"] * 8 +
        ["enviado"] * 18 +
        ["entregue"] * 26 +
        ["cancelado"] * 6 +
        ["devolvido"] * 4
    )
    random.shuffle(status_distribution)

    product_map = {p.id: p for p in products}
    product_ids = list(product_map.keys())
    total_sold = {p.id: 0 for p in products}
    total_cancelled = {p.id: 0 for p in products}
    now = datetime.now(timezone.utc)

    resolucao_cenarios = [
        {"motivo": "FALHA_GERACAO_NFE", "descricao": "Erro na geração da NFe (timeout SEFAZ)", "sugerida": "Reprocessar envio da NFe após validar dados fiscais", "categoria": "FISCAL", "reprocessar": True},
        {"motivo": "REJEICAO_NFE_CFOP", "descricao": "Rejeição da NFe por CFOP inválido", "sugerida": "Corrigir CFOP e reenviar NFe", "categoria": "FISCAL", "reprocessar": False},
        {"motivo": "DIVERGENCIA_DADOS_FISCAIS", "descricao": "Divergência de dados fiscais (CNPJ/IE inválido)", "sugerida": "Validar dados fiscais do cliente e reenviar NFe", "categoria": "FISCAL", "reprocessar": False},
        {"motivo": "FALHA_GERACAO_ETIQUETA", "descricao": "Falha na geração de etiqueta de envio", "sugerida": "Reprocessar geração de etiqueta e validar endereço", "categoria": "TRANSPORTE", "reprocessar": True},
        {"motivo": "ENDERECO_INCOMPLETO", "descricao": "Etiqueta gerada com endereço incompleto", "sugerida": "Solicitar correção do endereço ao cliente", "categoria": "TRANSPORTE", "reprocessar": False},
        {"motivo": "TRANSPORTADORA_INDISPONIVEL", "descricao": "Transportadora indisponível para a região", "sugerida": "Reprocessar cotação ou trocar transportadora", "categoria": "TRANSPORTE", "reprocessar": True},
        {"motivo": "PRODUTO_SEM_ESTOQUE", "descricao": "Produto sem estoque disponível no endereço de picking", "sugerida": "Realizar inventário do SKU e ajustar saldo", "categoria": "ESTOQUE", "reprocessar": False},
        {"motivo": "DIVERGENCIA_ESTOQUE", "descricao": "Divergência de estoque (sistema vs físico)", "sugerida": "Realizar contagem física e ajustar sistema", "categoria": "ESTOQUE", "reprocessar": False},
        {"motivo": "SKU_NAO_ENCONTRADO", "descricao": "SKU não encontrado no endereço de armazenagem", "sugerida": "Verificar endereço correto no WMS e realocar", "categoria": "ESTOQUE", "reprocessar": False},
        {"motivo": "TIMEOUT_API_EXTERNA", "descricao": "Timeout na API externa durante integração", "sugerida": "Reprocessar integração via fila", "categoria": "INTEGRACAO", "reprocessar": True},
        {"motivo": "ERRO_INTEGRACAO_ERP", "descricao": "Erro ao integrar pedido com ERP financeiro", "sugerida": "Verificar logs de integração e reprocessar", "categoria": "INTEGRACAO", "reprocessar": True},
        {"motivo": "DADOS_INCONSISTENTES", "descricao": "Dados inconsistentes entre sistemas (ecommerce vs WMS)", "sugerida": "Reconciliar dados e reprocessar sincronização", "categoria": "INTEGRACAO", "reprocessar": True},
        {"motivo": "PRODUTO_AVARIADO", "descricao": "Produto avariado identificado no picking", "sugerida": "Substituir item ou ajustar pedido", "categoria": "OPERACIONAL", "reprocessar": False},
        {"motivo": "SEPARACAO_INCOMPLETA", "descricao": "Separação incompleta - item faltante na bancada", "sugerida": "Verificar pendência de separação e completar picking", "categoria": "OPERACIONAL", "reprocessar": False},
        {"motivo": "CONFERENCIA_DIVERGENTE", "descricao": "Conferência divergente - quantidade não confere com pedido", "sugerida": "Reconferir pedido e ajustar separação", "categoria": "OPERACIONAL", "reprocessar": False},
        {"motivo": "PEDIDO_DADOS_INCOMPLETOS", "descricao": "Pedido com dados cadastrais incompletos", "sugerida": "Solicitar correção dos dados ao cliente", "categoria": "OPERACIONAL", "reprocessar": False},
        {"motivo": "FRETE_NAO_CALCULADO", "descricao": "Frete não retornado pela API da transportadora", "sugerida": "Reprocessar cotação de frete com fallback", "categoria": "TRANSPORTE", "reprocessar": True},
        {"motivo": "WEBHOOK_FALHA", "descricao": "Falha no webhook de notificação ao marketplace", "sugerida": "Reenviar webhook manualmente ou via fila de retry", "categoria": "INTEGRACAO", "reprocessar": True},
    ]
    resolucao_idx = 0

    for i in range(100):
        status = status_distribution[i]

        first = random.choice(first_names)
        last = random.choice(last_names)
        customer_name = f"{first} {last}"

        street = random.choice(streets)
        number = random.randint(10, 2500)
        city = random.choice(cities)
        customer_address = f"{street}, {number} - {city}"

        num_items = random.choices([1, 2, 3], weights=[50, 35, 15], k=1)[0]
        chosen_pids = random.sample(product_ids, k=min(num_items, len(product_ids)))

        items_data = []
        total_volume = 0
        subtotal = 0
        for pid in chosen_pids:
            p = product_map[pid]
            qty = random.choices([1, 2, 3, 4, 5], weights=[40, 30, 15, 10, 5], k=1)[0]
            items_data.append({"product": p, "qty": qty})
            subtotal += p.price * qty
            total_volume += p.volume_factor * qty
            if status == "cancelado":
                total_cancelled[p.id] += qty
            else:
                total_sold[p.id] += qty

        freight = round(5.0 + (3.0 * math.ceil(total_volume)), 2)
        total = round(subtotal + freight, 2)

        days_ago = random.uniform(0, 45)
        if status == "entregue":
            days_ago = random.uniform(5, 45)
        elif status == "enviado":
            days_ago = random.uniform(2, 15)
        elif status in ("pronto_envio", "etiqueta", "nota_fiscal"):
            days_ago = random.uniform(1, 8)
        elif status == "aguardando_resolucao":
            days_ago = random.uniform(1, 5)
        elif status == "conferencia":
            days_ago = random.uniform(0, 3)
        elif status == "cancelado":
            days_ago = random.uniform(1, 30)
        elif status == "devolvido":
            days_ago = random.uniform(5, 40)

        created_at = now - timedelta(days=days_ago)

        resolucao_kwargs = {}
        if status == "aguardando_resolucao":
            cenario = resolucao_cenarios[resolucao_idx % len(resolucao_cenarios)]
            resolucao_idx += 1
            resolucao_kwargs = {
                "resolucao_motivo": cenario["motivo"],
                "resolucao_descricao": cenario["descricao"],
                "resolucao_sugerida": cenario["sugerida"],
                "resolucao_categoria": cenario["categoria"],
                "pode_reprocessar": cenario["reprocessar"],
            }

        order = Order(
            freight=freight,
            total=total,
            status=status,
            customer_name=customer_name,
            customer_address=customer_address,
            created_at=created_at,
            updated_at=created_at + timedelta(hours=random.uniform(0, 24)),
            **resolucao_kwargs,
        )
        db.session.add(order)
        db.session.flush()

        for it in items_data:
            db.session.add(OrderItem(
                order_id=order.id,
                product_id=it["product"].id,
                quantity=it["qty"],
                unit_price=it["product"].price,
            ))

        if status != "cancelado":
            db.session.add(FinancialEntry(
                order_id=order.id,
                type="entrada",
                amount=total,
                description=f"Pedido {order.uuid[:8]} - {', '.join(str(i['qty'])+'x '+i['product'].name for i in items_data)}",
                created_at=created_at,
            ))
        else:
            db.session.add(FinancialEntry(
                order_id=order.id,
                type="entrada",
                amount=total,
                description=f"Pedido {order.uuid[:8]} - {', '.join(str(i['qty'])+'x '+i['product'].name for i in items_data)}",
                created_at=created_at,
            ))
            db.session.add(FinancialEntry(
                order_id=order.id,
                type="saida",
                amount=total,
                description=f"Estorno pedido {order.uuid[:8]} (cancelado)",
                created_at=created_at + timedelta(hours=random.uniform(1, 12)),
            ))

    for pid, sold in total_sold.items():
        stock = Stock.query.filter_by(product_id=pid).first()
        stock.quantity -= sold

    db.session.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ballstore API")
    parser.add_argument(
        "--seed-orders",
        action="store_true",
        help="Popular o banco com ~100 pedidos de exemplo na inicialização",
    )
    args = parser.parse_args()

    app = create_app(seed_orders_on_start=args.seed_orders)
    app.run(debug=True, port=5001)
