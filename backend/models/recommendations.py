
from . import db


class Recommendation(db.Model):

    __tablename__ = "recommendations"

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    stock_code = db.Column(
        db.String(20),
        nullable=False
    )

    recommended_quantity = db.Column(
        db.Integer,
        nullable=False
    )

    reason = db.Column(db.Text, nullable=True)

    status = db.Column(
    db.Enum("pending", "approved", "rejected", "received"),
    default="pending",
    nullable=False
)

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )
