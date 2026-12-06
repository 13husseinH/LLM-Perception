import { useState } from "react";
import { api, interval, label, useResource } from "./api";
import { Metrics } from "./Inspector";

export default function Comparison({ runs, initial }) {
  const [left, setLeft] = useState(initial),
    [right, setRight] = useState(runs.find((r) => r.id !== initial)?.id || "");
  const { data, error } = useResource(
    left && right
      ? `/compare?first=${encodeURIComponent(left)}&second=${encodeURIComponent(right)}`
      : null,
  );
  return (
    <section className="paper comparison">
      <h2>Compare runs</h2>
      <div className="filters">
        {[
          [left, setLeft, "First run"],
          [right, setRight, "Second run"],
        ].map(([id, change, title]) => (
          <label key={title}>
            {title}
            <select value={id} onChange={(e) => change(e.target.value)}>
              <option value="">Choose a run</option>
              {runs.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.model} · {r.id.slice(0, 8)}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
      {error ? (
        <p role="alert" className="notice">
          Comparison unavailable. {error}
        </p>
      ) : !right || !left ? (
        <p>Choose two saved runs.</p>
      ) : !data ? (
        <p role="status">Checking compatibility…</p>
      ) : (
        <>
          <h3>Paired success difference</h3>
          <p>
            First run minus second run, on cases where both returned a response.
          </p>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Split</th>
                  <th>Condition</th>
                  <th>Eligible pairs</th>
                  <th>Difference</th>
                  <th>95% interval</th>
                </tr>
              </thead>
              <tbody>
                {data.paired.map(
                  ({ split, condition, first_minus_second: m }) => (
                    <tr key={split + condition}>
                      <td>{label(split)}</td>
                      <td>{label(condition)}</td>
                      <td>
                        {m.denominator} / {m.candidates}
                      </td>
                      <td>
                        {m.value == null
                          ? "Unavailable"
                          : `${Number((m.value * 100).toFixed(1))} pp`}
                      </td>
                      <td>{interval(m)}</td>
                    </tr>
                  ),
                )}
              </tbody>
            </table>
          </div>
          {data.configurations.map(({ profile, groups }, i) => (
            <section key={i}>
              <h3>
                {i === 0 ? "First" : "Second"} · {profile.model}
              </h3>
              <p>
                Thinking setting: {profile.reasoning_effort ?? "Unavailable"}
              </p>
              <Metrics groups={groups} />
            </section>
          ))}
          <div className="actions">
            {["json", "csv", "html"].map((format) => (
              <a
                className="outline"
                key={format}
                download
                href={`${api}/compare/export?first=${encodeURIComponent(left)}&second=${encodeURIComponent(right)}&format=${format}`}
              >
                Export comparison {format.toUpperCase()}
              </a>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
