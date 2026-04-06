from models.database import db
from models.entities import Product
from sqlalchemy.orm import joinedload


class ProductRepository:
    def get_all(self, active_only=False):
        q = Product.query.options(joinedload(Product.stock))
        if active_only:
            q = q.filter_by(active=True)
        return q.all()

    def get_by_id(self, product_id):
        return Product.query.options(joinedload(Product.stock)).get(product_id)

    def get_by_ids(self, product_ids):
        return Product.query.options(joinedload(Product.stock)).filter(
            Product.id.in_(product_ids)
        ).all()

    def create(self, name, price, volume_factor, image_url=""):
        product = Product(name=name, price=price, volume_factor=volume_factor, image_url=image_url)
        db.session.add(product)
        db.session.flush()
        return product

    def update(self, product_id, **kwargs):
        product = Product.query.get(product_id)
        if not product:
            return None
        for key, value in kwargs.items():
            if hasattr(product, key):
                setattr(product, key, value)
        db.session.flush()
        return product

    def deactivate(self, product_id):
        product = Product.query.get(product_id)
        if not product:
            return False
        product.active = False
        db.session.flush()
        return True
