import { useState } from "react";
import "./App.css";

const API_URL = "https://toll-sense.onrender.com/predict-toll-cost";

function App() {
  const [route, setRoute] = useState("");
  const [balance, setBalance] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setResult(null);

    if (!route.trim()) {
      setError("Please enter a route.");
      return;
    }
    if (balance === "" || Number(balance) < 0) {
      setError("Please enter a valid, non-negative balance.");
      return;
    }

    setLoading(true);
    try {
      const response = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ route, balance: Number(balance) }),
      });

      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail || `Request failed (status ${response.status})`);
      }

      const data = await response.json();
      setResult(data);
    } catch (err) {
      if (err instanceof TypeError) {
        setError("Could not reach the server. Is the FastAPI backend running on port 8000?");
      } else {
        setError(err.message);
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page">
      <h1>API Based Toll Cost Prediction </h1>

      <form onSubmit={handleSubmit} className="form">
        <label>
          Route
          <input
            type="text"
            placeholder="e.g. Bangalore to Mysore"
            value={route}
            onChange={(e) => setRoute(e.target.value)}
          />
        </label>

        <label>
          Current balance (₹)
          <input
            type="number"
            placeholder="e.g. 500"
            value={balance}
            onChange={(e) => setBalance(e.target.value)}
          />
        </label>

        <button type="submit" disabled={loading}>
          {loading ? "Checking..." : "Predict Toll Cost"}
        </button>
      </form>

      {loading && <p className="status">⏳ Calling the pipeline...</p>}

      {error && <p className="error">⚠️ {error}</p>}

      {result && (
        <div className="result">
          <h2>{result.origin} → {result.destination}</h2>
          <p className="summary">{result.summary_message}</p>
          {!result.matched_known_route && (
            <p className="warning">
              ⚠️ We don't have exact toll data for this route — this is an estimate based on generic defaults.
            </p>
          )}
          <table>
            <tbody>
              <tr><td>Total toll cost</td><td>₹{result.total_toll_cost}</td></tr>
              <tr><td>Balance</td><td>₹{result.balance}</td></tr>
              <tr><td>Status</td><td>{result.balance_status}</td></tr>
              {result.balance_status === "sufficient" ? (
                <tr><td>Balance after trip</td><td>₹{result.balance_after_trip}</td></tr>
              ) : (
                <tr><td>Shortfall</td><td>₹{result.shortfall}</td></tr>
              )}
            </tbody>
          </table>
          <details>
            <summary>Toll checkpoints</summary>
            <ul>
              {result.checkpoints.map((cp) => (
                <li key={cp}>{cp} — ₹{result.checkpoint_costs[cp]}</li>
              ))}
            </ul>
          </details>
        </div>
      )}
    </div>
  );
}

export default App;