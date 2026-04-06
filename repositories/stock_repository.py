from models.database import db
from models.entities import Stock
from sqlalchemy import text
from sqlalchemy.orm import joinedload


class StockRepository:
    def get_all(self):
        return Stock.query.options(joinedload(Stock.product)).all()

    def get_by_product_id(self, product_id):
        return Stock.query.filter_by(product_id=product_id).first()

    def create(self, product_id, quantity):
        stock = Stock(product_id=product_id, quantity=quantity, version=0)
        db.session.add(stock)
        db.session.flush()
        return stock

    def update_quantity(self, product_id, quantity):
        stock = Stock.query.filter_by(product_id=product_id).first()
        if not stock:
            return None
        stock.quantity = quantity
        stock.version += 1
        db.session.flush()
        return stock

    def decrement(self, product_id, amount):
        result = db.session.execute(
            text(
                "UPDATE stock SET quantity = quantity - :amount, version = version + 1 "
                "WHERE product_id = :pid AND quantity >= :amount"
            ),
            {"amount": amount, "pid": product_id},
        )
        if result.rowcount == 0:
            return None
        db.session.flush()
        return Stock.query.filter_by(product_id=product_id).first()

    def increment(self, product_id, amount):
        result = db.session.execute(
            text(
                "UPDATE stock SET quantity = quantity + :amount, version = version + 1 "
                "WHERE product_id = :pid"
            ),
            {"amount": amount, "pid": product_id},
        )
        if result.rowcount == 0:
            return None
        db.session.flush()
        return Stock.query.filter_by(product_id=product_id).first()
