import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import Dashboard from "./Dashboard";
import Inspector from "./Inspector";
import Jobs from "./Jobs";
import { interval, percent, request } from "./api";
import saved from "../../../docs/assets/m5/groq/report.json";

afterEach(() => vi.unstubAllGlobals());
const ok = (data) => ({ ok: true, json: async () => data });
it("exposes loading, empty and recoverable error states", async () => {
  let reply;
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockImplementationOnce(
        () =>
          new Promise((resolve) => {
            reply = resolve;
          }),
      )
      .mockResolvedValue(ok({ runs: [], errors: [] })),
  );
  render(<Dashboard />);
  expect(screen.getByRole("status")).toHaveTextContent("Loading saved runs");
  reply({
    ok: false,
    json: async () => ({ detail: "Local archive unavailable" }),
  });
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Local archive unavailable",
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Refresh saved runs" }),
  );
  expect(await screen.findByText("No saved runs.")).toBeVisible();
});

it("navigates the archive, checks eligible pairs and explains an incompatible selection", async () => {
  const user = userEvent.setup();
  const runs = ["gemini", "groq"].map((id) => ({
    id,
    model: id + "-model",
    provider: id,
    status: "finished",
    responses: 81,
    planned: 100,
    outcomes: { rate_limit: 19 },
    failures: 19,
  }));
  const config = {
    profile: { model: "saved model", reasoning_effort: "none" },
    groups: saved.groups,
  };
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url) => {
      if (url.endsWith("/runs"))
        return ok({
          runs,
          errors: [{ id: "damaged", message: "Invalid snapshot" }],
        });
      if (url.includes("first=groq&second=groq"))
        return {
          ok: false,
          json: async () => ({ detail: "Choose distinct runs" }),
        };
      if (url.includes("/compare?"))
        return ok({
          configurations: [config, config],
          paired: [
            {
              split: "held_out",
              condition: "original",
              first_minus_second: {
                denominator: 24,
                candidates: 40,
                value: -0.125,
                ci95: [-0.2, 0],
              },
            },
            {
              split: "development",
              condition: "image_free",
              first_minus_second: {
                denominator: 0,
                candidates: 10,
                value: null,
                ci95: null,
                ci_unavailable_reason: "No pairs",
              },
            },
          ],
        });
      const summary = runs.find((r) => url.endsWith("/" + r.id));
      return ok({ summary, observations: [], groups: saved.groups });
    }),
  );
  render(<Dashboard />);
  expect(await screen.findByText(/Invalid snapshot/)).toBeVisible();
  await user.click(screen.getByRole("button", { name: /Groq.*groq-model/i }));
  await screen.findByRole("heading", { name: "groq-model" });
  await user.click(screen.getByRole("button", { name: "Compare" }));
  expect(await screen.findByText("-12.5 pp")).toBeVisible();
  expect(screen.getByText("No pairs")).toBeVisible();
  expect(
    screen.getByRole("link", { name: "Export comparison CSV" }),
  ).toHaveAttribute(
    "href",
    expect.stringContaining("first=groq&second=gemini"),
  );
  await user.selectOptions(screen.getByLabelText("Second run"), "groq");
  await screen.findByText(/Comparison unavailable.*distinct/);
  expect(screen.queryByText("-12.5 pp")).toBeNull();
  await user.selectOptions(screen.getByLabelText("First run"), "");
  expect(screen.getByText("Choose two saved runs.")).toBeVisible();
});

