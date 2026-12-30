# RetailMind AI – Intelligent Retail Forecasting & Inventory Management

**RetailMind AI** is an AI-powered retail analytics and inventory management system that helps businesses make smarter inventory decisions using historical sales data, machine learning, and demand forecasting.

The application analyzes sales patterns, predicts future product demand, monitors inventory levels, and generates intelligent restocking recommendations to help reduce stockouts and overstocking.

## 🚀 Live Demo

- **Frontend:** https://retailmind-ai-frontend.onrender.com
- **Backend API:** https://retailmind-ai-backend-zzde.onrender.com

*Note: The application is hosted on free-tier infrastructure. Initial requests may take some time because services can spin down after inactivity.*

## ✨ Key Features

### 📊 Sales Analytics
- View historical sales information.
- Analyze product-wise sales performance.
- Monitor sales trends and business activity.

### 🤖 AI-Powered Demand Forecasting
- Predict future product demand using historical sales data.
- Use a two-stage machine learning architecture.
- Generate forecasts for upcoming days.
- Analyze product-level demand patterns.

### 📦 Inventory Management
- Monitor current inventory levels.
- Track available stock for individual products.
- Identify products that may require restocking.

### 🧠 Intelligent Recommendations
- Automatically generate inventory replenishment recommendations.
- Suggest quantities based on predicted demand and available stock.
- Allow managers to approve or reject recommendations.
- Track received quantities for approved recommendations.

### 📁 Dataset Upload & Model Training
- Upload historical sales data through CSV files.
- Preprocess uploaded transaction data internally.
- Train and evaluate machine learning models.
- Generate updated demand forecasts and inventory recommendations.

## 🧠 Machine Learning Approach

RetailMind AI uses a **two-stage XGBoost architecture** for demand prediction.

**Stage 1 – Demand Classification**

An XGBoost Classifier predicts whether a product is likely to have demand on a particular day.

**Stage 2 – Demand Quantity Prediction**

An XGBoost Regressor estimates the expected quantity of products sold.

The prediction pipeline uses features such as:

- Historical sales (lag features)
- Rolling average sales
- Product identifiers
- Day of the week
- Month and date-related features

This two-stage approach helps the system distinguish between days with no demand and days with positive demand before estimating the quantity.

## 🛠️ Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React.js, Vite, JavaScript |
| UI & Charts | CSS, Recharts, Lucide React |
| Backend | Python, Flask |
| Database | MySQL, TiDB Cloud |
| Machine Learning | XGBoost, Scikit-learn |
| Data Processing | Pandas, NumPy |
| API Communication | Axios, REST API |
| Containerization | Docker, Docker Compose |
| Deployment | Render |

## 🏗️ System Architecture

```text
              USER
                |
                v
       React Frontend (Vite)
                |
                | REST API
                v
          Flask Backend
                |
        +-------+-------+
        |               |
        v               v
   TiDB / MySQL    ML Prediction
     Database        Pipeline
                         |
                 +-------+-------+
                 |               |
                 v               v
           XGBoost         Forecast Results
          Classifier       & Recommendations
                 |
                 v
          XGBoost Regressor
```

## 📂 Project Structure

```text
RetailMindAI/
│
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── requirements.txt
│   ├── models/
│   ├── routes/
│   ├── services/
│   └── uploads/
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
├── ml/
│   ├── train.py
│   ├── predict.py
│   ├── models/
│   └── model_versions/
│
├── docker-compose.yml
├── .gitignore
└── README.md
```

## ⚙️ Local Installation & Setup

### Prerequisites

Make sure you have the following installed:

- Python 3.11+
- Node.js and npm
- MySQL 8.0+
- Git
- Docker Desktop (optional)

### 1. Clone the Repository

```bash
git clone https://github.com/Thomas7474/retailMind_AI.git

cd retailMind_AI
```

### 2. Backend Setup

Create and activate a Python virtual environment:

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r backend/requirements.txt
```

Configure the database environment variables.

Create a `.env` file in the `backend/` directory:

```env
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_HOST=localhost
DB_PORT=3306
DB_NAME=retailmind
```

Create the `retailmind` database in MySQL and initialize the application tables using the project's database setup.

Start the Flask backend:

```bash
python backend/app.py
```

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Create a `.env` file in the frontend directory:

```env
VITE_API_URL=http://localhost:5000/api
```

Start the development server:

```bash
npm run dev
```

The frontend will be available at the local URL displayed by Vite, usually:

```text
http://localhost:5173
```

### 4. Run Using Docker (Optional)

From the project root:

```bash
docker compose up --build
```

Docker Compose starts the frontend, backend, and MySQL database using the project configuration.

## 📄 Dataset Format

The application accepts sales transaction data in CSV format.

Expected columns:

| Column | Description |
|---|---|
| InvoiceNo | Transaction invoice number |
| StockCode | Product identifier |
| Description | Product description |
| Quantity | Quantity sold |
| InvoiceDate | Date and time of transaction |
| UnitPrice | Price per unit |
| CustomerID | Customer identifier |
| Country | Customer country |

The preprocessing pipeline transforms transaction-level records into daily product-level sales data for model training and forecasting.

## 📈 Model Evaluation

The machine learning pipeline evaluates forecasting performance using metrics such as:

- Mean Absolute Error (MAE)
- Root Mean Squared Error (RMSE)
- Weighted Absolute Percentage Error (WAPE)

Chronological data splitting is used to preserve the time-series order during model evaluation.

## ☁️ Deployment

RetailMind AI is deployed using:

- **Render Static Site:** React frontend
- **Render Web Service:** Flask backend
- **TiDB Cloud Starter:** MySQL-compatible cloud database

The frontend communicates with the backend through REST API endpoints, while the backend connects to the cloud database.

## 🔮 Future Improvements

- Advanced forecasting models and model comparison.
- Improved forecasting accuracy through additional historical data.
- Interactive business intelligence dashboards.
- Automated inventory optimization.
- Enhanced model monitoring and performance tracking.
- Scalable cloud infrastructure for larger datasets.

## 👨‍💻 Author

**Thomas Tharakan**

Computer Science and Engineering

GitHub: [Thomas7474](https://github.com/Thomas7474)

---

⭐ If you find this project interesting, consider giving the repository a star!
