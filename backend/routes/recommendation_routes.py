
from flask import Blueprint, jsonify, request
from math import ceil
from collections import defaultdict

from models import db
from models.inventory import Inventory
from models.product import Product
from models.forecast import Forecast
from models.recommendations import Recommendation


recommendation_bp = Blueprint("recommendations", __name__)


# Get monthly and combined demand for a product
def get_product_forecast_summary(stock_code):

    forecasts = Forecast.query.filter_by(
        stock_code=stock_code
    ).order_by(
        Forecast.forecast_date.asc()
    ).all()

    monthly_totals = defaultdict(float)

    for forecast in forecasts:

        month = forecast.forecast_date.strftime("%Y-%m")

        monthly_totals[month] += float(
            forecast.predicted_demand or 0
        )

    monthly_demand = [
        {
            "month": month,
            "predicted_demand": round(demand, 2)
        }
        for month, demand in sorted(monthly_totals.items())
    ]

    two_month_demand = sum(
        monthly_totals.values()
    )

    return {
        "monthly_demand": monthly_demand,
        "two_month_demand": round(two_month_demand, 2)
    }


# Reusable recommendation generation function
def generate_recommendations_for_inventory():

    inventory_records = db.session.query(
        Inventory, Product
    ).outerjoin(
        Product,
        Inventory.stock_code == Product.stock_code
    ).all()

    generated = 0

    for inventory, product in inventory_records:

        forecast_summary = get_product_forecast_summary(
            inventory.stock_code
        )

        monthly_demand = forecast_summary["monthly_demand"]

        if not monthly_demand:

        # Remove outdated pending recommendations
            existing = Recommendation.query.filter_by(
                stock_code=inventory.stock_code,
                status="pending"
            ).first()

            if existing:
                db.session.delete(existing)

            continue

        two_month_demand = forecast_summary["two_month_demand"]

        # Calculate stock required for the next two months
        required_stock = (
            two_month_demand + inventory.reorder_level
        )

        reorder_quantity = max(
            ceil(required_stock - inventory.current_stock),
            0
        )

        existing = Recommendation.query.filter_by(
            stock_code=inventory.stock_code,
            status="pending"
        ).first()

        # Remove outdated pending recommendations
        # when the current stock is sufficient
        if reorder_quantity <= 0:

            if existing:
                db.session.delete(existing)

            continue

        reason = (
            f"Expected demand for the next two months: "
            f"{two_month_demand:.2f} units. "
            f"Current stock: {inventory.current_stock}. "
            f"Reorder level: {inventory.reorder_level}."
        )

        if existing:

            existing.recommended_quantity = reorder_quantity
            existing.reason = reason

        else:

            recommendation = Recommendation(
                stock_code=inventory.stock_code,
                recommended_quantity=reorder_quantity,
                reason=reason,
                status="pending"
            )

            db.session.add(recommendation)

        generated += 1

    return generated


# Generate reorder recommendations
@recommendation_bp.route(
    "/recommendations/generate",
    methods=["POST"]
)
def generate_recommendations():

    try:

        generated = generate_recommendations_for_inventory()

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Two-month stock recommendations generated successfully",
            "generated_count": generated
        })

    except Exception as error:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# Retrieve a single recommendation
@recommendation_bp.route(
    "/recommendations/<int:recommendation_id>",
    methods=["GET"]
)
def get_recommendation(recommendation_id):

    recommendation = Recommendation.query.get(
        recommendation_id
    )

    if not recommendation:
        return jsonify({
            "status": "error",
            "message": "Recommendation not found"
        }), 404

    inventory = Inventory.query.filter_by(
        stock_code=recommendation.stock_code
    ).first()

    forecast_summary = get_product_forecast_summary(
        recommendation.stock_code
    )

    return jsonify({
        "status": "success",
        "recommendation": {
            "id": recommendation.id,
            "stock_code": recommendation.stock_code,
            "recommended_quantity": recommendation.recommended_quantity,
            "reason": recommendation.reason,
            "status": recommendation.status,
            "current_stock": (
                inventory.current_stock if inventory else 0
            ),
            "two_month_demand": forecast_summary["two_month_demand"],
            "monthly_demand": forecast_summary["monthly_demand"]
        }
    })


# Approve or reject a recommendation
@recommendation_bp.route(
    "/recommendations/<int:recommendation_id>",
    methods=["PUT"]
)
def update_recommendation(recommendation_id):

    data = request.get_json(silent=True) or {}
    new_status = data.get("status")

    if new_status not in ["approved", "rejected"]:
        return jsonify({
            "status": "error",
            "message": "Status must be approved or rejected"
        }), 400

    recommendation = Recommendation.query.get(
        recommendation_id
    )

    if not recommendation:
        return jsonify({
            "status": "error",
            "message": "Recommendation not found"
        }), 404

    if recommendation.status != "pending":
        return jsonify({
            "status": "error",
            "message": "Only pending recommendations can be updated"
        }), 400

    recommendation.status = new_status

    try:

        db.session.commit()

    except Exception:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Could not update recommendation"
        }), 500

    return jsonify({
        "status": "success",
        "message": f"Recommendation {new_status} successfully"
    })


# Retrieve all recommendations
@recommendation_bp.route(
    "/recommendations",
    methods=["GET"]
)
def get_recommendations():

    recommendations = Recommendation.query.order_by(
        Recommendation.created_at.desc()
    ).all()

    results = []

    for item in recommendations:

        inventory = Inventory.query.filter_by(
            stock_code=item.stock_code
        ).first()

        product = Product.query.filter_by(
            stock_code=item.stock_code
        ).first()

        forecast_summary = get_product_forecast_summary(
            item.stock_code
        )

        results.append({
            "id": item.id,
            "stock_code": item.stock_code,
            "description": (
                product.description if product else None
            ),
            "recommended_quantity": item.recommended_quantity,
            "suggested_purchase_quantity": item.recommended_quantity,
            "current_stock": (
                inventory.current_stock if inventory else 0
            ),
            "two_month_demand": forecast_summary["two_month_demand"],
            "monthly_demand": forecast_summary["monthly_demand"],
            "reason": item.reason,
            "status": item.status,
            "created_at": (
                item.created_at.isoformat()
                if item.created_at else None
            )
        })

    return jsonify({
        "status": "success",
        "total": len(results),
        "recommendations": results
    })


# Record received goods and update inventory
@recommendation_bp.route(
    "/recommendations/<int:recommendation_id>/receive",
    methods=["POST"]
)
def receive_recommendation(recommendation_id):

    data = request.get_json(silent=True) or {}
    received_quantity = data.get("received_quantity")

    if (
        isinstance(received_quantity, bool)
        or not isinstance(received_quantity, int)
        or received_quantity <= 0
    ):
        return jsonify({
            "status": "error",
            "message": "Enter a valid received quantity"
        }), 400

    recommendation = Recommendation.query.get(
        recommendation_id
    )

    if not recommendation:
        return jsonify({
            "status": "error",
            "message": "Recommendation not found"
        }), 404

    if recommendation.status != "approved":
        return jsonify({
            "status": "error",
            "message": "Only approved recommendations can be received"
        }), 400

    inventory = Inventory.query.filter_by(
        stock_code=recommendation.stock_code
    ).with_for_update().first()

    if not inventory:
        return jsonify({
            "status": "error",
            "message": "Inventory record not found"
        }), 404

    try:

        inventory.current_stock += received_quantity
        recommendation.status = "received"

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Goods received and inventory updated",
            "stock_code": recommendation.stock_code,
            "received_quantity": received_quantity,
            "updated_stock": inventory.current_stock
        })

    except Exception as error:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500
