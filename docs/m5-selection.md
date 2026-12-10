# Museum benchmark selection protocol

**Pre-registered on 2026-12-06,** before any photograph was selected or any model was run. The rules below are unchanged from the [registered text](https://github.com/13husseinH/XAI-Vision/blob/1a86ffc/docs/m5-selection.md). [Benchmark guide](museum-benchmark.md) · [M5 results](m5-results.md)

The task evaluates visible shape in collection photographs. It does not measure knowledge of an object's physical dimensions.

## Source and rights

Use the Cleveland Museum of Art Open Access API. The museum releases its collection metadata under CC0 and designates individual open-access images. Admit only a record with `share_license_status` equal to `CC0` and its own web JPEG on the museum's open-access CDN. Record the artwork ID, accession, object page, exact source URL, rights designation, and SHA-256 of the original bytes plus the model view. Exclude conflicting rights statements. The API returned 718 matches for the query below when access was checked on 2026-12-06. [Museum API](https://www.clevelandart.org/open-access-api) · [Terms](https://www.clevelandart.org/terms-and-conditions)

## Frozen selection and review

1. Retrieve the query `q=vessel&cc0=1&has_image=1` and sort distinct records by the hex SHA-256 of UTF-8 `cma-vessel-v1/<numeric artwork ID>`, ascending. Preserve the candidate order for audit. Never rank on model output.
2. Inspect the photograph in the model view. Require one complete, recognizable freestanding vessel on a plain background, including the visible lid and handles. Exclude fragments, multi-object or composite views, vessels on separate stands, appreciable cropping, and ambiguous boundaries. Exclude a second record for an already selected object or duplicate view.
3. Ask the same question on every photograph: “In this image, is the vessel taller than it is wide? Include its visible lid and handles.” Use the height and width of the visible silhouette aligned with the image axes. Accept clearly tall or wide examples only, with the larger dimension at least 1.25 times the smaller. Record a reviewer-estimated bounding box in normalized model-view coordinates as evidence. Exclude borderline images.
4. Take the first 25 qualifying tall and first 25 qualifying wide vessels. Within each answer class assign the first five to development and the remaining 20 to held-out evaluation. Keep every condition and replicate of an object in the same split.
5. Preserve aspect ratio, apply EXIF orientation, convert to RGB, fit inside 256 by 256 pixels using Lanczos resampling, and center on white. The original condition expects yes or no. The image-free condition uses the identical question and expects unknown. Supply no title, filename, dimensions, annotation, rights field or condition label to the model. Preserve original bytes locally and freeze the exact model views and manifest before inference.

Report coverage, answerable accuracy and image-free abstention separately by configuration and split, including all planned requests and failure counts. These selected, clear silhouettes support a narrow shape task. They cannot establish performance on ambiguous objects or natural scenes.
