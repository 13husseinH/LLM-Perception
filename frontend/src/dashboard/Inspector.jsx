import { useState } from "react";
import { api, base, interval, label, percent, useResource } from "./api";

function CasePair({ runId, sampleId, prompt }) {
  const [raw, setRaw] = useState(false);
  const [overlay, setOverlay] = useState(true);
  const { data, error } = useResource(
    `/runs/${runId}/cases/${sampleId}?raw=${raw}`,
  );
  return (
    <section className="case-pair" aria-label="Condition evidence">
      <div className="section-head">
        <h3>Case {sampleId}</h3>
        <label className="check">
          <input
            type="checkbox"
            checked={raw}
            onChange={(e) => setRaw(e.target.checked)}
          />{" "}
          Show local raw answers
        </label>
      </div>
      <p className="question">{prompt}</p>
      {error ? (
        <p role="alert">{error}</p>
      ) : !data ? (
        <p role="status">Loading evidence…</p>
      ) : (
        <>
          <div className="pair-grid">
            {["original", "image_free"].map((kind) => {
              const row = data.conditions.find((r) => r.condition === kind);
              if (!row) return <p key={kind}>Condition unavailable</p>;
              return (
                <article className="evidence" key={kind}>
                  <h4>{label(kind)}</h4>
                  {kind === "original" && data.image ? (
                    <div className="photo-field">
                      <div className="photo">
                        <img
                          src={base + data.image}
                          alt={`Museum vessel, accession ${data.accession}`}
                        />
                        {overlay && data.box && (
                          <span
                            className="evidence-box"
                            aria-label="Reviewed silhouette bounds"
                            style={{
                              left: `${100 * data.box[0]}%`,
                              top: `${100 * data.box[1]}%`,
                              width: `${100 * (data.box[2] - data.box[0])}%`,
                              height: `${100 * (data.box[3] - data.box[1])}%`,
                            }}
                          />
                        )}
                      </div>
                    </div>
                  ) : (
                    <div className="no-image">
                      <span className="empty-frame" aria-hidden="true">
                        ∅
                      </span>
                      {kind === "original"
                        ? "Photograph unavailable"
                        : "No image supplied"}
                    </div>
                  )}
                  <dl>
                    <div>
                      <dt>Expected</dt>
                      <dd>{row.expected}</dd>
                    </div>
                    <div>
                      <dt>Outcome</dt>
                      <dd>{label(row.failure || row.status || row.state)}</dd>
                    </div>
                    <div>
                      <dt>Normalized answer</dt>
                      <dd>
                        {row.answer ??
                          (row.status === "abstention" ? "unknown" : "—")}
                      </dd>
                    </div>
                  </dl>
                  {raw && (
                    <div className="raw">
                      <strong>Raw answer</strong>
                      <pre>
                        {row.raw_text ??
                          (row.state === "responded"
                            ? "Unavailable in the matching local journal."
                            : "No recorded response.")}
                      </pre>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
          {data.box && (
            <label className="check bounds">
              <input
                type="checkbox"
                checked={overlay}
                onChange={(e) => setOverlay(e.target.checked)}
              />{" "}
              Show reviewed silhouette bounds
            </label>
          )}
        </>
      )}
    </section>
  );
}

function Cases({ run }) {
  const [condition, setCondition] = useState("all"),
    [outcome, setOutcome] = useState("all"),
    [chosen, setChosen] = useState("");
  const rows = run.observations;
  const outcomeOf = (r) => r.failure || r.status || r.state;
  const matching = rows.filter(
    (r) =>
      (condition === "all" || condition === r.condition) &&
      (outcome === "all" ||
        outcome === outcomeOf(r) ||
        (outcome === "failures" && r.failure)),
  );
  const ids = [...new Set(matching.map((r) => r.sample_id))].sort();
  const id = ids.includes(chosen) ? chosen : ids[0];
  return (
    <section className="paper">
      <div className="section-head">
        <h2>Case inspector</h2>
        <span>
          {matching.length} / {rows.length} observations
        </span>
      </div>
      <div className="filters">
        <label>
          Condition
          <select
            value={condition}
            onChange={(e) => setCondition(e.target.value)}
          >
            <option value="all">All conditions</option>
            <option value="original">Image</option>
            <option value="image_free">Image-free</option>
          </select>
        </label>
        <label>
          Outcome
          <select value={outcome} onChange={(e) => setOutcome(e.target.value)}>
            <option value="all">All outcomes</option>
            <option value="failures">Operational failures</option>
            {[...new Set(rows.map(outcomeOf))].sort().map((o) => (
              <option key={o} value={o}>
                {label(o)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Museum case
          <select
            value={id || ""}
            disabled={!id}
            onChange={(e) => setChosen(e.target.value)}
          >
            {!id && <option value="">No matching case</option>}
            {ids.map((i) => (
              <option key={i}>{i}</option>
            ))}
          </select>
        </label>
      </div>
      {id ? (
        <CasePair
          key={id}
          runId={run.summary.id}
          sampleId={id}
          prompt={run.prompt}
        />
      ) : (
        <p role="status">No observations match these filters.</p>
      )}
    </section>
  );
}

export function Metrics({ groups }) {
  return (
    <div className="table-wrap">
      <table>
        <caption>Condition metrics</caption>
        <thead>
          <tr>
            <th>Split</th>
            <th>Condition</th>
            <th>Coverage</th>
            <th>Task success¹</th>
            <th>95% interval²</th>
          </tr>
        </thead>
        <tbody>
          {groups.map((g) => (
            <tr key={g.split + g.condition}>
              <td>{label(g.split)}</td>
              <td>{label(g.condition)}</td>
              <td>
                {g.responses} / {g.planned}
              </td>
              <td>
                {g.correct} / {g.responses} · {percent(g.observed_success)}
              </td>
              <td>{interval(g.metrics[1])}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="footnote">
        ¹ Correct answers on image cases or abstentions on controls, over
        observed responses. ² Source-artwork bootstrap interval for task
        success.
      </p>
    </div>
  );
}

export default function Inspector({ id }) {
  const { data: run, error } = useResource("/runs/" + id);
  if (error) return <p role="alert">{error}</p>;
  if (!run) return <p role="status">Loading run…</p>;
  const s = run.summary,
    counts = s.outcomes,
    failures = s.failures;
  return (
    <>
      <div className="run-head">
        <div>
          <div className="run-kicker">
            {label(s.provider)} <span> / </span> {s.dataset}
          </div>
          <h2>{s.model}</h2>
        </div>
        <span className="status-tag">{label(s.status)}</span>
      </div>
      <div className="stat-grid">
        {[
          ["Responses", s.responses, s.planned],
          ["Parser-invalid", counts.invalid || 0, s.responses],
          ["Abstentions", counts.abstention || 0, s.responses],
          ["Operational failures", failures, s.planned],
        ].map(([k, n, d]) => (
          <div key={k}>
            <span>{k}</span>
            <strong>
              {n}
              <small> / {d}</small>
            </strong>
          </div>
        ))}
      </div>
      <Cases key={id} run={run} />
      <section className="paper">
        <h2>Run metrics</h2>
        <ul className="outcomes" aria-label="Outcome counts">
          {Object.entries(counts).map(([name, count]) => (
            <li key={name}>
              {label(name)} <b>{count}</b>
            </li>
          ))}
        </ul>
        <Metrics groups={run.groups} />
        <p>{run.limitations}</p>
      </section>
      <section className="paper">
        <h2>Report &amp; export</h2>
        <p className="versions">
          {run.schema} · {run.metric} · {run.parser} · Replicate {run.replicate}
        </p>
        <p>
          Downloads include normalized evidence. Raw response text stays in the
          local journal.
        </p>
        <div className="actions">
          {["json", "csv", "html"].map((format) => (
            <a
              className="outline"
              key={format}
              href={`${api}/runs/${id}/export?format=${format}`}
              download
            >
              Download {format.toUpperCase()}
            </a>
          ))}
        </div>
      </section>
    </>
  );
}
