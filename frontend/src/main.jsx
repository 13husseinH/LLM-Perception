import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import Dashboard from "./dashboard/Dashboard";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <header className="app-bar">
      <a href="/dashboard" className="wordmark">
        XAI<span> / </span>Vision
      </a>
      <nav aria-label="Applications">
        <a
          href="/dashboard"
          aria-current={location.pathname === "/dashboard" ? "page" : undefined}
        >
          Benchmarks
        </a>
        <a
          href="/"
          aria-current={location.pathname === "/" ? "page" : undefined}
        >
          Classifier
        </a>
      </nav>
    </header>
    {location.pathname.replace(/\/$/, "") === "/dashboard" ? (
      <Dashboard />
    ) : (
      <App />
    )}
  </React.StrictMode>,
);
