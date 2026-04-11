from repositories.order_repository import OrderRepository
from repositories.product_repository import ProductRepository
from repositories.stock_repository import StockRepository
from repositories.financial_repository import FinancialRepository
from services.product_service import ProductService
from services.event_tracker import notify
from models.database import db
from sqlalchemy.exc import IntegrityError


VALID_STATUS_TRANSITIONS = {
    "conferencia": "nota_fiscal",
    "nota_fiscal": "etiqueta",
    "etiqueta": "aguardando_resolucao",
    "aguardando_resolucao": "pronto_envio",
    "pronto_envio": "enviado",
    "enviado": "entregue",
}


CANCELLABLE_STATUSES = {"conferencia", "aguardando_resolucao", "nota_fiscal", "etiqueta", "pronto_envio"}


class OrderService:
    def __init__(self):
        self.order_repo = OrderRepository()
        self.product_repo = ProductRepository()
        self.stock_repo = StockRepository()
        self.financial_repo = FinancialRepository()
        self.product_service = ProductService()

    def list_orders(self, search=None, status=None, date_from=None, uuid=None):
        orders = self.order_repo.get_all(search=search, status=status, date_from=date_from, uuid=uuid)
        return [o.to_dict() for o in orders]

    def list_orders_paginated(self, page, per_page, search=None, status=None, date_from=None, uuid=None):
        pagination = self.order_repo.get_all_paginated(page, per_page, search=search, status=status, date_from=date_from, uuid=uuid)
        return {
            "items": [o.to_dict() for o in pagination.items],
            "total": pagination.total,
            "page": pagination.page,
            "per_page": pagination.per_page,
            "pages": pagination.pages,
        }

    def get_order(self, order_id):
        order = self.order_repo.get_by_id(order_id)
        if not order:
            return None
        return order.to_dict()

    def create_order(self, items, customer_name, customer_address, idempotency_key=None):
        if idempotency_key:
            existing = self.order_repo.get_by_idempotency_key(idempotency_key)
            if existing:
                return existing.to_dict(), None

        if not items:
            return None, "Carrinho vazio"

        items_data = []
        for item in items:
            product = self.product_repo.get_by_id(item["product_id"])
            if not product:
                return None, f"Produto {item['product_id']} não encontrado"
            stock = self.stock_repo.get_by_product_id(item["product_id"])
            if not stock or stock.quantity < item["quantity"]:
                return None, f"Estoque insuficiente para {product.name}"
            items_data.append({
                "product_id": product.id,
                "quantity": item["quantity"],
                "unit_price": product.price,
                "name": product.name,
            })

        try:
            for item in items_data:
                result = self.stock_repo.decrement(item["product_id"], item["quantity"])
                if result is None:
                    db.session.rollback()
                    return None, f"Falha ao reservar estoque para {item['name']} (concorrência)"

            freight = self.product_service.calculate_freight_for_cart(items)
            subtotal = sum(i["unit_price"] * i["quantity"] for i in items_data)
            total = round(subtotal + freight, 2)

            order = self.order_repo.create(
                items_data=items_data,
                freight=freight,
                total=total,
                customer_name=customer_name,
                customer_address=customer_address,
                idempotency_key=idempotency_key,
            )

            desc_parts = [f"{i['quantity']}x {i['name']}" for i in items_data]
            self.financial_repo.create(
                order_id=order.id,
                entry_type="entrada",
                amount=total,
                description=f"Pedido {order.uuid[:8]} - {', '.join(desc_parts)}",
            )

            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            if idempotency_key:
                existing = self.order_repo.get_by_idempotency_key(idempotency_key)
                if existing:
                    return existing.to_dict(), None
            return None, "Erro interno ao criar pedido"
        except Exception:
            db.session.rollback()
            return None, "Erro interno ao criar pedido"

        notify("orders")
        notify("stock")
        notify("financial")

        return order.to_dict(), None

    def advance_status(self, order_id, expected_status=None):
        order = self.order_repo.get_by_id(order_id)
        if not order:
            return None, "Pedido não encontrado"

        if expected_status and order.status != expected_status:
            return None, f"Status mudou para '{order.status}'. Recarregue e tente novamente."

        next_status = VALID_STATUS_TRANSITIONS.get(order.status)
        if not next_status:
            return None, f"Pedido já está no status final: {order.status}"

        updated = self.order_repo.claim_status(order_id, [order.status], next_status)
        if not updated:
            db.session.rollback()
            current = self.order_repo.get_by_id(order_id)
            return None, f"Status mudou para '{current.status}'. Recarregue e tente novamente."
        db.session.commit()
        notify("orders")
        return updated.to_dict(), None

    def report_issue(self, order_id, motivo, descricao, sugerida, categoria, pode_reprocessar):
        order = self.order_repo.get_by_id(order_id)
        if not order:
            return None, "Pedido não encontrado"
        if order.status in ("entregue", "cancelado", "devolvido"):
            return None, "Pedido finalizado não pode receber ocorrência"

        order.status = "aguardando_resolucao"
        order.resolucao_motivo = motivo
        order.resolucao_descricao = descricao
        order.resolucao_sugerida = sugerida
        order.resolucao_categoria = categoria
        order.pode_reprocessar = pode_reprocessar
        db.session.commit()
        notify("orders")
        return order.to_dict(), None

    def cancel_order(self, order_id):
        order = self.order_repo.get_by_id(order_id)
        if not order:
            return None, "Pedido não encontrado"

        if order.status == "cancelado":
            return order.to_dict(), None

        if order.status not in CANCELLABLE_STATUSES:
            return None, f"Pedido no status '{order.status}' não pode ser cancelado"

        try:
            updated = self.order_repo.claim_status(order_id, CANCELLABLE_STATUSES, "cancelado")
            if not updated:
                db.session.rollback()
                current = self.order_repo.get_by_id(order_id)
                if current and current.status == "cancelado":
                    return current.to_dict(), None
                return None, f"Pedido no status '{current.status if current else '?'}' não pode ser cancelado"

            for item in order.items:
                self.stock_repo.increment(item.product_id, item.quantity)

            self.financial_repo.create(
                order_id=order.id,
                entry_type="saida",
                amount=order.total,
                description=f"Estorno - Cancelamento pedido {order.uuid[:8]}",
            )

            db.session.commit()
        except Exception:
            db.session.rollback()
            return None, "Erro interno ao cancelar pedido"

        notify("orders")
        notify("stock")
        notify("financial")
        return updated.to_dict(), None

    def return_order(self, order_id):
        order = self.order_repo.get_by_id(order_id)
        if not order:
            return None, "Pedido não encontrado"

        if order.status == "devolvido":
            return order.to_dict(), None

        if order.status != "entregue":
            return None, "Apenas pedidos entregues podem ser devolvidos"

        try:
            updated = self.order_repo.claim_status(order_id, ["entregue"], "devolvido")
            if not updated:
                db.session.rollback()
                current = self.order_repo.get_by_id(order_id)
                if current and current.status == "devolvido":
                    return current.to_dict(), None
                return None, "Apenas pedidos entregues podem ser devolvidos"

            for item in order.items:
                self.stock_repo.increment(item.product_id, item.quantity)

            self.financial_repo.create(
                order_id=order.id,
                entry_type="saida",
                amount=order.total,
                description=f"Estorno - Devolução pedido {order.uuid[:8]}",
            )

            db.session.commit()
        except Exception:
            db.session.rollback()
            return None, "Erro interno ao registrar devolução"

        notify("orders")
        notify("stock")
        notify("financial")
        return updated.to_dict(), None
