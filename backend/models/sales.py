
from . import db


class DailySale(db.Model):
    __tablename__ = "daily_sales"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    stock_code = db.Column(db.String(20), nullable=False)
    sale_date = db.Column(db.Date, nullable=False)
    units_sold = db.Column(db.Integer, nullable=False)
    revenue = db.Column(db.Numeric(12, 2), nullable=True)
    average_price = db.Column(db.Numeric(12, 2), nullable=True)
