import { useEffect, useMemo, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

function App() {
  const [models, setModels] = useState([]);
  const [selectedModel, setSelectedModel] = useState("resnet18");
  const [gridSize, setGridSize] = useState(3);
  const [topk, setTopk] = useState(5);
  const [fillMode, setFillMode] = useState("constant");
  const [constantValue, setConstantValue] = useState(0);
  const [noiseStd, setNoiseStd] = useState(0.15);
  const [seed, setSeed] = useState(0);
  const [imageFile, setImageFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [results, setResults] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [viewMode, setViewMode] = useState("heatmap");
  const [regionFilter, setRegionFilter] = useState("top");

  useEffect(() => {
    fetch(`${API_BASE}/models`)
      .then((response) => {
        if (!response.ok) throw new Error("Could not load models.");
        return response.json();
      })
      .then((data) => {
        setModels(data.models || []);
        if (data.models?.length) {
          setSelectedModel(data.models[0]);
        }
      })
      .catch(() => {
        setError(
          "Could not load available models. Make sure the FastAPI backend is running.",
        );
      });
  }, []);

  useEffect(() => {
    if (!imageFile) {
      setPreviewUrl("");
      return undefined;
    }

    const objectUrl = URL.createObjectURL(imageFile);
    setPreviewUrl(objectUrl);
    return () => URL.revokeObjectURL(objectUrl);
  }, [imageFile]);

  const visibleRegions = useMemo(() => {
    if (!results) {
      return [];
    }

    return regionFilter === "all" ? results.all_regions : results.top_regions;
  }, [regionFilter, results]);

  const resultImage = useMemo(() => {
    if (!results) {
      return "";
    }

    if (viewMode === "boxes") {
      return results.box_overlay_image;
    }

    if (viewMode === "original") {
      return results.analysis_image;
    }

    return results.heatmap_overlay_image;
  }, [results, viewMode]);

  async function handleSubmit(event) {
    event.preventDefault();
    if (!imageFile) {
      setError("Choose an image first.");
      return;
    }

    setLoading(true);
    setError("");
    setResults(null);

    const formData = new FormData();
    formData.append("image", imageFile);
    formData.append("model_name", selectedModel);
    formData.append("grid_size", String(gridSize));
    formData.append("topk", String(topk));
    formData.append("fill_mode", fillMode);
    formData.append("constant_value", String(constantValue));
    formData.append("noise_std", String(noiseStd));
    formData.append("seed", String(seed));

    try {
      const response = await fetch(`${API_BASE}/analyze`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string" ? data.detail : "Analysis failed.",
        );
      }

      setResults(data);
      setViewMode("heatmap");
      setRegionFilter("top");
    } catch (submitError) {
      setError(submitError.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page-shell">
      <header className="hero">
        <p className="eyebrow">XAI-Vision</p>
        <h1>Inspect how image masking changes model predictions.</h1>
        <p className="hero-copy">
          Upload an image, choose a backbone, and inspect how region masking
          changes confidence for the original prediction.
        </p>
      </header>

      <main className="layout">
        <section className="panel controls">
          <h2>Run Analysis</h2>
          <form onSubmit={handleSubmit}>
            <label>
              Image
              <input
                type="file"
                accept=".png,.jpg,.jpeg"
                onChange={(event) =>
                  setImageFile(event.target.files?.[0] ?? null)
                }
              />
            </label>

            <label>
              Model
              <select
                value={selectedModel}
                onChange={(event) => setSelectedModel(event.target.value)}
              >
                {models.map((model) => (
                  <option key={model} value={model}>
                    {model}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Grid Size
              <input
                type="range"
                min="2"
                max="6"
                value={gridSize}
                onChange={(event) => setGridSize(Number(event.target.value))}
              />
              <span>{gridSize}</span>
            </label>

            <label>
              Top Regions
              <input
                type="range"
                min="1"
                max="10"
                value={topk}
                onChange={(event) => setTopk(Number(event.target.value))}
              />
              <span>{topk}</span>
            </label>

            <label>
              Fill Mode
              <select
                value={fillMode}
                onChange={(event) => setFillMode(event.target.value)}
              >
                <option value="constant">constant</option>
                <option value="mean">mean</option>
                <option value="noise">noise</option>
              </select>
            </label>

            <label>
              Constant Fill
              <input
                type="range"
                min="0"
                max="1"
                step="0.05"
                value={constantValue}
                onChange={(event) =>
                  setConstantValue(Number(event.target.value))
                }
              />
              <span>{constantValue.toFixed(2)}</span>
            </label>

            <label>
              Noise Std
              <input
                type="range"
                min="0.01"
                max="0.5"
                step="0.01"
                value={noiseStd}
                onChange={(event) => setNoiseStd(Number(event.target.value))}
              />
              <span>{noiseStd.toFixed(2)}</span>
            </label>

            <label>
              Noise seed
              <input
                type="number"
                min="0"
                max="4294967295"
                value={seed}
                onChange={(event) => setSeed(Number(event.target.value))}
              />
            </label>

            <button type="submit" disabled={loading}>
              {loading ? "Analyzing..." : "Analyze Image"}
            </button>
          </form>
        </section>

        <section className="panel preview">
          <h2>Input</h2>
          {previewUrl ? (
            <img src={previewUrl} alt="Uploaded preview" />
          ) : (
            <p>No image selected yet.</p>
          )}
        </section>

        <section className="panel results">
          <div className="results-header">
            <h2>Results</h2>
            {results ? (
              <div className="toggle-row">
                <button
                  type="button"
                  className={
                    viewMode === "heatmap" ? "toggle active" : "toggle"
                  }
                  onClick={() => setViewMode("heatmap")}
                >
                  Heatmap
                </button>
                <button
                  type="button"
                  className={viewMode === "boxes" ? "toggle active" : "toggle"}
                  onClick={() => setViewMode("boxes")}
                >
                  Boxes
                </button>
                <button
                  type="button"
                  className={
                    viewMode === "original" ? "toggle active" : "toggle"
                  }
                  onClick={() => setViewMode("original")}
                >
                  Original
                </button>
              </div>
            ) : null}
          </div>

          {error ? (
            <p className="error" role="alert">
              {error}
            </p>
          ) : null}
          {!results ? (
            <p>Run the analysis to see prediction and region importance.</p>
          ) : null}
          {results ? (
            <>
              <div className="metrics metrics-four">
                <div>
                  <span className="metric-label">Prediction</span>
                  <strong>{results.class_name}</strong>
                </div>
                <div>
                  <span className="metric-label">Confidence</span>
                  <strong>{results.confidence.toFixed(4)}</strong>
                </div>
                <div>
                  <span className="metric-label">Largest effect</span>
                  <strong>
                    {results.top_regions.length
                      ? results.top_regions[0].signed_delta.toFixed(4)
                      : "n/a"}
                  </strong>
                </div>
                <div>
                  <span className="metric-label">Mask Count</span>
                  <strong>{results.all_regions.length}</strong>
                </div>
              </div>

              <div className="image-grid">
                <figure>
                  <img
                    src={`data:image/png;base64,${results.analysis_image}`}
                    alt="Analyzed input"
                  />
                  <figcaption>Analyzed View</figcaption>
                </figure>
                <figure>
                  <img
                    src={`data:image/png;base64,${resultImage}`}
                    alt="Importance output"
                  />
                  <figcaption>
                    {viewMode === "heatmap"
                      ? "Heatmap Overlay"
                      : viewMode === "boxes"
                        ? "Box Overlay"
                        : "Original View"}
                  </figcaption>
                </figure>
              </div>

              <div className="regions-toolbar">
                <p className="explain-copy">
                  Signed change is original minus masked probability for the
                  fixed original class. Red means a decrease; blue means an
                  increase. Regions are ranked by absolute effect. The heatmap
                  averages overlapping region effects on a fixed [-1, 1] scale;
                  it is not pixel attribution.
                </p>
                <div className="toggle-row">
                  <button
                    type="button"
                    className={
                      regionFilter === "top" ? "toggle active" : "toggle"
                    }
                    onClick={() => setRegionFilter("top")}
                  >
                    Top only
                  </button>
                  <button
                    type="button"
                    className={
                      regionFilter === "all" ? "toggle active" : "toggle"
                    }
                    onClick={() => setRegionFilter("all")}
                  >
                    All regions
                  </button>
                </div>
              </div>

              <div className="region-list">
                {visibleRegions.map((region) => (
                  <article
                    key={`${region.rank}-${region.label}`}
                    className="region-item region-item-rich"
                  >
                    <div>
                      <strong>
                        #{region.rank} {region.label}
                      </strong>
                      <span>
                        {region.mask_type} | bbox=(y:{region.bbox.y1}-
                        {region.bbox.y2}, x:{region.bbox.x1}-{region.bbox.x2})
                      </span>
                    </div>
                    <div className="region-stats">
                      <strong>{region.signed_delta.toFixed(4)}</strong>
                      <span>
                        {region.original_confidence.toFixed(4)} {"->"}{" "}
                        {region.masked_confidence.toFixed(4)}
                      </span>
                    </div>
                  </article>
                ))}
              </div>
            </>
          ) : null}
        </section>
      </main>
    </div>
  );
}

export default App;
