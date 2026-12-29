
from . import db


class Forecast(db.Model):
    __tablename__ = "forecasts"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    stock_code = db.Column(db.String(20), nullable=False)
    forecast_date = db.Column(db.Date, nullable=False)
    predicted_demand = db.Column(db.Numeric(12, 2), nullable=True)
    model_name = db.Column(db.String(100), nullable=True)
    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )
