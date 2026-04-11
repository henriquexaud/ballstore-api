from models.database import db
from models.financial_entry import FinancialEntry


class FinancialRepository:
    def get_all(self, date_from=None):
        query = FinancialEntry.query
        if date_from:
            query = query.filter(FinancialEntry.created_at >= date_from)
        return query.order_by(FinancialEntry.created_at.desc()).all()

    def get_all_paginated(self, page, per_page, date_from=None):
        query = FinancialEntry.query
        if date_from:
            query = query.filter(FinancialEntry.created_at >= date_from)
        return query.order_by(
            FinancialEntry.created_at.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)

    def create(self, order_id, entry_type, amount, description):
        entry = FinancialEntry(order_id=order_id, type=entry_type, amount=amount, description=description)
        db.session.add(entry)
        db.session.flush()
        return entry

    def get_balance(self):
        entries = FinancialEntry.query.all()
        balance = 0.0
        for e in entries:
            if e.type == "entrada":
                balance += e.amount
            else:
                balance -= e.amount
        return balance

    def get_summary(self):
        entries = FinancialEntry.query.all()
        receita = 0.0
        despesa = 0.0
        count = len(entries)
        for e in entries:
            if e.type == "entrada":
                receita += e.amount
            else:
                despesa += e.amount
        return {"receita": receita, "despesa": despesa, "saldo": receita - despesa, "lancamentos": count}
