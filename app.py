from flask import Flask
from flask_cors import CORS
from models.database import db
from models.entities import Product, Stock, Order, OrderItem, FinancialEntry
from controllers.product_controller import product_bp
from controllers.order_controller import order_bp
from controllers.stock_controller import stock_bp
from controllers.financial_controller import financial_bp
from controllers.events_controller import events_bp
import math
import random
from datetime import datetime, timezone, timedelta


def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///ecomlogiserp.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    CORS(app)
    db.init_app(app)

    app.register_blueprint(product_bp)
    app.register_blueprint(order_bp)
    app.register_blueprint(stock_bp)
    app.register_blueprint(financial_bp)
    app.register_blueprint(events_bp)

    with app.app_context():
        db.create_all()
        seed_data()

    return app


def seed_data():
    if Product.query.count() > 0:
        return

    random.seed(42)

    products = [
        Product(name="Bola de Futebol", price=89.90, volume_factor=1.0, image_url="https://img.icons8.com/emoji/96/soccer-ball-emoji.png"),
        Product(name="Bola de Basquete", price=119.90, volume_factor=1.2, image_url="https://img.icons8.com/emoji/96/basketball-emoji.png"),
        Product(name="Bola de Vôlei", price=99.90, volume_factor=0.95, image_url="https://img.icons8.com/emoji/96/volleyball-emoji.png"),
    ]
    db.session.add_all(products)
    db.session.flush()

    for p in products:
        db.session.add(Stock(product_id=p.id, quantity=200))
    db.session.flush()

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

    manual_expenses = [
        {"type": "saida", "amount": 4500.00, "description": "Aluguel do galpão - Março/2026", "days_ago": 35},
        {"type": "saida", "amount": 4500.00, "description": "Aluguel do galpão - Abril/2026", "days_ago": 5},
        {"type": "saida", "amount": 1200.00, "description": "Conta de energia elétrica", "days_ago": 20},
        {"type": "saida", "amount": 850.00, "description": "Internet e telefonia", "days_ago": 18},
        {"type": "saida", "amount": 3200.00, "description": "Fornecedor - Lote bolas de futebol", "days_ago": 40},
        {"type": "saida", "amount": 2800.00, "description": "Fornecedor - Lote bolas de basquete", "days_ago": 38},
        {"type": "saida", "amount": 2600.00, "description": "Fornecedor - Lote bolas de vôlei", "days_ago": 36},
        {"type": "saida", "amount": 450.00, "description": "Material de embalagem", "days_ago": 25},
        {"type": "saida", "amount": 320.00, "description": "Manutenção do sistema", "days_ago": 15},
        {"type": "entrada", "amount": 1500.00, "description": "Venda balcão - lote corporativo", "days_ago": 22},
    ]

    for entry in manual_expenses:
        db.session.add(FinancialEntry(
            type=entry["type"],
            amount=entry["amount"],
            description=entry["description"],
            created_at=now - timedelta(days=entry["days_ago"]),
        ))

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
    app = create_app()
    app.run(debug=True, port=5001)
