from datetime import datetime, timezone

from models import gen_uuid
from models.database import db


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, nullable=False, default=gen_uuid)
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
