import math
from repositories.product_repository import ProductRepository
from repositories.stock_repository import StockRepository
from services.event_tracker import notify
from models.database import db


FREIGHT_BASE_COST = 5.0
FREIGHT_PER_UNIT_VOLUME = 3.0


class ProductService:
    def __init__(self):
        self.product_repo = ProductRepository()
        self.stock_repo = StockRepository()

    def list_products(self, active_only=False):
        products = self.product_repo.get_all(active_only=active_only)
        return [p.to_dict() for p in products]

    def get_product(self, product_id):
        product = self.product_repo.get_by_id(product_id)
        if not product:
            return None
        return product.to_dict()

    def create_product(self, name, price, volume_factor, image_url="", initial_stock=0):
        product = self.product_repo.create(name, price, volume_factor, image_url)
        self.stock_repo.create(product.id, initial_stock)
        db.session.commit()
        notify("products")
        notify("stock")
        return product.to_dict()

    def update_product(self, product_id, **kwargs):
        product = self.product_repo.update(product_id, **kwargs)
        if not product:
            return None
        db.session.commit()
        notify("products")
        return product.to_dict()

    def delete_product(self, product_id):
        deactivated = self.product_repo.deactivate(product_id)
        if not deactivated:
            return False
        db.session.commit()
        notify("products")
        return True

    def calculate_freight_for_cart(self, items):
        product_ids = [item["product_id"] for item in items]
        products = self.product_repo.get_by_ids(product_ids)
        product_map = {p.id: p for p in products}
        total_volume = 0
        for item in items:
            product = product_map.get(item["product_id"])
            if not product:
                return None
            total_volume += product.volume_factor * item["quantity"]
        freight = FREIGHT_BASE_COST + (FREIGHT_PER_UNIT_VOLUME * math.ceil(total_volume))
        return round(freight, 2)
