
import { useEffect, useState } from "react";
import API from "../services/api";

function ForecastOverview() {
  const [products, setProducts] = useState([]);
  const [months, setMonths] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showAll, setShowAll] = useState(false);

  useEffect(() => {
    API.get("/forecasts/monthly")
      .then((response) => {
        setProducts(response.data.products || []);
        setMonths(response.data.months || []);
      })
      .catch((error) => {
        console.error("Error fetching monthly forecasts:", error);
        setError("Unable to load monthly forecasts.");
      })
      .finally(() => setLoading(false));
  }, []);

  const formatMonth = (month) => {
    if (!month) return "Month";

    const [year, monthNumber] = month.split("-");

    return new Date(
      Number(year),
      Number(monthNumber) - 1
    ).toLocaleDateString("en-IN", {
      month: "long",
      year: "numeric",
    });
  };

  const getMonthlyDemand = (product, month) => {
    const monthlyData = (product.monthly_demand || []).find(
      (item) => item.month === month
    );

    return Number(monthlyData?.predicted_demand || 0);
  };

  const getDemandTrend = (product) => {
    if (months.length < 2) {
      return { label: "Unavailable", symbol: "—", className: "trend-neutral" };
    }

    const first = getMonthlyDemand(product, months[0]);
    const second = getMonthlyDemand(product, months[1]);

    if (first === 0 && second === 0) {
      return { label: "No demand", symbol: "—", className: "trend-neutral" };
    }

    if (first === 0) {
      return { label: "Increasing", symbol: "↑", className: "trend-increasing" };
    }

    const change = ((second - first) / first) * 100;

    if (change > 10) {
      return { label: "Increasing", symbol: "↑", className: "trend-increasing" };
    }

    if (change < -10) {
      return { label: "Decreasing", symbol: "↓", className: "trend-decreasing" };
    }

    return { label: "Stable", symbol: "→", className: "trend-neutral" };
  };

  const getMonthTotal = (month) => {
    return products.reduce(
      (total, product) => total + getMonthlyDemand(product, month),
      0
    );
  };

  // API returns products ranked by two-month demand.
  const visibleProducts = showAll ? products : products.slice(0, 10);

  return (
    <div className="forecast-container">

      <div className="forecast-heading">
        <div>
          <h2>Upcoming Demand Forecast</h2>
          <p>Product-wise demand predictions for the next two months.</p>
        </div>

        <span className="forecast-product-count">
          {products.length} products
        </span>
      </div>

      {loading ? (
        <p>Loading monthly forecasts...</p>
      ) : error ? (
        <p className="forecast-error">{error}</p>
      ) : products.length === 0 ? (
        <p>No forecast data available.</p>
      ) : (
        <>
          {/* Monthly summary cards */}
          <div className="forecast-months">
            {months.map((month) => (
              <div className="forecast-month-card" key={month}>
                <span className="forecast-card-label">
                  Expected demand
                </span>

                <h3>{formatMonth(month)}</h3>

                <h2>{getMonthTotal(month).toFixed(2)}</h2>

                <p>Units predicted</p>
              </div>
            ))}
          </div>

          {/* Product-wise demand */}
          <div className="demand-trend-heading">
            <div>
              <h3>Product Demand Trends</h3>
              <p>Products ranked by their expected demand over two months.</p>
            </div>
          </div>

          <div className="forecast-table-wrapper">
            <table className="forecast-table">
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Stock Code</th>

                  {months.map((month) => (
                    <th key={month}>{formatMonth(month)}</th>
                  ))}

                  <th>Two-Month Total</th>
                  <th>Demand Trend</th>
                </tr>
              </thead>

              <tbody>
                {visibleProducts.map((product, index) => {
                  const trend = getDemandTrend(product);

                  return (
                    <tr key={product.stock_code}>
                      <td>
                        <span className="forecast-rank">
                          {index + 1}
                        </span>
                      </td>

                      <td>
                        <strong>{product.stock_code}</strong>
                      </td>

                      {months.map((month) => (
                        <td key={month}>
                          {getMonthlyDemand(product, month).toFixed(2)}
                        </td>
                      ))}

                      <td>
                        <strong className="forecast-total">
                          {Number(product.two_month_total || 0).toFixed(2)}
                        </strong>
                      </td>

                      <td>
                        <span className={`demand-trend-badge ${trend.className}`}>
                          <span>{trend.symbol}</span>
                          {trend.label}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {/* Show more / less */}
          {products.length > 10 && (
            <div className="forecast-show-more">
              <button
                onClick={() => setShowAll((previous) => !previous)}
              >
                {showAll ? "Show Less" : `Show More (${products.length - 10} more)`}
              </button>
            </div>
          )}

          <p className="forecast-record-count">
            Showing {visibleProducts.length} of {products.length} products
          </p>
        </>
      )}
    </div>
  );
}

export default ForecastOverview;
