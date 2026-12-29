
from flask import Blueprint, jsonify, request
from sqlalchemy import func
from collections import defaultdict

import pandas as pd

from models import db
from models.sales import DailySale
from models.forecast import Forecast
from ml.predict import generate_forecasts


forecast_bp = Blueprint("forecasts", __name__)


# Reusable forecast generation function
def generate_and_save_forecasts(days=7, model_dir=None, sales_df=None):

    if days is not None and (days < 1 or days > 365):
        raise ValueError("Forecast days must be between 1 and 365")

    # Use supplied data or fetch historical sales from MySQL
    if sales_df is None:

        sales = db.session.query(
            DailySale.stock_code,
            DailySale.sale_date,
            func.sum(DailySale.units_sold).label("units_sold")
        ).group_by(
            DailySale.stock_code,
            DailySale.sale_date
        ).all()

        if not sales:
            raise ValueError("No historical sales found")

        sales_df = pd.DataFrame([
            {
                "stock_code": row.stock_code,
                "sale_date": row.sale_date,
                "units_sold": row.units_sold
            }
            for row in sales
        ])

    # Generate predictions using the active or supplied model
    predictions = generate_forecasts(
        sales_df,
        forecast_days=days,
        model_dir=model_dir
    )

    # Remove previous forecasts before saving new ones
    Forecast.query.delete()

    saved_count = 0

    for prediction in predictions:

        forecast = Forecast(
            stock_code=prediction["stock_code"],
            forecast_date=prediction["forecast_date"],
            predicted_demand=prediction["predicted_demand"],
            model_name="Two-Stage XGBoost"
        )

        db.session.add(forecast)
        saved_count += 1

    return saved_count


# Generate forecasts API
@forecast_bp.route("/forecasts/generate", methods=["POST"])
def generate_forecast():

    try:

        days = request.args.get("days", 7, type=int)

        if days < 1 or days > 30:
            return jsonify({
                "status": "error",
                "message": "Forecast days must be between 1 and 30"
            }), 400

        saved_count = generate_and_save_forecasts(days=days)

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Forecasts generated successfully",
            "forecast_days": days,
            "total_forecasts": saved_count
        })

    except Exception as error:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# Retrieve daily forecasts
@forecast_bp.route("/forecasts", methods=["GET"])
def get_forecasts():

    stock_code = request.args.get(
        "stock_code", ""
    ).strip()

    query = Forecast.query

    if stock_code:
        query = query.filter_by(stock_code=stock_code)

    results = query.order_by(
        Forecast.forecast_date.desc()
    ).limit(500).all()

    forecasts = []

    for item in results:

        forecasts.append({
            "stock_code": item.stock_code,
            "forecast_date": item.forecast_date.isoformat(),
            "predicted_demand": float(
                item.predicted_demand or 0
            ),
            "model_name": item.model_name
        })

    return jsonify({
        "status": "success",
        "total": len(forecasts),
        "forecasts": forecasts
    })


# Retrieve monthly demand forecasts
@forecast_bp.route("/forecasts/monthly", methods=["GET"])
def get_monthly_forecasts():

    stock_code = request.args.get(
        "stock_code", ""
    ).strip()

    query = Forecast.query

    if stock_code:
        query = query.filter_by(stock_code=stock_code)

    results = query.order_by(
        Forecast.forecast_date.asc()
    ).all()

    if not results:
        return jsonify({
            "status": "success",
            "total_products": 0,
            "months": [],
            "products": []
        })

    # Group daily forecasts by product and month
    monthly_totals = defaultdict(float)
    all_months = set()

    for item in results:

        month = item.forecast_date.strftime("%Y-%m")

        monthly_totals[
            (item.stock_code, month)
        ] += float(item.predicted_demand or 0)

        all_months.add(month)

    months = sorted(all_months)

    # Prepare product-wise monthly demand
    product_codes = sorted({
        item.stock_code for item in results
    })

    products = []

    for code in product_codes:

        monthly_demand = []

        two_month_total = 0

        for month in months:

            demand = round(
                monthly_totals.get((code, month), 0),
                2
            )

            monthly_demand.append({
                "month": month,
                "predicted_demand": demand
            })

            two_month_total += demand

        products.append({
            "stock_code": code,
            "monthly_demand": monthly_demand,
            "two_month_total": round(two_month_total, 2)
        })

    # Rank products by combined predicted demand
    products.sort(
        key=lambda item: item["two_month_total"],
        reverse=True
    )

    return jsonify({
        "status": "success",
        "total_products": len(products),
        "months": months,
        "products": products
    })
