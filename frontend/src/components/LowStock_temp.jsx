import { useEffect, useState } from "react";
import API from "../services/api";

function LowStock() {
  const [products, setProducts] = useState([]);

  useEffect(() => {
    API.get("/inventory/low-stock")
      .then((response) => {
        setProducts(response.data.low_stock);
      })
      .catch((error) => {
        console.error("Error fetching low-stock products:", error);
      });
  }, []);

  return (
    <div className="low-stock-container">
      <h2>Low Stock Products</h2>

      {products.length === 0 ? (
        <p>No low-stock products.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Stock Code</th>
              <th>Product</th>
              <th>Current Stock</th>
              <th>Reorder Level</th>
            </tr>
          </thead>

          <tbody>
            {products.map((product) => (
              <tr key={product.stock_code}>
                <td>{product.stock_code}</td>
                <td>{product.description}</td>
                <td>{product.current_stock}</td>
                <td>{product.reorder_level}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default LowStock;