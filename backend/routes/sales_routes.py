
from flask import Blueprint, jsonify, request
from models import db
from models.sales import DailySale
from models.product import Product

sales_bp = Blueprint("sales", __name__)


# GET sales records
@sales_bp.route("/sales", methods=["GET"])
def get_sales():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 50, type=int)
    stock_code = request.args.get("stock_code", "").strip()

    page = max(page, 1)
    per_page = min(max(per_page, 1), 100)

    query = db.session.query(DailySale, Product).outerjoin(
        Product, DailySale.stock_code == Product.stock_code
    )

    if stock_code:
        query = query.filter(DailySale.stock_code == stock_code)

    total = query.count()

    results = query.order_by(
        DailySale.sale_date.desc()
    ).offset(
        (page - 1) * per_page
    ).limit(per_page).all()

    sales = []

    for sale, product in results:
        sales.append({
            "stock_code": sale.stock_code,
            "description": product.description if product else None,
            "sale_date": sale.sale_date.isoformat(),
            "units_sold": sale.units_sold,
            "revenue": float(sale.revenue) if sale.revenue is not None else None,
            "average_price": float(sale.average_price) if sale.average_price is not None else None
        })

    return jsonify({
        "status": "success",
        "total_sales": total,
        "page": page,
        "per_page": per_page,
        "sales": sales
    })



# GET sales summary
@sales_bp.route("/sales/summary", methods=["GET"])
def sales_summary():
    # Overall sales statistics
    result = db.session.query(
        db.func.count(DailySale.id),
        db.func.sum(DailySale.units_sold),
        db.func.sum(DailySale.revenue)
    ).first()

    # Daily sales aggregation for dashboard charts
    daily_results = db.session.query(
        DailySale.sale_date,
        db.func.sum(DailySale.units_sold).label("total_units"),
        db.func.sum(DailySale.revenue).label("total_revenue")
    ).group_by(
        DailySale.sale_date
    ).order_by(
        DailySale.sale_date.asc()
    ).all()

    daily_sales = []

    for row in daily_results:
        daily_sales.append({
            "sale_date": row.sale_date.isoformat(),
            "total_units": int(row.total_units or 0),
            "total_revenue": float(row.total_revenue or 0)
        })

    return jsonify({
        "status": "success",
        "total_records": result[0] or 0,
        "total_units_sold": int(result[1] or 0),
        "total_revenue": float(result[2] or 0),
        "daily_sales": daily_sales
    })
