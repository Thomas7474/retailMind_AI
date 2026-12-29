
import { useEffect, useState } from "react";
import API from "../services/api";
import { Search } from "lucide-react";

function InventoryTable() {
  const [inventory, setInventory] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [showAll, setShowAll] = useState(false);
  const [editingCode, setEditingCode] = useState(null);
  const [newStock, setNewStock] = useState("");

  // Fetch inventory records
  const fetchInventory = () => {
    API.get("/inventory")
      .then((response) => {
        setInventory(response.data.inventory || []);
      })
      .catch((error) => {
        console.error("Error fetching inventory:", error);
      });
  };

  useEffect(() => {
    fetchInventory();
  }, []);

  // Update inventory stock
  const updateStock = (stockCode) => {
    if (newStock === "" || !Number.isInteger(Number(newStock)) || Number(newStock) < 0) {
      alert("Enter a valid stock quantity.");
      return;
    }

    API.put(`/inventory/${stockCode}`, {
      current_stock: Number(newStock)
    })
      .then(() => {
        setEditingCode(null);
        setNewStock("");
        fetchInventory();
      })
      .catch((error) => {
        console.error("Error updating stock:", error);
        alert(error.response?.data?.message || "Could not update stock.");
      });
  };

  // Search by stock code or product description
  const filteredInventory = inventory.filter((item) => {
    const search = searchTerm.toLowerCase().trim();

    return (
      String(item.stock_code).toLowerCase().includes(search) ||
      String(item.description || "").toLowerCase().includes(search)
    );
  });

  // Display first 5 records or all records
  const visibleInventory =
    searchTerm.trim() || showAll
      ? filteredInventory
      : filteredInventory.slice(0, 5);

  return (
    <div className="inventory-container">

      {/* Header and Search */}
      <div className="table-header">
        <h2>Inventory Management</h2>

        <div className="table-search">
          <Search size={18} />

          <input
            type="text"
            placeholder="Search stock code or product..."
            value={searchTerm}
            onChange={(e) => {
              setSearchTerm(e.target.value);
              setShowAll(false);
            }}
          />
        </div>
      </div>

      {/* Inventory Table */}
      <table>
        <thead>
          <tr>
            <th>Stock Code</th>
            <th>Product</th>
            <th>Current Stock</th>
            <th>Reorder Level</th>
            <th>Supplier Lead Days</th>
            <th>Action</th>
          </tr>
        </thead>

        <tbody>
          {visibleInventory.length === 0 ? (
            <tr>
              <td colSpan="6">
                No matching inventory found.
              </td>
            </tr>
          ) : (
            visibleInventory.map((item) => (
              <tr key={item.stock_code}>

                <td>{item.stock_code}</td>

                <td>{item.description}</td>

                <td>
                  {editingCode === item.stock_code ? (
                    <input
                      type="number"
                      min="0"
                      value={newStock}
                      onChange={(e) => setNewStock(e.target.value)}
                    />
                  ) : (
                    item.current_stock
                  )}
                </td>

                <td>{item.reorder_level}</td>

                <td>{item.supplier_lead_days}</td>

                <td>
                  {editingCode === item.stock_code ? (
                    <>
                      <button
                        onClick={() => updateStock(item.stock_code)}
                      >
                        Save
                      </button>

                      <button
                        onClick={() => {
                          setEditingCode(null);
                          setNewStock("");
                        }}
                      >
                        Cancel
                      </button>
                    </>
                  ) : (
                    <button
                      onClick={() => {
                        setEditingCode(item.stock_code);
                        setNewStock(String(item.current_stock));
                      }}
                    >
                      Edit
                    </button>
                  )}
                </td>

              </tr>
            ))
          )}
        </tbody>
      </table>

      {/* Show More / Show Less */}
      {!searchTerm.trim() && filteredInventory.length > 5 && (
        <div className="show-more-container">
          <button
            onClick={() => setShowAll(!showAll)}
            className="show-more-btn"
          >
            {showAll ? "Show Less" : "Show More"}
          </button>
        </div>
      )}

      {/* Search result count */}
      <p className="table-count">
        Showing {visibleInventory.length} of {filteredInventory.length} records
      </p>

    </div>
  );
}

export default InventoryTable;
