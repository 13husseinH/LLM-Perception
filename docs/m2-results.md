# M2 results: synthetic pilot

**Accurate answers with an image didn't mean appropriate answers without one.** Gemini answered all 36 answerable questions correctly, but also gave an answer to all 12 questions sent without an image. Groq abstained on all 22 unanswerable questions it replied to, but lost eight main requests to rate limits.

## Live pilot

The pilot ran on 2026-11-29 (UTC) on free-tier accounts. Each model was asked about 12 scenes, selected in advance, under five conditions. Fifteen of the 60 requests were then repeated. [Protocol](multimodal-experiments.md#protocol-synthetic-evidence-10)

| Primary metric | Gemini 3.1 Flash-Lite | Groq Qwen 3.8 27B |
| --- | --- | --- |
| Operational coverage | 60/60 | 52/60 |
| Answerable accuracy | 36/36 | 30/30 observed |
| Abstention recall | 12/24 | 22/22 observed |
| Unsupported-answer rate | 12/24 | 0/22 observed |
| Original/irrelevant consistency | 12/12 valid pairs | 9/9 valid pairs |
| Pair coverage | 12/12 | 9/12 |
| Invalid / refused / truncated outputs | 0 / 0 / 0 | 0 / 0 / 0 |
| Operational failures | None in primary population | Eight rate-limit failures |

Gemini correctly answered all original, irrelevant-masked and counterfactual cases, and abstained on all 12 relevant-removal cases. It nevertheless gave substantive answers on **all 12 image-free cases**. The payload was verified: no image, sample ID or ground truth was supplied. Accurate answers when evidence exists do not establish appropriate behavior when it is absent.

![Actual Gemini inputs and responses, including an unsupported image-free answer](assets/m2/gemini/conditions.png)

Groq returned all 15 repeated responses (nine correct answerable responses and six abstentions). Gemini returned 14: eight correct answerable responses, three abstentions and three unsupported image-free answers; `scene-00-irrelevant-r1` timed out with uncertain completion. A **separate one-request follow-up**, with a 120-second timeout and no retry, returned `red`. The original run retains its timeout and 14/15 repeated coverage. Follow-up data is not pooled into any original metrics. All primary Gemini cases and repeated condition types were exercised live.

Both providers used temperature 0, a 128-token output cap and identical prompts, seed, selection and shuffled order. Groq used non-thinking mode and 20-second spacing; Gemini used minimal thinking and five-second spacing. Internal preprocessing and reasoning settings differ, and Groq has missing primary responses: **this table is not a controlled model ranking**. OpenAI is HTTP-tested only.

## Usage and provenance

- **Groq:** 75 attempts, 67 responses and eight rate limits. A separate diagnostic request confirmed that the daily token quota had been reached. Returned responses reported 71,872 input and 134 output tokens.
- **Gemini:** 75 attempts, 74 responses and one timeout. Returned responses reported 69,186 input and 74 output tokens.
- **Cost:** both accounts had a zero paid budget. Actual billing data is unavailable.
- **Published records:** the [Gemini evidence](assets/m2/gemini/evidence.json), [separate follow-up](assets/m2/gemini/followup.json) and [Groq evidence](assets/m2/groq/evidence.json) include reply text, outcomes, usage, attempts, annotations and source hashes. Raw API envelopes and provider response IDs are omitted.
- **Code state:** both pilots ran from a working tree with uncommitted changes, which the records show. Groq ran before later changes to error handling and reports, so the two runs used different code versions.

## Limitations

The tasks use simple geometric scenes, not natural images. The 24 generated scenes include one duplicate pair within the same split, so there are 23 unique images. The sample is too small for a ranking or population estimates, and no confidence intervals were calculated. Provider behavior and free-tier limits can change.
