import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";

const region = (rank) => ({
  rank,
  label: `region-${rank}`,
  mask_type: "grid",
  bbox: { x1: 0, y1: 0, x2: 12, y2: 12 },
  importance: 0.2,
  signed_delta: -0.2,
  original_confidence: 0.8,
  masked_confidence: 0.6,
});
const result = {
  class_name: "fixture",
  confidence: 0.8,
  analysis_image: "original",
  heatmap_overlay_image: "heat",
  box_overlay_image: "boxes",
  top_regions: [region(1)],
  all_regions: [region(1), region(2)],
};
const json = (data, ok = true) => ({ ok, json: async () => data });

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue(json({ models: ["resnet18", "mobilenet_v3_small"] })),
  );
  vi.stubGlobal("URL", {
    createObjectURL: vi.fn(() => "blob:fixture"),
    revokeObjectURL: vi.fn(),
  });
});

async function upload() {
  await screen.findByRole("option", { name: "resnet18" });
  await userEvent.upload(
    screen.getByLabelText("Image"),
    new File(["fixture"], "fixture.png", { type: "image/png" }),
  );
}

describe("classifier workflow", () => {
  it("loads models and requires an image", async () => {
    render(<App />);
    await screen.findByRole("option", { name: "resnet18" });
    await userEvent.click(
      screen.getByRole("button", { name: "Analyze Image" }),
    );
    expect(screen.getByRole("alert")).toHaveTextContent("Choose an image");
    expect(fetch).toHaveBeenCalledTimes(1);
  });

  it.each(["http", "network"])(
    "reports model loading %s errors",
    async (kind) => {
      if (kind === "http") fetch.mockResolvedValue(json({}, false));
      else fetch.mockRejectedValue(new Error("offline"));
      render(<App />);
      expect(await screen.findByRole("alert")).toHaveTextContent(
        "Could not load available models",
      );
    },
  );

  it("submits controls, shows loading, results, views and region filters", async () => {
    const { unmount } = render(<App />);
    await upload();
    fireEvent.change(screen.getByLabelText("Model"), {
      target: { value: "mobilenet_v3_small" },
    });
    fireEvent.change(screen.getByLabelText(/Grid Size/), {
      target: { value: "4" },
    });
    fireEvent.change(screen.getByLabelText(/Top Regions/), {
      target: { value: "2" },
    });
    fireEvent.change(screen.getByLabelText("Fill Mode"), {
      target: { value: "mean" },
    });
    fireEvent.change(screen.getByLabelText(/Constant Fill/), {
      target: { value: "0.2" },
    });
    fireEvent.change(screen.getByLabelText(/Noise Std/), {
      target: { value: "0.3" },
    });
    fireEvent.change(screen.getByLabelText("Noise seed"), {
      target: { value: "42" },
    });
    let resolve;
    fetch.mockReturnValueOnce(
      new Promise((done) => {
        resolve = done;
      }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Analyze Image" }),
    );
    expect(screen.getByRole("button", { name: "Analyzing..." })).toBeDisabled();
    const body = fetch.mock.calls[1][1].body;
    expect(body.get("model_name")).toBe("mobilenet_v3_small");
    expect(body.get("grid_size")).toBe("4");
    expect(body.get("fill_mode")).toBe("mean");
    expect(body.get("seed")).toBe("42");
    resolve(json(result));
    expect(await screen.findByText("fixture")).toBeInTheDocument();
    expect(screen.getAllByText("-0.2000").length).toBeGreaterThan(0);
    expect(screen.getByAltText("Importance output")).toHaveAttribute(
      "src",
      "data:image/png;base64,heat",
    );
    await userEvent.click(screen.getByRole("button", { name: "Boxes" }));
    expect(screen.getByAltText("Importance output")).toHaveAttribute(
      "src",
      "data:image/png;base64,boxes",
    );
    await userEvent.click(screen.getByRole("button", { name: "Original" }));
    expect(screen.getByAltText("Importance output")).toHaveAttribute(
      "src",
      "data:image/png;base64,original",
    );
    await userEvent.click(screen.getByRole("button", { name: "Heatmap" }));
    await userEvent.click(screen.getByRole("button", { name: "All regions" }));
    expect(screen.getByText("#2 region-2")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Top only" }));
    expect(screen.queryByText("#2 region-2")).not.toBeInTheDocument();
    unmount();
    expect(URL.revokeObjectURL).toHaveBeenCalledWith("blob:fixture");
  });

  it.each(["safe detail", [{ msg: "invalid" }]])(
    "reports analysis errors and restores button",
    async (detail) => {
      render(<App />);
      await upload();
      fetch.mockResolvedValueOnce(json({ detail }, false));
      await userEvent.click(
        screen.getByRole("button", { name: "Analyze Image" }),
      );
      expect(await screen.findByRole("alert")).toHaveTextContent(
        typeof detail === "string" ? detail : "Analysis failed.",
      );
      expect(
        screen.getByRole("button", { name: "Analyze Image" }),
      ).toBeEnabled();
    },
  );

  it("handles empty results and clearing an upload", async () => {
    render(<App />);
    await upload();
    fetch.mockResolvedValueOnce(
      json({ ...result, top_regions: [], all_regions: [] }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Analyze Image" }),
    );
    expect(await screen.findByText("n/a")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Image"), { target: { files: [] } });
    await waitFor(() =>
      expect(screen.queryByAltText("Uploaded preview")).not.toBeInTheDocument(),
    );
  });
});
