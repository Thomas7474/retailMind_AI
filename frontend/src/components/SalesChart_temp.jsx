
import { useEffect, useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from "recharts";

import API from "../services/api";

function SalesChart() {
  const [sales, setSales] = useState([]);

  useEffect(() => {
    API.get("/sales/summary")
      .then((response) => {
        setSales(response.data.daily_sales);
      })
      .catch((error) => {
        console.error("Error fetching sales chart:", error);
      });
  }, []);

  return (
    <div className="chart-container">
      <h2>Revenue Trend</h2>

      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={sales}>
          <CartesianGrid strokeDasharray="3 3" />

          <XAxis
            dataKey="sale_date"
            tick={{ fontSize: 10 }}
            interval="preserveStartEnd"
          />

          <YAxis />

          <Tooltip
            formatter={(value) =>
              `₹${Number(value).toLocaleString("en-IN")}`
            }
          />

          <Line
            type="monotone"
            dataKey="total_revenue"
            stroke="#6366f1"
            strokeWidth={2}
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default SalesChart;
