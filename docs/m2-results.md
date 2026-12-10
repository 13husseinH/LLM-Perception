# M2 results: synthetic pilot

**Gemini answered every answerable question correctly, but also answered every question sent without an image.** Groq abstained on every unanswerable question it replied to.

The pilot ran on 2026-11-29 with 12 synthetic scenes, five [conditions](multimodal-experiments.md#scenes) and 15 repeated requests per model.

| Main requests | Gemini 3.1 Flash-Lite | Groq Qwen 3.8 27B |
| --- | --- | --- |
| Replies / planned | 60/60 | 52/60 |
| Correct / answerable replies | 36/36 | 30/30 |
| Abstained / unanswerable replies | 12/24 | 22/22 |
| Answered / unanswerable replies | 12/24 | 0/22 |
| Same answer with an unrelated mask | 12/12 pairs | 9/9 pairs |
| Failures | 0 | 8 rate limits |

Gemini abstained on all 12 questions where a mask hid the evidence. Its 12 unsupported answers were all on questions with no image.

![Gemini's inputs and replies, including an unsupported answer without an image](assets/m2/gemini/conditions.png)

**Repeated requests:** Groq returned 15 of 15, with nine correct answers and six abstentions. Gemini returned 14 of 15, with eight correct answers, three abstentions and three unsupported answers. One Gemini request timed out. A separate retry was answered, and is not included in these figures.

## Limitations

- The scenes are simple shapes, not photographs.
- The sample is too small to rank the models.
- The models used different thinking settings and request spacing.
- The two runs used different versions of the code, both with uncommitted changes.

## Data

[Gemini](assets/m2/gemini/evidence.json) · [Gemini retry](assets/m2/gemini/followup.json) · [Groq](assets/m2/groq/evidence.json)
