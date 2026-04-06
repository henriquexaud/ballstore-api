from repositories.stock_repository import StockRepository
from services.event_tracker import notify
from models.database import db


class StockService:
    def __init__(self):
        self.stock_repo = StockRepository()

    def list_stock(self):
        stocks = self.stock_repo.get_all()
        return [s.to_dict() for s in stocks]

    def update_stock(self, product_id, quantity):
        stock = self.stock_repo.get_by_product_id(product_id)
        if not stock:
            return None
        updated = self.stock_repo.update_quantity(product_id, quantity)
        db.session.commit()
        notify("stock")
        notify("products")
        return updated.to_dict()

    def restock(self, product_id, amount):
        if amount <= 0:
            return None
        result = self.stock_repo.increment(product_id, amount)
        if not result:
            return None
        db.session.commit()
        notify("stock")
        notify("products")
        return result.to_dict()
