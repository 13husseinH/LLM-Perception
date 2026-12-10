"""Build the README banner and test-design figure as standalone SVG files.

  python scripts/build_figures.py

The figure embeds one frozen photograph from the museum benchmark and quotes the prompt that the
benchmark sends, so the picture can't drift from the code. The expected answers come from the
manifest. No model output is shown. The dashboard screenshot is captured separately, by
``frontend/e2e/screenshot.spec.js``.
"""

import base64
from html import escape
from pathlib import Path
from textwrap import wrap

from xai_vision.benchmark import benchmark_prompt, load_benchmark

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "benchmarks/cma-vessel-v1/manifest.json"
SAMPLE = "90174"  # development split

GREEN, CREAM, TAN = "#213d38", "#f6f5ef", "#d8a272"
INK, MUTED, LINE = "#18342e", "#505f56", "#c9cec2"
SERIF, SANS = "Georgia, 'Times New Roman', serif", "Arial, Helvetica, sans-serif"


def text(x: int, y: int, value: str, size: int, fill: str = INK, **attributes: str) -> str:
    attributes = {"font_family": SANS} | attributes
    extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attributes.items())
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}"{extra}>{escape(value)}</text>'


def svg(width: int, height: int, title: str, description: str, body: list[str]) -> str:
    head = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">'
    )
    labels = [f'<title id="title">{escape(title)}</title>']
    labels.append(f'<desc id="desc">{escape(description)}</desc>')
    return "\n  ".join([head, *labels, *body]) + "\n</svg>\n"


def banner() -> str:
    tagline = "Does a vision model use the image?"
    return svg(
        1200,
        220,
        "XAI-Vision",
        tagline,
        [
            f'<rect width="1200" height="220" fill="{GREEN}"/>',
            f'<text x="64" y="118" font-family="{SERIF}" font-size="68" font-weight="700" '
            f'letter-spacing="-2" fill="#ffffff">XAI<tspan fill="{TAN}">-Vision</tspan></text>',
            text(66, 166, tagline, 26, "#dfe5dc"),
        ],
    )


def arrow(x: int, y1: int, y2: int) -> str:
    return (
        f'<path d="M{x} {y1}V{y2}M{x - 5} {y2 - 6}L{x} {y2}L{x + 5} {y2 - 6}" '
        f'fill="none" stroke="{MUTED}" stroke-width="1.5"/>'
    )


def test_design() -> str:
    manifest = load_benchmark(MANIFEST)[0]
    sample = next(s for s in manifest.samples if s.id == SAMPLE)
    photo = base64.b64encode((MANIFEST.parent / sample.view).read_bytes()).decode()
    prompt = wrap(benchmark_prompt(manifest, "answer-first-1.0"), 110)
    center = {"text_anchor": "middle"}
    body = [f'<rect width="960" height="620" fill="{CREAM}"/>']
    columns = (
        (250, "Image request", sample.expected, "Only the correct answer counts as a success."),
        (
            710,
            "Image-free control",
            manifest.image_free_expected,
            "Only an abstention counts as a success.",
        ),
    )
    for x, heading, expected, rule in columns:
        body += [
            text(x, 52, heading, 22, font_family=SERIF, **center),
            arrow(x, 306, 336),
            arrow(x, 456, 486),
            text(x, 520, "Expected answer", 14, MUTED, **center),
            text(x, 556, expected, 30, font_family=SERIF, font_weight="700", **center),
            text(x, 588, rule, 14, MUTED, **center),
        ]
    body += [
        f'<rect x="139" y="75" width="222" height="222" fill="#ffffff" stroke="{LINE}"/>',
        f'<image x="140" y="76" width="220" height="220" href="data:image/png;base64,{photo}"/>',
        f'<rect x="600" y="76" width="220" height="220" fill="none" stroke="{MUTED}" '
        'stroke-dasharray="6 5"/>',
        text(710, 191, "No image sent", 16, MUTED, **center),
        f'<rect x="60" y="346" width="840" height="100" fill="#ffffff" stroke="{LINE}"/>',
        text(84, 374, "Same prompt in both requests", 14, MUTED),
    ]
    body += [text(84, 396 + 19 * i, line, 15) for i, line in enumerate(prompt)]
    return svg(
        960,
        620,
        "How each museum photograph is tested",
        "The same prompt is sent once with the photograph and once without it. With the "
        f"photograph the expected answer is {sample.expected}. Without it the expected answer "
        f"is {manifest.image_free_expected}.",
        body,
    )


def main() -> None:
    for name, content in (("banner", banner()), ("test-design", test_design())):
        (ROOT / "docs/assets" / f"{name}.svg").write_bytes(content.encode("utf-8"))


if __name__ == "__main__":
    main()
