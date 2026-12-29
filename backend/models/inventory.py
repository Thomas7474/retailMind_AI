
from . import db


class Inventory(db.Model):
    __tablename__ = "inventory"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    stock_code = db.Column(db.String(20), unique=True, nullable=False)
    current_stock = db.Column(db.Integer, nullable=False, default=0)
    reorder_level = db.Column(db.Integer, nullable=False, default=0)
    supplier_lead_days = db.Column(db.Integer, nullable=False, default=7)
