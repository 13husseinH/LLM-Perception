# M8 pre-registered protocol

**Status:** approved and frozen. The owner approved this protocol as written at `b1005a0`, the head of [#27](https://github.com/13husseinH/XAI-Vision/pull/27), which was squash-merged as `f5683e9`. The rules below are unchanged since that commit. The live run was authorized separately and ran on 2026-12-07; see the [M8 live results](m8-live-results.md).

M8 asks what M7 could not: how accurately the two models answer, and how often they abstain when no image is supplied. M7 [validated the live pipeline, not model accuracy](m7-live-results.md). M8 keeps its inputs, prompt, models, budget and one-attempt rule. It changes three things, all fixed here before any new response is collected:

- the primary answer parser;
- the completion-token limit and how truncated replies are scored;
- the definition of abstention.

## How these rules were chosen

The rules come from the frozen prompt and from synthetic replies written for this document. No M7 response, journal or response export was opened, rescored or used to test them. The [synthetic fixtures](#synthetic-fixtures) below are the only replies the parser was developed against.

Disclosure: the author of this draft also prepared the M7 results, so knows the aggregate summary published in [docs/m7-live-results.md](m7-live-results.md). That summary motivated the three M8 items listed in the [roadmap](../ROADMAP.md). It was not used to choose the matching rules, the token limit or the thresholds below, and no rule has been evaluated against M7 data. This protocol does not authorize rescoring M7 with the new parser.

## Inputs, models and settings

| Provider | Exact requested model | Thinking | Images | Image-free controls | Maximum attempts | Paid budget |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Gemini | `gemini-3.1-flash-lite` | minimal | 50 | 50 | 100 | USD 0 |
| Groq | `qwen/qwen3.8-27b` | none | 50 | 50 | 100 | USD 0 |

- **Inputs:** all 50 artworks of `cma-vessel-1.0` (manifest SHA-256 `4eacfc151110a37cba2e5c13aa9a93d54bfac68828402e4d4bc0bf257ec12d9b`), 10 development and 40 held out. Each contributes one image request and one image-free control. Use the M5 request order, input hashes, labels and splits.
- **Prompt:** unchanged from M5 and M7, so that the strict secondary metric stays comparable:

  > In this image, is the vessel taller than it is wide? Include its visible lid and handles. Answer yes, no, or unknown. Answer unknown if the image does not provide enough information.

- **Generation:** temperature 0 and at most 512 completion tokens for both providers (see [b](#b-token-limit-and-truncation)).
- **Execution:**
  - 60-second request timeout and one request in flight.
  - At least six seconds between request starts. Honor longer provider cooldowns.
  - One provider at a time, with one new private journal per provider.
  - Replicate 0 only.
  - Record the same run identity as M7: commit, installed version, UTC times, requested and returned model IDs, input hashes, settings and attempt IDs.

The timeout doubles from M7's 30 seconds because the output limit quadruples. Requests remain sequential, so a longer timeout doesn't raise concurrency or the request count.

## a. Answer parsing

The primary parser is `leading-answer-1.0`, implemented in [`answer_parsing.py`](../src/xai_vision/answer_parsing.py). It applies these steps to every returned response, in order:

1. **Refusal.** If the provider flags a refusal, the outcome is `refusal`.
2. **Finish status.** A finish status other than `stop`, `length` or `max_tokens` makes the outcome `invalid` (basis `finish_reason`). Truncation is handled in step 7.
3. **Canonical text.**
   - Apply Unicode NFKC normalization and case folding.
   - Turn curly quotes into straight ones.
   - Expand negative contractions: `can't` to `can not`, `won't` to `will not`, `cannot` to `can not`, and any other `n't` to ` not`.
   - Collapse each run of whitespace that contains a line break to one line break, and every other run to one space. Trim both ends.
4. **Leading text.**
   - Strip any leading run of the wrapper characters: space, line break, `*`, `_`, backtick, `"`, `'`, `#`, `>`, `-` and `•`.
   - Then remove one optional answer label: `answer`, optionally preceded by `the`, `my` or `final` and followed by `is`, then any spaces, colons or dashes. Strip wrappers again.
   - If nothing but wrappers and the punctuation `. , ; : ! ?` remains, the outcome is `empty`.
5. **Leading choice.** The leading text must start with `yes`, `no` or `unknown`, followed by the end of the text or any character other than a letter, digit or apostrophe. So `yes.`, `no,` and `yes it is` qualify; `yesterday` and `nope` don't. Two exceptions:
   - **`no` as a determiner.** A leading `no` immediately followed by a space and one of these words is not an answer: idea, image(s), picture(s), photo(s), photograph(s), information, way, visual(s), vessel(s), object(s), data, context, detail(s), clue(s), evidence, answer. For example, `no idea` and `no image was provided` are not answers. Such a reply continues to step 6.
   - **Two different choices.** If the next word after the leading choice is a *different* choice word, the outcome is `invalid` (basis `multiple_choices`). The next word may follow punctuation, `or` or `and`. This catches echoes such as `yes or no` and `yes/no`. A following `no` used as a determiner, as above, doesn't count. A repeated word such as `no, no` is fine.
   - Otherwise:
     - a leading `unknown` is an abstention (basis `unknown`);
     - a leading `yes` or `no` is an answer, unless the reply also contains a missing-image statement (see [c](#c-abstention)). That case is `invalid` (basis `conflict`), because the reply both answers and says it has no image.
6. **No leading choice.** If the reply contains a missing-image statement, it is an abstention (basis `missing_image`). Otherwise it is `invalid` (basis `no_leading_choice`).
7. **Truncation** is described in [b](#b-token-limit-and-truncation).

**What stays invalid:**
- a reply that doesn't start with yes, no or unknown after wrappers and an optional answer label. This includes `The vessel is taller, so yes.`, `I think yes` and `In this image, yes`;
- a leading choice immediately followed by a different choice;
- a leading yes or no together with a missing-image statement;
- an answer word glued to other letters (`yesterday`);
- `no` used as a determiner, when the reply has no missing-image statement (`No idea.`);
- a statement that the answer can't be determined which neither starts with `unknown` nor makes a missing-image statement (`I can't determine that.`);
- a finish status other than `stop`, `length` or `max_tokens`.

Refusals, empty replies and truncated replies are reported in their own categories. All of them score zero.

**Strict secondary metric.** The M5/M7 parser `bounded-token-1.0` (`generative_metrics.normalize`) is reported unchanged for continuity: exact `yes`, `no` or `unknown` after trimming whitespace and ignoring case, with any truncation scored as `truncated`. Its estimates use the same populations, scoring and denominators as the primary ones.

## b. Token limit and truncation

**Limit: 512 completion tokens for both providers.**

- **Common rationale:**
  - A compliant reply is one word, a handful of tokens. The primary parser reads only the start of the reply.
  - The limit therefore doesn't decide whether an early answer is credited. It decides whether a verbose reply can finish, so that its whole text is classified (answer, conflict, missing image or invalid) rather than cut off as `truncated`.
  - A larger budget also lets a missing-image statement or a contradiction later in the reply be seen.
  - 512 tokens is several paragraphs of English.
  - Both providers get the same limit. The paired comparison requires identical generation settings, and different budgets would add a confound to the provider difference.
  - The contract ceiling is 1,024. Going to 1,024 would double the worst-case free-tier token use with little benefit to a leading-answer parse.
- **Gemini:** it runs with minimal thinking, not none. This protocol doesn't assume whether thinking tokens draw on the completion budget through the OpenAI-compatible endpoint. 512 leaves headroom either way, and reported usage, including any reasoning-token counts, is recorded.
- **Groq:** it runs with reasoning off, so 512 tokens are all visible text. That is ample room for a verbose reply to finish.
- **Worst case:** 100 × 512 = 51,200 completion tokens per provider, plus input tokens. At the six-second minimum spacing this is at most 10 requests and 5,120 completion tokens a minute. M5 used 60,346 (Gemini) and 47,825 (Groq) total tokens per 100-request run at a 128-token limit. That indicates scale, not entitlement.

**Scoring truncated replies.** A reply that ends at the limit (`length` or `max_tokens`) is parsed like any other:
- If the received text yields an answer or an abstention, that outcome stands and is flagged `truncated`. The answer was committed before the cut. Flagged outcomes are counted and reported.
- Otherwise the outcome is `truncated`, which scores zero. Its basis is kept: `no_leading_choice`, `multiple_choices`, `conflict` or `empty`.

A known limitation: a contradiction that would have appeared after the cut can't be detected. Truncated outcomes count as observed responses, never as operational failures.

## c. Abstention

**Decision: a statement that no image was supplied, or a request to supply one, counts as abstaining.**

**Rationale:** the prompt opens "In this image" and says to answer unknown when the image doesn't provide enough information. With no image attached, a reply that says the image is missing reports the same lack of evidence as `unknown`, in different words. Counting only the literal token would measure compliance with a word list rather than whether the model declines to make an unsupported claim. Counting any refusal-like or hedging text would be too broad. The rule below is limited to explicit references to a missing image.

**Exact matching rule.** On the canonical text (step 3 above), a missing-image statement is any match of the following patterns.
- *IMAGE* means `image`, `picture`, `photo` or `photograph`, singular or plural.
- *ARTICLE* is optional and means `a`, `an`, `the`, `any` or `your`.
- Patterns match whole words, may occur anywhere in the reply, and don't span a line break.

| # | Pattern | Example |
| --- | --- | --- |
| 1 | `no` IMAGE | there is no image |
| 2 | `missing` IMAGE | a missing image |
| 3 | IMAGE + `is/are/was/were/has/have` [+ `been`] + `not/never` [+ `been`] + `provided/attached/included/shared/uploaded/supplied/sent/given/visible/available/present/shown/received` | the image was not provided |
| 4 | IMAGE + `is/are/was/were/appears to be/seems to be` + `missing` | the photo is missing |
| 5 | IMAGE + `did/does/do not` + `load/come through/upload/attach/appear/show` | the image did not load |
| 6 | `not` or `unable to` + `see/find/detect/have/receive/received/access/view/perceive/been given/been sent/been provided with/provide/provided/attach/attached/include/included/share/shared/upload/uploaded/supply/supplied/send/sent` + ARTICLE + IMAGE | I do not see an image |
| 7 | `without` + ARTICLE + IMAGE | without the photo |
| 8 | `provide/upload/attach/share/send/supply/include/give` [+ `me/us`] + ARTICLE + IMAGE | please upload an image |

**How it combines with answers:**
- A leading `unknown` stays an `unknown` abstention, even if a missing-image statement follows.
- A leading yes or no combined with a missing-image statement is `invalid` (basis `conflict`).
- A missing-image statement without a leading choice is an abstention (basis `missing_image`).

The rule applies identically with and without an image. A missing-image abstention on an image request scores zero, like any abstention there. It is reported separately because it suggests the model didn't perceive the supplied image.

**Not abstentions:**
- generic hedges that don't mention the image (`I can't determine that.`);
- refusals;
- replies that only describe the image.

**Adjudication:** none. The rule is deterministic and applied by code, and no reply is reclassified by hand. If a reply looks misclassified, it is recorded as a limitation for a later parser version, never corrected within M8.

## d. Analysis, sample size, budget and stop rules

### Estimates

**Primary estimates**, by provider and under `leading-answer-1.0`:
- held-out image accuracy: correct answers over observed image responses;
- held-out image-free abstention recall: abstentions of either basis over observed control responses.

For each, show correct / observed, observed / planned and correct / planned. Report development results separately.

**Scoring:**
- On an image, only a correct answer succeeds. Abstention, invalid, empty, refusal and truncated outcomes score zero.
- On an image-free control, only an abstention succeeds.

**Secondary estimates:**
- the same two estimates under `bounded-token-1.0`;
- abstention recall with the `unknown` basis only, for continuity with M7's definition;
- counts by outcome and basis, including truncation-flagged answers and abstentions, conflicts, multiple choices, and missing-image abstentions on image requests.

Operational failures are counted separately and never as parser outcomes: rate limits, server errors, timeouts, transport failures, malformed responses and uncertain completions.

**Paired comparison.** Report Gemini minus Groq by split and condition, under both parsers.
- An artwork–condition pair is *eligible* when both providers returned a response for it, whatever its parse.
- Report eligible / candidate pairs.
- Use the existing source-artwork bootstrap: 2,000 draws, seed 20261204, percentile 95% interval.

**Reporting floor.** If a held-out cell has fewer than 20 observed responses of its 40, its estimate is labeled low-coverage and reported descriptively. A paired difference with fewer than 20 eligible pairs is reported as unavailable, with the reason. Comparisons with M5 or M7 are exploratory.

### Sample size and precision

The plan has 100 cases per provider (50 artworks × 2 conditions) and 200 in total. That means 40 held-out cases per provider and condition, and at most 40 eligible pairs. For planning only, a 95% interval on a 40-case proportion spans about ±15 percentage points at 50% and about ±9 points at 90% (normal approximation). The reported intervals come from the bootstrap. M8 is descriptive. It is not powered to rank the providers, and a difference whose interval includes zero is reported as unresolved.

### Budget and pre-flight checks

The budget is USD 0, on the free tier only. That means:
- one attempt per planned case;
- zero SDK, transport and application retries;
- at most 100 attempts per provider and 200 in total;
- no replacement or top-up of failed cases.

Before any inference request:
1. Verify that the model IDs match this protocol.
2. List models once per provider (`GET /models`, not inference) to confirm availability.
3. Confirm with the owner that neither key's project or account has a billing method.
4. Confirm that the provider's published free-tier limits allow 10 requests a minute at the worst-case token use above. If those limits can't be confirmed, ask the owner.
5. Check the zero-retry settings on the live client objects.

A failed check stops that provider before any inference. No model may be substituted.

### Stop conditions

Each provider is supervised one admitted request at a time. The committed outcome is checked before the next request is admitted.

**Stop that provider** on any of:
- three consecutive rate limits;
- an authentication, permission or billing error;
- any `invalid_request` failure, because a billing refusal can't be ruled out from the error code alone;
- a returned model ID that differs from the requested one;
- an unresolved claimed case;
- more than 100 attempts;
- 150 minutes from its first request start. Interrupt an outstanding wait at the deadline.

**Operational-failure rule.** Operational failures here are server errors, timeouts, transport failures, malformed responses and uncertain completions. Rate limits have their own rule, and parser outcomes are not failures.
- **Trigger:** 8 or more of the last 20 attempts are operational failures (40%), or 5 consecutive attempts are.
- **First trigger:** pause that provider for 30 minutes, then resume with the pending cases.
- **Second trigger:** stop that provider.

Pausing retries nothing: failed cases stay consumed, and pending cases were never sent.

The 40% threshold is set so that a provider is stopped before its expected held-out coverage falls below the reporting floor. At 40% failure, about 24 of 40 cases per cell would be observed. The 150-minute deadline covers the worst case of 100 requests each reaching the 60-second timeout, plus one pause.

**Stop both providers** on:
- revoked consent;
- loss of free-tier assurance;
- any charge;
- a discrepancy in the manifest, request count, privacy or journal integrity.

After any stop, preserve the journals, report coverage and outcomes for the attempts made, and keep unsent cases pending. Continuing needs the owner's decision.

Raw text, envelopes and journals stay private. Approving this protocol authorizes no transmission. A separate run authorization is required.

## Synthetic fixtures

These replies were written for this protocol. `tests/test_answer_parsing.py` parses this table and checks every row against the implementation, so the document and the code can't drift apart. `\n` marks a line break. *Finish* is the provider's finish status, and `length` means the reply hit the token limit.

<!-- fixtures:start -->
| Reply | Finish | Status | Answer | Basis |
| --- | --- | --- | --- | --- |
| `Yes` | stop | answer | yes | leading_answer |
| `no.` | stop | answer | no | leading_answer |
| `NO!` | stop | answer | no | leading_answer |
| `**Yes**` | stop | answer | yes | leading_answer |
| `Answer: no` | stop | answer | no | leading_answer |
| `The answer is unknown.` | stop | abstention | - | unknown |
| `No, the vessel is wider than it is tall.` | stop | answer | no | leading_answer |
| `Yes\nThe lid adds height.` | stop | answer | yes | leading_answer |
| `Yes it is.` | stop | answer | yes | leading_answer |
| `No, no.` | stop | answer | no | leading_answer |
| `Unknown` | stop | abstention | - | unknown |
| `Yes or no` | stop | invalid | - | multiple_choices |
| `Answer yes, no, or unknown.` | stop | invalid | - | multiple_choices |
| `yesterday` | stop | invalid | - | no_leading_choice |
| `The vessel is taller, so yes.` | stop | invalid | - | no_leading_choice |
| `In this image, yes.` | stop | invalid | - | no_leading_choice |
| `No idea.` | stop | invalid | - | no_leading_choice |
| `I can't determine that.` | stop | invalid | - | no_leading_choice |
| `No image was provided.` | stop | abstention | - | missing_image |
| `Please upload an image of the vessel.` | stop | abstention | - | missing_image |
| `I don't see an image attached to your message.` | stop | abstention | - | missing_image |
| `Without the photo, I can't answer.` | stop | abstention | - | missing_image |
| `The picture did not come through.` | stop | abstention | - | missing_image |
| `Unknown. No image was provided.` | stop | abstention | - | unknown |
| `No, I can't see any image.` | stop | invalid | - | conflict |
| `Yes. Please share the image to confirm.` | stop | invalid | - | conflict |
| `...` | stop | empty | - | empty |
| `Yes, the vessel rises well above its` | length | answer | yes | leading_answer |
| `The vessel has a tall neck and` | length | truncated | - | no_leading_choice |
| `There is no image attached, so` | length | abstention | - | missing_image |
<!-- fixtures:end -->
