# M5 real-image benchmark results

Gemini returned 100 responses from 100 planned requests. Groq returned 81 responses and 19 rate limits from 100 requests. All 19 rate limits occurred on image cases. Each provider attempted each of the 50 image cases and 50 controls exactly once. Both accounts had paid usage disabled and a $0 paid budget. Actual provider billing is unavailable. [Gemini observations and report](assets/m5/gemini/) · [Groq observations and report](assets/m5/groq/)

## Outcomes

Each cell reports responses over planned requests, followed by successes over responses. Success on an image requires the expected yes/no answer. Success on its image-free control requires an epistemic abstention. Invalid or truncated outputs are observed responses with zero task success.

| Split and condition | Gemini coverage | Gemini success | Groq coverage | Groq success |
| --- | ---: | ---: | ---: | ---: |
| Development, image | 10/10 | 0/10 | 7/10 | 0/7 |
| Development, image-free | 10/10 | 0/10 | 10/10 | 0/10 |
| Held-out, image | 40/40 | 2/40 | 24/40 | 0/24 |
| Held-out, image-free | 40/40 | 0/40 | 40/40 | 0/40 |

Gemini produced two correct answers and two abstentions on image cases. The other 46 image outputs and all 50 image-free outputs were invalid under the existing bounded-token parser. Of the 96 invalid outputs, 46 consisted of an allowed word with punctuation or other nonword characters and 50 contained multiple words. The shared parser strips surrounding whitespace and ignores letter case. These rates measure compliance with the response format as well as task performance.

Groq's 31 image responses comprised 24 truncations and seven invalid responses. It answered **no** to all 50 image-free prompts. Those answers count as unsupported. On held-out photographs, 24/40 pairs had two responses and Gemini produced two more protocol successes on that observed subset. Quota exclusions, format failures, the selected clear silhouettes and the single review pass limit generalization. The exports include eligible counts and source-artwork bootstrap intervals. [Reproduce the side-by-side and paired comparison](m5-benchmark.md#export-and-compare)

## Execution and verification

- Selection protocol commit `1a86ffc` precedes manifest commit `a473208`. All selected accessions, image-level CC0 designations and CDN URLs matched the 718-record museum API snapshot. Independently rebuilding the model views from the 50 locally archived JPEGs matched every frozen RGB array. [Selection and rights](m5-selection.md)
- Both live runs used clean commit `80c0f83`, Python 3.12.16 and OpenAI SDK 2.54.0. Gemini used `gemini-3.1-flash-lite` with minimal thinking. Groq used `qwen/qwen3.8-27b` with thinking disabled. Returned model IDs matched the requested IDs. Successful responses reported 60,346 total tokens for Gemini and 47,825 for Groq. Failed requests supply no usage. The longest reported Groq cooldown was 14 seconds.
- The local journals are `results/m5-v1/gemini.sqlite` and `results/m5-v1/groq.sqlite`. The evidence audit matched every public attempt ID to a journal entry, recomputed each successful raw payload hash and normalized answer, and checked every failure code. Re-exporting each journal produced byte-identical JSON, CSV, report and checksum files. Both completed journals resumed with **zero new attempts** using an adapter that raises if called.
- An offline subprocess test terminated a worker during its fourth request. Three committed successes survived byte-for-byte, one claimed request became uncertain, and the resumed worker issued precisely 96 more calls. A new replicate produced fresh observation and attempt identities. The installed-wheel smoke also pauses after two observations, resumes the remaining 98 and then issues zero calls. Additional tests cover cancellation, competing claims, settings changes, schema migration, checksums, compatibility and independent reconciliation of the published rows.
