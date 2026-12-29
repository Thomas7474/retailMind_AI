import { useState } from "react";
import { ArrowLeft, Upload, FileSpreadsheet, BrainCircuit } from "lucide-react";
import API from "../services/api";

function TrainDataset({ onBack }) {
  const [previousFile, setPreviousFile] = useState(null);
  const [latestFile, setLatestFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [result, setResult] = useState(null);

  const handleTraining = async () => {
    if (!previousFile || !latestFile) {
      setMessage("Please upload both CSV files.");
      return;
    }

    if (
      !previousFile.name.toLowerCase().endsWith(".csv") ||
      !latestFile.name.toLowerCase().endsWith(".csv")
    ) {
      setMessage("Only CSV files are accepted.");
      return;
    }

    const formData = new FormData();
    formData.append("previous_year", previousFile);
    formData.append("latest_year", latestFile);

    try {
      setLoading(true);
      setMessage("");
      setResult(null);

      const response = await API.post("/datasets/train", formData);

      setResult(response.data);
      setMessage(response.data.message || "Training completed successfully.");
    } catch (error) {
      setMessage(
        error.response?.data?.message ||
        "Training failed. Please check the backend."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="train-page">
      <header className="train-header">
        <button className="back-button" onClick={onBack}>
          <ArrowLeft size={18} />
          Back to Dashboard
        </button>

        <h1>Train Dataset</h1>
        <p>
          Upload historical sales data to train your demand forecasting model.
        </p>
      </header>

      <div className="train-card">
        <div className="train-card-heading">
          <BrainCircuit size={28} />
          <div>
            <h2>Model Training</h2>
            <p>Upload sales data from the previous two years.</p>
          </div>
        </div>

        <div className="dataset-upload-grid">
          <div className="dataset-upload-box">
            <FileSpreadsheet size={32} />
            <h3>Previous Year Dataset</h3>
            <p>Example: 2025 sales data</p>

            <label className="upload-label">
              <Upload size={17} />
              Choose CSV File
              <input
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => {
                  setPreviousFile(e.target.files?.[0] || null);
                  setMessage("");
                }}
              />
            </label>

            <span className="selected-file">
              {previousFile ? previousFile.name : "No file selected"}
            </span>
          </div>

          <div className="dataset-upload-box">
            <FileSpreadsheet size={32} />
            <h3>Latest Year Dataset</h3>
            <p>Example: 2026 sales data</p>

            <label className="upload-label">
              <Upload size={17} />
              Choose CSV File
              <input
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => {
                  setLatestFile(e.target.files?.[0] || null);
                  setMessage("");
                }}
              />
            </label>

            <span className="selected-file">
              {latestFile ? latestFile.name : "No file selected"}
            </span>
          </div>
        </div>

        <div className="dataset-info">
          <strong>Required CSV columns</strong>
          <p>
            InvoiceNo, StockCode, Description, Quantity, InvoiceDate, UnitPrice, CustomerID, Country
          </p>
        </div>

        <button
          className="train-button"
          onClick={handleTraining}
          disabled={loading}
        >
          <BrainCircuit size={19} />
          {loading ? "Training Model..." : "Train Dataset"}
        </button>

        {loading && (
          <p className="training-status">
            Processing datasets and training the forecasting model. Please
            keep this page open.
          </p>
        )}

        {message && (
          <div className={`training-message ${result ? "success" : "error"}`}>
            {message}
          </div>
        )}

        {result && (
          <div className="training-results">
            <h3>Training Results</h3>
            {result.total_forecasts !== undefined && (
              <p>Forecasts generated: {result.total_forecasts}</p>
            )}
            {result.generated_recommendations !== undefined && (
              <p>
                Recommendations generated: {result.generated_recommendations}
              </p>
            )}
            {result.metrics && (
              <pre>{JSON.stringify(result.metrics, null, 2)}</pre>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default TrainDataset;