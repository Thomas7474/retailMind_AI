
import { useEffect, useState } from "react";
import API from "../services/api";
import { Search, TrendingUp, Package, CalendarDays } from "lucide-react";

function RecommendationTable() {
  const [recommendations, setRecommendations] = useState([]);
  const [receivedQuantities, setReceivedQuantities] = useState({});
  const [searchTerm, setSearchTerm] = useState("");
  const [showAll, setShowAll] = useState(false);
  const [toast, setToast] = useState(null);
  const [loading, setLoading] = useState(true);

  // Fetch recommendations
  const fetchRecommendations = () => {
    API.get("/recommendations")
      .then((response) => {
        setRecommendations(response.data.recommendations || []);
      })
      .catch((error) => {
        console.error("Error fetching recommendations:", error);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchRecommendations();
  }, []);

  // Format month
  const formatMonth = (month) => {
    if (!month) return "-";

    return new Date(`${month}-01T00:00:00`).toLocaleDateString(
      "en-IN",
      {
        month: "short",
        year: "numeric",
      }
    );
  };

  // Get demand for a particular month
  const getMonthlyDemand = (item, index) => {
    return item.monthly_demand?.[index]?.predicted_demand ?? 0;
  };

  // Approve or reject recommendation
  const updateStatus = (id, status) => {
    API.put(`/recommendations/${id}`, { status })
      .then(() => {
        setToast({
          type: "success",
          message: `Recommendation ${status} successfully`,
        });

        fetchRecommendations();

        setTimeout(() => setToast(null), 3000);
      })
      .catch((error) => {
        setToast({
          type: "error",
          message:
            error.response?.data?.message ||
            "Unable to update recommendation",
        });

        setTimeout(() => setToast(null), 3000);
      });
  };

  // Receive goods and update inventory
  const receiveGoods = (id) => {
    const quantity = Number(receivedQuantities[id]);

    if (!Number.isInteger(quantity) || quantity <= 0) {
      setToast({
        type: "error",
        message: "Enter a valid received quantity",
      });
      return;
    }

    API.post(`/recommendations/${id}/receive`, {
      received_quantity: quantity,
    })
      .then((response) => {
        const stockCode = response.data.stock_code;

        setToast({
          type: "success",
          message: `${quantity} units of ${stockCode} added`,
        });

        setReceivedQuantities((previous) => ({
          ...previous,
          [id]: "",
        }));

        fetchRecommendations();

        window.dispatchEvent(new Event("inventory-updated"));

        setTimeout(() => setToast(null), 3000);
      })
      .catch((error) => {
        setToast({
          type: "error",
          message:
            error.response?.data?.message ||
            "Unable to receive goods",
        });

        setTimeout(() => setToast(null), 3000);
      });
  };

  // Search recommendations
  const filteredRecommendations = recommendations.filter((item) => {
    const search = searchTerm.toLowerCase().trim();

    return (
      String(item.stock_code).toLowerCase().includes(search) ||
      String(item.description || "").toLowerCase().includes(search) ||
      String(item.status).toLowerCase().includes(search)
    );
  });

  // Show first five records initially
  const visibleRecommendations =
    searchTerm.trim() || showAll
      ? filteredRecommendations
      : filteredRecommendations.slice(0, 5);

  // Get the two forecast months from available records
  const forecastMonths = [
    ...new Set(
      recommendations.flatMap((item) =>
        (item.monthly_demand || []).map((month) => month.month)
      )
    ),
  ].sort();

  const monthOne = forecastMonths[0];
  const monthTwo = forecastMonths[1];

  // Summary counts
  const pendingCount = recommendations.filter(
    (item) => item.status === "pending"
  ).length;

  const approvedCount = recommendations.filter(
    (item) => item.status === "approved"
  ).length;

  const totalSuggested = recommendations
    .filter((item) => item.status === "pending")
    .reduce(
      (total, item) =>
        total + Number(item.suggested_purchase_quantity || 0),
      0
    );

  if (loading) {
    return (
      <div className="recommendation-container">
        <p>Loading stock recommendations...</p>
      </div>
    );
  }

  return (
    <div className="recommendation-container">

      {/* Toast notification */}
      {toast && (
        <div
          className={`toast-notification ${toast.type}`}
          role="status"
        >
          <span className="toast-icon">
            {toast.type === "success" ? "✓" : "!"}
          </span>
          <span>{toast.message}</span>
        </div>
      )}

      {/* Header */}
      <div className="table-header">
        <div>
          <h2>AI Stock Preparation Planner</h2>
          <p>Two-month demand and inventory replenishment plan</p>
        </div>

        <div className="table-search">
          <Search size={18} />

          <input
            type="text"
            placeholder="Search product, stock code or status..."
            value={searchTerm}
            onChange={(e) => {
              setSearchTerm(e.target.value);
              setShowAll(false);
            }}
          />
        </div>
      </div>

      {/* Summary cards */}
      <div className="recommendation-summary">

        <div className="recommendation-summary-card">
          <Package size={22} />
          <div>
            <span>Pending Recommendations</span>
            <h3>{pendingCount}</h3>
          </div>
        </div>

        <div className="recommendation-summary-card">
          <TrendingUp size={22} />
          <div>
            <span>Total Suggested Purchase</span>
            <h3>{totalSuggested.toLocaleString("en-IN")} units</h3>
          </div>
        </div>

        <div className="recommendation-summary-card">
          <CalendarDays size={22} />
          <div>
            <span>Approved Recommendations</span>
            <h3>{approvedCount}</h3>
          </div>
        </div>

      </div>

      {/* Forecast period */}
      {monthOne && monthTwo && (
        <div className="forecast-period">
          <span>Forecast period:</span>
          <strong>
            {formatMonth(monthOne)} – {formatMonth(monthTwo)}
          </strong>
        </div>
      )}

      {/* Recommendations table */}
      <div className="recommendation-table-wrapper">
        <table className="recommendation-table">

          <thead>
            <tr>
              <th>Product</th>
              <th>{formatMonth(monthOne)} Demand</th>
              <th>{formatMonth(monthTwo)} Demand</th>
              <th>Two-Month Demand</th>
              <th>Current Stock</th>
              <th>Suggested Purchase</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>

          <tbody>
            {visibleRecommendations.length === 0 ? (
              <tr>
                <td colSpan="8">
                  No matching recommendations found.
                </td>
              </tr>
            ) : (
              visibleRecommendations.map((item) => (
                <tr key={item.id}>

                  {/* Product */}
                  <td>
                    <div className="recommendation-product">
                      <strong>{item.description || "Unknown Product"}</strong>
                      <small>{item.stock_code}</small>
                    </div>
                  </td>

                  {/* First month */}
                  <td>
                    {item.monthly_demand?.length
                      ? getMonthlyDemand(item, 0).toFixed(2)
                      : "-"}
                  </td>

                  {/* Second month */}
                  <td>
                    {item.monthly_demand?.length > 1
                      ? getMonthlyDemand(item, 1).toFixed(2)
                      : "-"}
                  </td>

                  {/* Combined demand */}
                  <td>
                    <strong>
                      {Number(item.two_month_demand || 0).toFixed(2)}
                    </strong>
                  </td>

                  {/* Current inventory */}
                  <td>{item.current_stock}</td>

                  {/* Suggested purchase */}
                  <td>
                    <strong className="suggested-quantity">
                      {item.suggested_purchase_quantity}
                    </strong>
                  </td>

                  {/* Status */}
                  <td>
                    <span className={`recommendation-status ${item.status}`}>
                      {item.status}
                    </span>
                  </td>

                  {/* Actions */}
                  <td className="recommendation-actions">

                    {item.status === "pending" && (
                      <>
                        <button
                          className="approve-btn"
                          onClick={() =>
                            updateStatus(item.id, "approved")
                          }
                        >
                          Approve
                        </button>

                        <button
                          className="reject-btn"
                          onClick={() =>
                            updateStatus(item.id, "rejected")
                          }
                        >
                          Reject
                        </button>
                      </>
                    )}

                    {item.status === "approved" && (
                      <div className="receive-controls">
                        <input
                          type="number"
                          min="1"
                          placeholder="Quantity"
                          value={receivedQuantities[item.id] || ""}
                          onChange={(e) =>
                            setReceivedQuantities((previous) => ({
                              ...previous,
                              [item.id]: e.target.value,
                            }))
                          }
                        />

                        <button
                          className="receive-btn"
                          onClick={() => receiveGoods(item.id)}
                        >
                          Receive
                        </button>
                      </div>
                    )}

                    {(item.status === "rejected" ||
                      item.status === "received") && (
                      <span className="no-action">Completed</span>
                    )}

                  </td>

                </tr>
              ))
            )}
          </tbody>

        </table>
      </div>

      {/* Show more / less */}
      {!searchTerm.trim() &&
        filteredRecommendations.length > 5 && (
          <div className="show-more-container">
            <button
              className="show-more-btn"
              onClick={() => setShowAll(!showAll)}
            >
              {showAll ? "Show Less" : "Show More"}
            </button>
          </div>
        )}

      {/* Record count */}
      <p className="table-count">
        Showing {visibleRecommendations.length} of{" "}
        {filteredRecommendations.length} recommendations
      </p>

    </div>
  );
}

export default RecommendationTable;
