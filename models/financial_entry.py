from datetime import datetime, timezone

from models import gen_uuid
from models.database import db


class FinancialEntry(db.Model):
    __tablename__ = "financial_entries"

    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, nullable=False, default=gen_uuid)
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
