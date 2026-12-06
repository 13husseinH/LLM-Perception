import { useState } from "react";
import { label, useResource } from "./api";
import Comparison from "./Comparison";
import Inspector from "./Inspector";
import Jobs from "./Jobs";
import "./dashboard.css";

export default function Dashboard() {
  const [revision, setRevision] = useState(0),
    [selected, setSelected] = useState(""),
    [tab, setTab] = useState("Inspect");
  const { data, error } = useResource("/runs", revision);
  const runs = data?.runs || [],
    id = runs.find((r) => r.id === selected)?.id || runs[0]?.id;
  const inspect = (value) => {
    setSelected(value);
    setTab("Inspect");
    setRevision((v) => v + 1);
  };
  return (
    <main className="dashboard">
      <header className="workspace-head">
        <div>
          <h1>Benchmark results</h1>
          <p>Inspect visual evidence and compare recorded model responses.</p>
        </div>
        <button onClick={() => setTab("Jobs")}>
          Run experiment <span aria-hidden="true">↗</span>
        </button>
      </header>
      <div className="workspace-grid">
        <aside className="run-library" aria-label="Saved run library">
          <div className="section-head">
            <h2>Saved runs</h2>
            <button
              className="refresh"
              aria-label="Refresh saved runs"
              onClick={() => setRevision((v) => v + 1)}
            >
              ↻
            </button>
          </div>
          {error ? (
            <p role="alert">{error}</p>
          ) : !data ? (
            <p role="status">Loading saved runs…</p>
          ) : !runs.length ? (
            <p>No saved runs.</p>
          ) : null}
          {data?.errors.map((e) => (
            <p role="alert" key={e.id}>
              {e.id} · {e.message}
            </p>
          ))}
          {runs.map((r) => (
            <button
              className={"run-link " + (id === r.id ? "selected" : "")}
              key={r.id}
              aria-pressed={id === r.id}
              onClick={() => {
                setSelected(r.id);
                setTab("Inspect");
              }}
            >
              <span className="source">{label(r.provider)}</span>
              <strong>{r.model}</strong>
              <small>
                {label(r.status)} · {r.responses}/{r.planned} responses
              </small>
            </button>
          ))}
        </aside>
        <div className="run-work">
          <nav className="view-tabs" aria-label="Benchmark views">
            {["Inspect", "Compare", "Jobs"].map((t) => (
              <button
                key={t}
                aria-current={t === tab ? "page" : undefined}
                onClick={() => setTab(t)}
              >
                {t}
              </button>
            ))}
          </nav>
          {tab === "Jobs" ? (
            <Jobs inspect={inspect} />
          ) : !id ? (
            data && <p>Start a local experiment to inspect its results.</p>
          ) : tab === "Compare" ? (
            <Comparison key={id} initial={id} runs={runs} />
          ) : (
            <Inspector key={id} id={id} />
          )}
        </div>
      </div>
    </main>
  );
}
