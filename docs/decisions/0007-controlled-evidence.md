# 0007: Controlled evidence

Accepted, 2026-12-02. Extends [0006](0006-multimodal-pilot.md).

**Context.** The pilot had only one kind of mask. Earlier inputs and metrics had to stay comparable.

**Decision.**

- Add `controlled-evidence-1.0` as a new protocol and leave the pilot's unchanged.
- Add blur, noise, segmentation and a second mask size. Give each gray evidence mask a control of the same shape.
- Record answerability as uncertain when a change may leave evidence visible. Exclude those cases from accuracy and abstention rates.
- Use Anthropic's own SDK for its models.

**Alternatives.** Change the pilot protocol, treat blur and segmentation as fully removing the evidence, or mask random pixels. These would break comparisons, assume unknown answers or change the mask's shape.

**Consequences.** The scenes are still synthetic. Control masks still differ in position and content, and the largest has only one possible position.
