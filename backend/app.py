
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import text

from config import Config
from models import db

# Existing routes
from routes.product_routes import product_bp
from routes.inventory_routes import inventory_bp
from routes.sales_routes import sales_bp
from routes.forecast_routes import forecast_bp
from routes.recommendation_routes import recommendation_bp

# New dataset training route
from routes.dataset_routes import dataset_bp

# Import models so SQLAlchemy registers them
from models.product import Product
from models.inventory import Inventory
from models.sales import DailySale
from models.forecast import Forecast
from models.recommendations import Recommendation


def create_app():

    app = Flask(__name__)

    # Load configuration
    app.config.from_object(Config)

    # Initialise extensions
    db.init_app(app)
    CORS(app)

    # Register API routes
    app.register_blueprint(product_bp, url_prefix="/api")
    app.register_blueprint(inventory_bp, url_prefix="/api")
    app.register_blueprint(sales_bp, url_prefix="/api")
    app.register_blueprint(forecast_bp, url_prefix="/api")
    app.register_blueprint(recommendation_bp, url_prefix="/api")
    app.register_blueprint(dataset_bp, url_prefix="/api")

    @app.route("/")
    def home():
        return jsonify({
            "message": "RetailMind AI Backend is running"
        })

    @app.route("/api/health")
    def health():
        return jsonify({
            "status": "success",
            "message": "Backend is running"
        })

    @app.route("/api/db-check")
    def database_check():
        try:
            with db.engine.connect() as connection:
                connection.execute(text("SELECT 1"))

            return jsonify({
                "status": "success",
                "database": "retailmind",
                "message": "MySQL connected successfully"
            })

        except Exception as error:
            return jsonify({
                "status": "error",
                "message": str(error)
            }), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
