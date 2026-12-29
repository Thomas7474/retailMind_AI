
from flask import Blueprint, jsonify, request

from models import db
from models.inventory import Inventory
from models.product import Product
from models.forecast import Forecast

inventory_bp = Blueprint("inventory", __name__)


# Only include products that have generated forecasts
def get_forecasted_stock_codes():
    return db.session.query(
        Forecast.stock_code
    ).distinct()


# GET: Retrieve inventory for forecasted products
@inventory_bp.route("/inventory", methods=["GET"])
def get_inventory():

    results = db.session.query(
        Inventory, Product
    ).join(
        Product,
        Inventory.stock_code == Product.stock_code
    ).filter(
        Inventory.stock_code.in_(get_forecasted_stock_codes())
    ).order_by(
        Inventory.stock_code.asc()
    ).all()

    inventory_data = []

    for inventory, product in results:
        inventory_data.append({
            "stock_code": inventory.stock_code,
            "description": product.description,
            "current_stock": inventory.current_stock,
            "reorder_level": inventory.reorder_level,
            "supplier_lead_days": inventory.supplier_lead_days
        })

    return jsonify({
        "status": "success",
        "total": len(inventory_data),
        "inventory": inventory_data
    })


# GET: Retrieve low-stock forecasted products
@inventory_bp.route("/inventory/low-stock", methods=["GET"])
def get_low_stock():

    results = db.session.query(
        Inventory, Product
    ).join(
        Product,
        Inventory.stock_code == Product.stock_code
    ).filter(
        Inventory.stock_code.in_(get_forecasted_stock_codes()),
        Inventory.current_stock <= Inventory.reorder_level
    ).order_by(
        Inventory.stock_code.asc()
    ).all()

    low_stock = []

    for inventory, product in results:
        low_stock.append({
            "stock_code": inventory.stock_code,
            "description": product.description,
            "current_stock": inventory.current_stock,
            "reorder_level": inventory.reorder_level
        })

    return jsonify({
        "status": "success",
        "low_stock_count": len(low_stock),
        "low_stock": low_stock
    })


# PUT: Update inventory
@inventory_bp.route("/inventory/<string:stock_code>", methods=["PUT"])
def update_inventory(stock_code):

    data = request.get_json(silent=True) or {}

    inventory = Inventory.query.filter_by(
        stock_code=stock_code
    ).first()

    if not inventory:
        return jsonify({
            "status": "error",
            "message": "Inventory record not found"
        }), 404

    if "current_stock" in data:
        value = data["current_stock"]

        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or value < 0
        ):
            return jsonify({
                "status": "error",
                "message": "current_stock must be a non-negative integer"
            }), 400

        inventory.current_stock = value

    if "reorder_level" in data:
        value = data["reorder_level"]

        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or value < 0
        ):
            return jsonify({
                "status": "error",
                "message": "reorder_level must be a non-negative integer"
            }), 400

        inventory.reorder_level = value

    if "supplier_lead_days" in data:
        value = data["supplier_lead_days"]

        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or value < 0
        ):
            return jsonify({
                "status": "error",
                "message": "supplier_lead_days must be a non-negative integer"
            }), 400

        inventory.supplier_lead_days = value

    try:
        db.session.commit()

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Could not update inventory"
        }), 500

    return jsonify({
        "status": "success",
        "message": "Inventory updated successfully",
        "stock_code": stock_code
    })
