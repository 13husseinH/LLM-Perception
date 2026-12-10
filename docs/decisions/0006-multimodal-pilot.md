# 0006: Multimodal pilot

Accepted, 2026-11-28

**Context.** The first multimodal experiment needed real model replies, using synthetic images and free-tier accounts.

**Decision.**

- Use the OpenAI SDK for OpenAI, Groq and Gemini, with a fixed list of supported models.
- Generate 24 balanced scenes on color, count and position, each under five conditions.
- For live runs, use 12 scenes chosen in advance, and repeat 15 requests.
- Send one request at a time, with limits on attempts, time and output. Don't resend a request that may have been processed.
- Require explicit confirmation of free-tier use, or an approved budget.

**Alternatives.** A separate SDK for each provider, arbitrary endpoints, parallel requests, or running every scene live. These added code, security risk or quota use.

**Consequences.** The pilot tests the method on simple scenes, not real-world accuracy. Evidence and control masks have the same area but different positions and content. Gemini was added after Groq reached its daily quota, and their thinking settings differ, so the pilot is not a ranking.
