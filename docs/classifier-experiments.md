# Test an image classifier

This guide masks regions of an image and measures how the predicted class's probability changes.

## Run

```text
uv sync --locked --group dev --extra classifiers
uv run --locked --extra classifiers python -m xai_vision.cli generate --output data/demo
uv run --locked --extra classifiers python -m xai_vision.cli run --config examples/classifier.json
```

The first run downloads ResNet18 weights. For a test model with no download, use `examples/mock.json`. Each run needs a new output folder.

To use the web page instead, start the backend:

```text
uv run --locked --extra classifiers uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Then [start the frontend](dashboard.md#start) and open <http://localhost:5173>.

## How it works

1. The image is rotated according to its EXIF data, converted to RGB, then resized and cropped for the model.
2. The model classifies the original. Its top class becomes the target.
3. Regions from a grid, the corners, the borders and the center are masked one at a time.
4. Each result records the target's probability, the signed change and whether the top class changed.

A positive change means that masking lowered the target's probability. Masks can be a constant color, the image mean or seeded noise.

## Output

| File | Contents |
| --- | --- |
| `run.json` | Status, settings and software versions |
| `<sample>/evaluation.json` | Full results |
| `<sample>/regions.csv` | One row per region |
| `<sample>/heatmap.png`, `boxes.png` | Pictures of the results |
| `<sample>/conditions/` | The masked images |

Use `signed_delta` from the web API. The older `importance` field drops negative changes.

## Recorded example

![A generated scene beside region maps for the test model and ResNet18](assets/demo/comparison.png)

Both models saw the same generated scene, with 18 masked regions.

| Model | Predicted class | Probability | Range of changes |
| --- | --- | ---: | --- |
| `mock-left-red` test model | other | 0.577 | −0.133 to 0 |
| ResNet18 `IMAGENET1K_V1` | nematode | 0.114 | −0.165 to +0.110 |

The test model looks for red on the left. It predicted "other", so hiding the red raised that class's probability. ResNet18's label is wrong for this abstract scene: a model can respond to masks without being accurate.

[Data for this example](assets/demo/)
