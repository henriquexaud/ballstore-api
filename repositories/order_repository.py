from models.database import db
from models.entities import Order, OrderItem
from sqlalchemy.orm import joinedload
from sqlalchemy import or_


class OrderRepository:
    def _apply_filters(self, query, search=None, status=None, date_from=None):
        if search:
            query = query.filter(or_(
                Order.customer_name.ilike(f"%{search}%"),
                Order.uuid.ilike(f"%{search}%")
            ))
        if status:
            query = query.filter(Order.status == status)
        if date_from:
            query = query.filter(Order.created_at >= date_from)
        return query

    def get_all(self, search=None, status=None, date_from=None):
        query = Order.query.options(
            joinedload(Order.items).joinedload(OrderItem.product)
        )
        query = self._apply_filters(query, search, status, date_from)
        return query.order_by(Order.created_at.desc()).all()

    def get_all_paginated(self, page, per_page, search=None, status=None, date_from=None):
        query = Order.query.options(
            joinedload(Order.items).joinedload(OrderItem.product)
        )
        query = self._apply_filters(query, search, status, date_from)
        query = query.order_by(Order.created_at.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        return pagination

    def get_by_id(self, order_id):
        return Order.query.options(
            joinedload(Order.items).joinedload(OrderItem.product)
        ).get(order_id)

    def get_by_uuid(self, uuid):
        return Order.query.options(
            joinedload(Order.items).joinedload(OrderItem.product)
        ).filter(Order.uuid.ilike(f"{uuid}%")).first()

    def create(self, items_data, freight, total, customer_name, customer_address):
        order = Order(
            freight=freight,
            total=total,
            customer_name=customer_name,
            customer_address=customer_address,
        )
        db.session.add(order)
        db.session.flush()
        for item in items_data:
            order_item = OrderItem(
                order_id=order.id,
                product_id=item["product_id"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
            )
            db.session.add(order_item)
        db.session.flush()
        return order

    def update_status(self, order_id, status):
        order = Order.query.get(order_id)
        if not order:
            return None
        order.status = status
        db.session.flush()
        return order
