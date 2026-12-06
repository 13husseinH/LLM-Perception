import { useEffect, useState } from "react";

export const base = (import.meta.env.VITE_API_BASE_URL || "").replace(
  /\/$/,
  "",
);
export const api = base + "/api/v1";

export async function request(path, options) {
  const response = await fetch(api + path, options);
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(
      typeof error.detail === "string"
        ? error.detail
        : "The local API could not complete the request.",
    );
  }
  return response.json();
}

export function useResource(path, revision = 0) {
  const [result, setResult] = useState(null);
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    request(path, { signal: controller.signal }).then(
      (data) => {
        if (!controller.signal.aborted) setResult({ path, revision, data });
      },
      (error) => {
        if (!controller.signal.aborted)
          setResult({ path, revision, error: error.message });
      },
    );
    return () => controller.abort();
  }, [path, revision]);
  return result?.path === path && result?.revision === revision ? result : {};
}

export const label = (value) =>
  ({
    original: "Image",
    image_free: "Image-free",
    held_out: "Held out",
    development: "Development",
    invalid: "Parser-invalid",
    rate_limit: "Rate limit",
    abstention: "Abstention",
    answer: "Answer",
    truncated: "Truncated",
    finished: "Finished",
    mock: "Local fixture",
    gemini: "Gemini",
    groq: "Groq",
  })[value] || String(value ?? "Unavailable").replaceAll("_", " ");
export const percent = (number) =>
  number == null
    ? "Unavailable"
    : new Intl.NumberFormat("en", {
        style: "percent",
        maximumFractionDigits: 1,
      }).format(number);
export const interval = (metric) =>
  metric.ci95
    ? metric.ci95.map(percent).join(" to ")
    : metric.ci_unavailable_reason || "Unavailable";
