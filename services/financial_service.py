from repositories.financial_repository import FinancialRepository
from services.event_tracker import notify
from models.database import db


class FinancialService:
    def __init__(self):
        self.financial_repo = FinancialRepository()

    def list_entries(self, date_from=None):
        entries = self.financial_repo.get_all(date_from=date_from)
        return [e.to_dict() for e in entries]

    def list_entries_paginated(self, page, per_page, date_from=None):
        pagination = self.financial_repo.get_all_paginated(page, per_page, date_from=date_from)
        return {
            "items": [e.to_dict() for e in pagination.items],
            "total": pagination.total,
            "page": pagination.page,
            "per_page": pagination.per_page,
            "pages": pagination.pages,
        }

    def get_balance(self):
        return self.financial_repo.get_balance()

    def get_summary(self):
        return self.financial_repo.get_summary()

    def create_entry(self, order_id, entry_type, amount, description):
        entry = self.financial_repo.create(order_id, entry_type, amount, description)
        db.session.commit()
        notify("financial")
        return entry.to_dict()
