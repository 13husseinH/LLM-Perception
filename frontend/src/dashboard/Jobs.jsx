import { useEffect, useState } from "react";
import { label, request } from "./api";

const active = (s) => ["queued", "running", "cancelling"].includes(s);

export default function Jobs({ inspect }) {
  const [jobs, setJobs] = useState(null),
    [error, setError] = useState(""),
    [model, setModel] = useState("mock-abstain"),
    [busy, setBusy] = useState(false),
    [revision, setRevision] = useState(0);
  useEffect(() => {
    let stopped = false,
      timer;
    const poll = async () => {
      try {
        const items = await request("/jobs");
        if (!stopped) {
          setJobs(items);
          setError("");
          timer = setTimeout(
            poll,
            items.some((j) => active(j.status)) ? 350 : 2500,
          );
        }
      } catch (e) {
        if (!stopped) setError(e.message);
      }
    };
    poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [revision]);
  const act = async (path, body) => {
    setBusy(true);
    setError("");
    try {
      const job = await request(path, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      setJobs((old) => [job, ...(old || []).filter((j) => j.id !== job.id)]);
      setRevision((v) => v + 1);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <section className="paper">
      <h2>Local experiments</h2>
      <p>
        Run all 50 museum cases with an offline fixture. Each case includes an
        image and an image-free control.
      </p>
      <div className="actions">
        <label>
          Fixture model
          <select value={model} onChange={(e) => setModel(e.target.value)}>
            <option>mock-abstain</option>
            <option>mock-constant</option>
          </select>
        </label>
        <button
          disabled={busy || jobs?.some((j) => active(j.status))}
          onClick={() => act("/jobs", { model })}
        >
          Start experiment
        </button>
      </div>
      {error && (
        <p role="alert">
          {error}{" "}
          <button onClick={() => setRevision((v) => v + 1)}>
            Refresh jobs
          </button>
        </p>
      )}
      {!jobs && !error ? (
        <p role="status">Loading jobs…</p>
      ) : jobs?.length === 0 ? (
        <p>No local jobs yet.</p>
      ) : null}
      <ul className="job-list">
        {jobs?.map((j) => (
          <li key={j.id}>
            <div>
              <strong>{j.model}</strong>
              <small>Job {j.id.slice(0, 8)}</small>
            </div>
            <div role="status">
              {label(j.status)} · {j.processed ?? "Unknown"} / {j.planned}{" "}
              processed
            </div>
            {active(j.status) ? (
              <button
                disabled={busy || j.status === "cancelling"}
                onClick={() => act(`/jobs/${j.id}/cancel`, {})}
              >
                Cancel job
              </button>
            ) : ["finished", "cancelled"].includes(j.status) ? (
              <button className="outline" onClick={() => inspect(j.id)}>
                Inspect result
              </button>
            ) : null}
          </li>
        ))}
      </ul>
    </section>
  );
}