it("polls local jobs, cancels a running job and opens its partial result", async () => {
  const user = userEvent.setup();
  const run = {
    id: "partial-run",
    model: "mock-constant",
    planned: 100,
    processed: 3,
    status: "cancelled",
    outcomes: { pending: 97, answer: 3 },
  };
  let jobs = [],
    status = "running";
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url, opts) => {
      if (url.endsWith("/runs")) return ok({ runs: [run], errors: [] });
      if (url.endsWith("/runs/partial-run"))
        return ok({ summary: run, observations: [], groups: [] });
      if (opts?.method === "POST") {
        if (url.endsWith("/cancel")) status = "cancelled";
        else expect(JSON.parse(opts.body)).toEqual({ model: "mock-constant" });
        jobs = [{ ...run, status }];
        return ok(jobs[0]);
      }
      return ok(jobs);
    }),
  );
  render(<Dashboard />);
  await user.click(screen.getByRole("button", { name: /Run experiment/ }));
  await screen.findByText("No local jobs yet.");
  await user.selectOptions(
    screen.getByLabelText("Fixture model"),
    "mock-constant",
  );
  await user.click(screen.getByRole("button", { name: "Start experiment" }));
  await screen.findByText(/running.*3 \/ 100 processed/i);
  expect(
    screen.getByRole("button", { name: "Start experiment" }),
  ).toBeDisabled();
  await user.click(screen.getByRole("button", { name: "Cancel job" }));
  await screen.findByText(/cancelled.*3 \/ 100 processed/i);
  await user.click(screen.getByRole("button", { name: "Inspect result" }));
  expect(
    await screen.findByText("cancelled", { selector: ".status-tag" }),
  ).toBeVisible();
});

it("recovers failed job polling and reports rejected starts", async () => {
  const user = userEvent.setup();
  let available = false;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (_url, opts) => {
      if (opts?.method === "POST")
        return { ok: false, json: async () => ({ detail: "Storage full" }) };
      if (!available) throw new Error("Offline");
      return ok([
        {
          id: "abc",
          model: "mock-abstain",
          status: "interrupted",
          processed: null,
          planned: 100,
        },
      ]);
    }),
  );
  render(<Jobs inspect={vi.fn()} />);
  await screen.findByText("Offline");
  available = true;
  await user.click(screen.getByRole("button", { name: "Refresh jobs" }));
  await screen.findByText(/interrupted.*Unknown \/ 100/);
  expect(screen.queryByText("Inspect result")).toBeNull();
  await user.click(screen.getByRole("button", { name: "Start experiment" }));
  await screen.findByText("Storage full");
});

it("handles a non-JSON API failure and estimates without intervals", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => ({
      ok: false,
      json: async () => {
        throw new SyntaxError();
      },
    })),
  );
  await expect(request("/runs")).rejects.toThrow(
    "The local API could not complete",
  );
  expect(percent(null)).toBe("Unavailable");
  expect(interval({})).toBe("Unavailable");
});
it("shows both conditions, empty filter results and raw text as inert text", async () => {
  const user = userEvent.setup();
  const common = {
    sample_id: "17",
    split: "held_out",
    state: "responded",
    answer: null,
    failure: null,
  };
  const observations = [
    {
      ...common,
      id: "a",
      condition: "original",
      status: "invalid",
      expected: "yes",
    },
    {
      ...common,
      id: "b",
      condition: "image_free",
      status: "abstention",
      expected: "unknown",
    },
  ];
  const run = {
    summary: {
      id: "test",
      model: "fixture",
      dataset: "museum",
      status: "finished",
      planned: 2,
      responses: 2,
      failures: 0,
      outcomes: { invalid: 1, abstention: 1 },
    },
    observations,
    groups: [],
    prompt: "Is it tall?",
    schema: "report-1.0",
    metric: "rates-1.0",
    parser: "bounded-1.0",
    replicate: 0,
  };
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url) =>
      ok(
        url.includes("/cases/")
          ? {
              conditions: observations.map((r) => ({
                ...r,
                raw_text: url.endsWith("true") ? "<b>untrusted</b>" : null,
              })),
              image: null,
              box: null,
            }
          : run,
      ),
    ),
  );
  render(<Inspector id="test" />);
  await screen.findByText("No image supplied");
  await user.click(screen.getByLabelText("Show local raw answers"));
  expect((await screen.findAllByText("<b>untrusted</b>"))[0].tagName).toBe(
    "PRE",
  );
  await user.selectOptions(
    screen.getByLabelText("Outcome", { selector: "select" }),
    "failures",
  );
  expect(screen.getByRole("status")).toHaveTextContent("No observations match");
  expect(
    within(screen.getByRole("list", { name: "Outcome counts" })).getByText(
      "Parser-invalid",
    ),
  ).toBeVisible();
});
