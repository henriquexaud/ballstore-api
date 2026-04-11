from datetime import datetime, timezone

from models import gen_uuid
from models.database import db


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, nullable=False, default=gen_uuid)
    freight = db.Column(db.Numeric(10, 2, asdecimal=False), nullable=False, default=0)
    total = db.Column(db.Numeric(10, 2, asdecimal=False), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="conferencia")
    customer_name = db.Column(db.String(100), nullable=False)
    customer_address = db.Column(db.String(255), nullable=False)
    idempotency_key = db.Column(db.String(64), unique=True, nullable=True, index=True)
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
