from models.database import db
from datetime import datetime, timezone
import uuid as _uuid


def _gen_uuid():
    return str(_uuid.uuid4())


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, nullable=False, default=_gen_uuid)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Numeric(10, 2, asdecimal=False), nullable=False)
    volume_factor = db.Column(db.Float, nullable=False, default=1.0)
    image_url = db.Column(db.String(255), default="")
    active = db.Column(db.Boolean, nullable=False, default=True, server_default="1")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    stock = db.relationship("Stock", backref="product", uselist=False, lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "uuid": self.uuid,
            "name": self.name,
            "price": self.price,
            "volume_factor": self.volume_factor,
            "image_url": self.image_url,
            "active": self.active,
            "stock_quantity": self.stock.quantity if self.stock else 0,
        }


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, nullable=False, default=_gen_uuid)
    freight = db.Column(db.Numeric(10, 2, asdecimal=False), nullable=False, default=0)
    total = db.Column(db.Numeric(10, 2, asdecimal=False), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="conferencia")
    customer_name = db.Column(db.String(100), nullable=False)
    customer_address = db.Column(db.String(255), nullable=False)
    resolucao_motivo = db.Column(db.String(50), nullable=True)
    resolucao_descricao = db.Column(db.String(255), nullable=True)
    resolucao_sugerida = db.Column(db.String(255), nullable=True)
    resolucao_categoria = db.Column(db.String(20), nullable=True)
    pode_reprocessar = db.Column(db.Boolean, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    items = db.relationship("OrderItem", backref="order", lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        d = {
            "id": self.id,
            "uuid": self.uuid,
            "items": [i.to_dict() for i in self.items],
            "freight": self.freight,
            "total": self.total,
            "status": self.status,
            "customer_name": self.customer_name,
            "customer_address": self.customer_address,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if self.resolucao_motivo:
            d["resolucao"] = {
                "motivo": self.resolucao_motivo,
                "descricao": self.resolucao_descricao,
                "sugerida": self.resolucao_sugerida,
                "categoria": self.resolucao_categoria,
                "pode_reprocessar": self.pode_reprocessar,
            }
        return d


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, nullable=False, default=_gen_uuid)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2, asdecimal=False), nullable=False)

    product = db.relationship("Product", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "uuid": self.uuid,
            "product_id": self.product_id,
            "product_name": self.product.name if self.product else None,
            "quantity": self.quantity,
            "unit_price": self.unit_price,
        }


class Stock(db.Model):
    __tablename__ = "stock"

    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, nullable=False, default=_gen_uuid)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, unique=True)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    version = db.Column(db.Integer, nullable=False, default=0)

    def to_dict(self):
        return {
            "id": self.id,
            "uuid": self.uuid,
            "product_id": self.product_id,
            "product_name": self.product.name if self.product else None,
            "quantity": self.quantity,
        }


class FinancialEntry(db.Model):
    __tablename__ = "financial_entries"

    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, nullable=False, default=_gen_uuid)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=True)
    type = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Numeric(10, 2, asdecimal=False), nullable=False)
    description = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    order = db.relationship("Order", backref="financial_entries", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "uuid": self.uuid,
            "order_id": self.order_id,
            "type": self.type,
            "amount": self.amount,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
