
from flask import Blueprint, jsonify, request

from models import db
from models.product import Product
from models.inventory import Inventory

product_bp = Blueprint("products", __name__)


# GET: Retrieve products with pagination and search
@product_bp.route("/products", methods=["GET"])
def get_products():

    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    search = request.args.get("search", "").strip()

    # Prevent invalid pagination values
    page = max(page, 1)
    per_page = min(max(per_page, 1), 100)

    query = db.session.query(Product, Inventory).outerjoin(
        Inventory,
        Product.stock_code == Inventory.stock_code
    )

    # Search by product code or description
    if search:
        query = query.filter(
            db.or_(
                Product.stock_code.ilike(f"%{search}%"),
                Product.description.ilike(f"%{search}%")
            )
        )

    total = query.count()

    results = query.order_by(Product.stock_code).offset(
        (page - 1) * per_page
    ).limit(per_page).all()

    products = []

    for product, inventory in results:
        products.append({
            "stock_code": product.stock_code,
            "description": product.description,
            "current_stock": inventory.current_stock if inventory else 0,
            "reorder_level": inventory.reorder_level if inventory else 0,
            "supplier_lead_days": inventory.supplier_lead_days if inventory else 7
        })

    return jsonify({
        "status": "success",
        "total_products": total,
        "page": page,
        "per_page": per_page,
        "products": products
    })


# GET: Retrieve one product by stock code
@product_bp.route("/products/<string:stock_code>", methods=["GET"])
def get_product(stock_code):

    result = db.session.query(Product, Inventory).outerjoin(
        Inventory,
        Product.stock_code == Inventory.stock_code
    ).filter(
        Product.stock_code == stock_code
    ).first()

    if not result:
        return jsonify({
            "status": "error",
            "message": "Product not found"
        }), 404

    product, inventory = result

    return jsonify({
        "status": "success",
        "product": {
            "stock_code": product.stock_code,
            "description": product.description,
            "current_stock": inventory.current_stock if inventory else 0,
            "reorder_level": inventory.reorder_level if inventory else 0,
            "supplier_lead_days": inventory.supplier_lead_days if inventory else 7
        }
    })
