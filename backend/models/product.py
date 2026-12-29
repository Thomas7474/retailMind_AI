
from . import db


class Product(db.Model):
    __tablename__ = "products"

    stock_code = db.Column(db.String(20), primary_key=True)
    description = db.Column(db.String(255), nullable=True)
