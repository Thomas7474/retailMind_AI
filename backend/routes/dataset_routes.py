
import json
import shutil
import tempfile
import uuid

from pathlib import Path
from decimal import Decimal

from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename

from services.dataset_service import preprocess_uploaded_files
from ml.train import train_models

from models import db
from models.product import Product
from models.sales import DailySale

from routes.forecast_routes import generate_and_save_forecasts
from routes.recommendation_routes import (
    generate_recommendations_for_inventory
)


dataset_bp = Blueprint("datasets", __name__)

BASE_DIR = Path(__file__).resolve().parent.parent.parent

UPLOAD_DIR = BASE_DIR / "backend" / "uploads"
MODEL_VERSIONS_DIR = BASE_DIR / "ml" / "model_versions"
ACTIVE_MODEL_FILE = BASE_DIR / "ml" / "active_model.json"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MODEL_VERSIONS_DIR.mkdir(parents=True, exist_ok=True)


@dataset_bp.route("/datasets/train", methods=["POST"])
def train_dataset():

    staging_dir = None
    temporary_config = None
    database_committed = False
    model_activated = False
    previous_active_config = None

    try:

        # 1. Validate uploaded files

        if "previous_year" not in request.files:
            return jsonify({
                "status": "error",
                "message": "Previous year CSV file is required"
            }), 400

        if "latest_year" not in request.files:
            return jsonify({
                "status": "error",
                "message": "Latest year CSV file is required"
            }), 400

        previous_file = request.files["previous_year"]
        latest_file = request.files["latest_year"]

        if not previous_file.filename or not latest_file.filename:
            return jsonify({
                "status": "error",
                "message": "Please select both CSV files"
            }), 400

        if not previous_file.filename.lower().endswith(".csv"):
            return jsonify({
                "status": "error",
                "message": "Previous year file must be CSV"
            }), 400

        if not latest_file.filename.lower().endswith(".csv"):
            return jsonify({
                "status": "error",
                "message": "Latest year file must be CSV"
            }), 400

        # 2. Save uploaded files temporarily

        with tempfile.TemporaryDirectory(
            dir=UPLOAD_DIR
        ) as temp_dir:

            temp_path = Path(temp_dir)

            previous_path = temp_path / (
                "previous_" + secure_filename(previous_file.filename)
            )

            latest_path = temp_path / (
                "latest_" + secure_filename(latest_file.filename)
            )

            previous_file.save(previous_path)
            latest_file.save(latest_path)

            # 3. Preprocess datasets

            processed_df = preprocess_uploaded_files(
                previous_path,
                latest_path
            )

            if processed_df.empty:
                raise ValueError(
                    "No valid sales records found after preprocessing"
                )

            # 4. Create a new model version

            version = uuid.uuid4().hex

            staging_dir = MODEL_VERSIONS_DIR / version
            staging_dir.mkdir(parents=True, exist_ok=False)

            # 5. Train models

            metrics = train_models(
                processed_df,
                staging_dir
            )

            required_files = [
                "demand_classifier.json",
                "demand_quantity_regressor.json",
                "product_categories.pkl",
                "threshold_settings.pkl"
            ]

            for filename in required_files:
                if not (staging_dir / filename).exists():
                    raise RuntimeError(
                        f"Training did not generate {filename}"
                    )

            # 6. Prepare product records

            stock_codes = (
                processed_df["StockCode"]
                .astype(str)
                .unique()
                .tolist()
            )

            existing_products = Product.query.filter(
                Product.stock_code.in_(stock_codes)
            ).all()

            product_lookup = {
                product.stock_code: product
                for product in existing_products
            }

            for stock_code in stock_codes:

                descriptions = processed_df.loc[
                    processed_df["StockCode"].astype(str) == stock_code,
                    "Description"
                ]

                description = (
                    descriptions.iloc[-1]
                    if not descriptions.empty
                    else "Unknown Product"
                )

                if stock_code in product_lookup:

                    product = product_lookup[stock_code]

                    if description != "Unknown Product":
                        product.description = str(description)

                else:

                    product = Product(
                        stock_code=stock_code,
                        description=str(description)
                    )

                    db.session.add(product)

            # 7. Prepare daily sales records

            sales_records = []

            for row in processed_df.itertuples(index=False):

                units = float(row.units_sold)

                if abs(units - round(units)) > 0.000001:
                    raise ValueError(
                        f"Fractional sales quantity found for "
                        f"product {row.StockCode}. "
                        f"Your daily_sales table uses integer quantities."
                    )

                sales_records.append({
                    "stock_code": str(row.StockCode),
                    "sale_date": row.Date.date(),
                    "units_sold": int(round(units)),
                    "revenue": Decimal(
                        str(round(float(row.revenue), 2))
                    ),
                    "average_price": Decimal(
                        str(round(float(row.average_price), 2))
                    )
                })

            # 8. Replace historical sales data

            DailySale.query.delete(
                synchronize_session=False
            )

            db.session.bulk_insert_mappings(
                DailySale,
                sales_records
            )

            db.session.flush()

            # 9. Generate forecasts for the next two calendar months

            forecast_input = processed_df.rename(
                columns={
                    "StockCode": "stock_code",
                    "Date": "sale_date"
                }
            )[
                [
                    "stock_code",
                    "sale_date",
                    "units_sold"
                ]
            ].copy()

            forecast_count = generate_and_save_forecasts(
                days=None,
                model_dir=staging_dir,
                sales_df=forecast_input
            )

            db.session.flush()

            # 10. Generate inventory recommendations

            recommendation_count = (
                generate_recommendations_for_inventory()
            )

            db.session.flush()

            # 11. Save the previous active model configuration

            if ACTIVE_MODEL_FILE.exists():
                previous_active_config = ACTIVE_MODEL_FILE.read_bytes()

            # 12. Activate the newly trained model

            active_config = {
                "version": version,
                "model_dir": str(
                    staging_dir.relative_to(BASE_DIR)
                )
            }

            temporary_config = BASE_DIR / "ml" / (
                f"active_model_{version}.tmp"
            )

            with open(
                temporary_config,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    active_config,
                    file,
                    indent=4
                )

            temporary_config.replace(ACTIVE_MODEL_FILE)

            temporary_config = None
            model_activated = True

            # 13. Commit database changes

            db.session.commit()
            database_committed = True

        # 14. Return results

        return jsonify({
            "status": "success",
            "message": "Dataset training and forecasting completed successfully",
            "model_version": version,
            "processed_records": int(len(processed_df)),
            "products_processed": int(len(stock_codes)),
            "sales_records_imported": len(sales_records),
            "forecast_period": "Next two complete calendar months",
            "total_forecasts": forecast_count,
            "recommendations_generated": recommendation_count,
            "metrics": metrics
        }), 200

    except Exception as error:

        import traceback
        traceback.print_exc()

        db.session.rollback()

        # Restore the previous active model if database commit fails

        if model_activated and not database_committed:

            try:

                if previous_active_config is not None:

                    restore_file = BASE_DIR / "ml" / (
                        f"active_model_restore_{uuid.uuid4().hex}.tmp"
                    )

                    restore_file.write_bytes(
                        previous_active_config
                    )

                    restore_file.replace(ACTIVE_MODEL_FILE)

                else:

                    ACTIVE_MODEL_FILE.unlink(missing_ok=True)

            except Exception as restore_error:

                return jsonify({
                    "status": "error",
                    "message": str(error),
                    "model_restore_error": str(restore_error),
                    "warning": "Model restoration failed. Staging files were retained."
                }), 500

        if temporary_config and temporary_config.exists():
            temporary_config.unlink(missing_ok=True)

        # Delete incomplete model versions

        if (
            staging_dir
            and staging_dir.exists()
            and not database_committed
        ):
            shutil.rmtree(
                staging_dir,
                ignore_errors=True
            )

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500
