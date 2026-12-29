
import SalesChart from "./components/SalesChart_temp";
import LowStock from "./components/LowStock_temp";
import ForecastOverview from "./components/ForecastOverview";
import InventoryTable from "./components/InventoryTable";
import RecommendationTable from "./components/RecommendationTable";

import TrainDataset from "./components/TrainDataset";

import { ArrowUp } from "lucide-react";

import { useEffect, useState } from "react";
import API from "./services/api";

import {
  Package,
  Warehouse,
  ShoppingCart,
  ChartNoAxesCombined,
  Bell,
  ClipboardList,
  AlertTriangle,
  Database
} from "lucide-react";

import "./App.css";

function App() {
  const [productCount, setProductCount] = useState(0);
  const [inventoryCount, setInventoryCount] = useState(0);
  const [lowStockCount, setLowStockCount] = useState(0);
  const [pendingCount, setPendingCount] = useState(0);
  const [currentPage, setCurrentPage] = useState("dashboard");

  const [activeSection, setActiveSection] = useState("products");

  useEffect(() => {

      if (currentPage !== "dashboard") return;

    API.get("/inventory")
  .then((response) => {
    setProductCount((response.data.inventory || []).length);
  })
  .catch((error) => console.error("Products:", error));

    API.get("/inventory")
      .then((response) => {
        const inventory = response.data.inventory || [];

        const totalUnits = inventory.reduce(
          (total, item) => total + Number(item.current_stock || 0),
          0
        );

        setInventoryCount(totalUnits);
      })
      .catch((error) => console.error("Inventory:", error));

    API.get("/inventory/low-stock")
      .then((response) => {
        setLowStockCount((response.data.low_stock || []).length);
      })
      .catch((error) => console.error("Low stock:", error));

    API.get("/recommendations")
      .then((response) => {
        const recommendations = response.data.recommendations || [];

        setPendingCount(
          recommendations.filter((item) => item.status === "pending").length
        );
      })
      .catch((error) => console.error("Recommendations:", error));
  }, [currentPage]);

  const navigateTo = (section) => {
    setActiveSection(section);

    document.getElementById(section)?.scrollIntoView({
      behavior: "smooth",
      block: "start"
    });
  };

  const scrollToTop = () => {
  window.scrollTo({
    top: 0,
    behavior: "smooth"
  });
};

const [showBackToTop, setShowBackToTop] = useState(false);

useEffect(() => {
  const handleScroll = () => {
    setShowBackToTop(
      window.scrollY > document.documentElement.scrollHeight / 2
    );
  };

  window.addEventListener("scroll", handleScroll);

  return () => {
    window.removeEventListener("scroll", handleScroll);
  };
}, []);

useEffect(() => {
  const sections = [
    "products",
    "sales",
    "forecasts",
    "inventory",
    "recommendations"
  ];

  const handleScroll = () => {
    let current = "products";

    sections.forEach((id) => {
      const section = document.getElementById(id);

      if (section && section.getBoundingClientRect().top <= 160) {
        current = id;
      }
    });

    setActiveSection(current);
  };

  window.addEventListener("scroll", handleScroll);
  handleScroll();

  return () => window.removeEventListener("scroll", handleScroll);
}, []);



if (currentPage === "train") {
  return (
    <TrainDataset
      onBack={() => setCurrentPage("dashboard")}
    />
  );
}

  return (
    <div className="app-container">

      {/* Sidebar */}
      <aside className="sidebar">

        <h2 className="logo">
          RetailMind<span> AI</span>
        </h2>

        <p className="menu-label">MAIN MENU</p>

        <nav>

          <a
            className={`nav-item ${activeSection === "products" ? "active" : ""}`}
            onClick={() => navigateTo("products")}
          >
            <Package size={19} />
            Products
          </a>

          <a
            className={`nav-item ${activeSection === "sales" ? "active" : ""}`}
            onClick={() => navigateTo("sales")}
          >
            <ShoppingCart size={19} />
            Sales
          </a>

          <a
            className={`nav-item ${activeSection === "forecasts" ? "active" : ""}`}
            onClick={() => navigateTo("forecasts")}
          >
            <ChartNoAxesCombined size={19} />
            Forecasts
          </a>


          <a
            className={`nav-item ${activeSection === "inventory" ? "active" : ""}`}
            onClick={() => navigateTo("inventory")}
          >
            <Warehouse size={19} />
            Inventory
          </a>

          

          

          <a
            className={`nav-item ${activeSection === "recommendations" ? "active" : ""}`}
            onClick={() => navigateTo("recommendations")}
          >
            <ClipboardList size={19} />
            Recommendations
          </a>

        </nav>

            <div className="sidebar-bottom">
  <div
    className={`nav-item ${currentPage === "train" ? "active" : ""}`}
    onClick={() => setCurrentPage("train")}
  >
    <Database size={18} />
    <span>Train Dataset</span>
  </div>
</div>

      </aside>

      {/* Main Content */}
      <main className="main-content">

        {/* Topbar */}
        <header className="topbar">

          <div>
            <h2>RetailMind AI</h2>
            <p>Welcome to RetailMind AI</p>
          </div>

          <div className="topbar-actions">
            
          </div>

        </header>

        {/* Dashboard Content */}
        <section className="dashboard-content" id="products">

          <h2>Overview</h2>

          <p className="subtitle">
            Monitor your products, inventory and demand.
          </p>

          {/* Summary Cards */}
          <div className="stats-grid">

            <div className="stat-card">
              <Package />
              <p>Total Products</p>
              <h2>{productCount.toLocaleString()}</h2>
            </div>

            <div className="stat-card">
              <Warehouse />
              <p>Total Inventory Units</p>
              <h2>{inventoryCount.toLocaleString()}</h2>
            </div>

            <div className="stat-card">
              <AlertTriangle />
              <p>Low Stock Items</p>
              <h2>{lowStockCount.toLocaleString()}</h2>
            </div>

            <div className="stat-card">
              <ClipboardList />
              <p>Pending Recommendations</p>
              <h2>{pendingCount.toLocaleString()}</h2>
            </div>

          </div>

          {/* Welcome Banner */}
          <div className="welcome-card">
            <h2>Intelligent Inventory Management</h2>
            <p>
              Analyze historical sales, predict future demand
              and generate intelligent inventory recommendations.
            </p>
          </div>

          {/* Sales */}
          <div id="sales" className="navigation-section">
            <SalesChart />
          </div>

          {/* Low Stock */}
          <div className="navigation-section">
            <LowStock />
          </div>

          {/* Forecasts */}
          <div id="forecasts" className="navigation-section">
            <ForecastOverview />
          </div>

          {/* Inventory */}
          <div id="inventory" className="navigation-section">
            <InventoryTable />
          </div>

          {/* Recommendations */}
          <div id="recommendations" className="navigation-section">
            <RecommendationTable />
          </div>

        </section>

        {/* Footer */}
<footer className="footer">
  <p>© 2026 RetailMind AI. All rights reserved.</p>
</footer>

{showBackToTop && (
  <button
    className="back-to-top"
    onClick={scrollToTop}
    title="Back to top"
    aria-label="Back to top"
  >
    <ArrowUp size={22} />
  </button>
)}

      </main>

    </div>

    

    
  );
}

export default App;
