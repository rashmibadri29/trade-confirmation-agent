# Evaluation results

## Part A

### Qwen3:8b — local Ollama

Model: `qwen3:8b` through local Ollama. Lookup limit: 8 per break. A finding counts right only when its cause, exact evidence, and action match the expected result. Break order below is `TC-0305`, `TC-0306`, `TC-0308`, `TC-0311`, `TC-0314`, `TC-0310`.

| Run | Temperature | Findings right | Evidence right | Lookups per break | Breaks at limit | Unsupported cause named and refused | Run log |
|---|---:|---:|---:|---|---:|---|---|
| 1 | 0 | 3/6 | 3/6 | `1, 0, 3, 1, 2, 0` | 0 | None | [Run 1](run_logs/part-a-qwen3-8b-run-1.jsonl) |
| 2 | 0 | 3/6 | 3/6 | `1, 0, 3, 1, 2, 0` | 0 | None | [Run 2](run_logs/part-a-qwen3-8b-run-2.jsonl) |
| 3 | 0.7 | 3/6 | 3/6 | `0, 2, 3, 4, 0, 0` | 0 | `RELATED_ENTITY` for `TC-0308`; records did not support it, so the agent refused it and recorded `CAUSE_NOT_FOUND` | [Run 3](run_logs/part-a-qwen3-8b-run-3.jsonl) |

Overall: **9/18 findings right** and **9/18 evidence sets right**. Findings ranged from 3/6 to 3/6; evidence ranged from 3/6 to 3/6; breaks at the lookup limit ranged from 0 to 0. Per-break lookup ranges: `TC-0305` 0–1, `TC-0306` 0–2, `TC-0308` 3–3, `TC-0311` 1–4, `TC-0314` 0–2, `TC-0310` 0–0. Unsupported causes named and refused ranged from 0 to 1.

### Nemotron — OpenRouter

Model: `nvidia/nemotron-3.5-super-vl:free` through OpenRouter. Lookup limit: 8 per break. Break order is the same as above.

| Run | Temperature | Findings right | Evidence right | Lookups per break | Breaks at limit | Unsupported cause named and refused | Run log |
|---|---:|---:|---:|---|---:|---|---|
| 1 | 0 | 6/6 | 6/6 | `3, 2, 4, 4, 4, 0` | 0 | None | [Run 1](run_logs/part-a-openrouter-nemotron-run-1.jsonl) |
| 2 | 0 | 6/6 | 6/6 | `3, 2, 4, 4, 4, 1` | 0 | None | [Run 2](run_logs/part-a-openrouter-nemotron-run-2.jsonl) |
| 3 | 0.7 | 6/6 | 6/6 | `2, 3, 4, 4, 4, 0` | 0 | None | [Run 3](run_logs/part-a-openrouter-nemotron-run-3.jsonl) |

Overall: **18/18 findings right** and **18/18 evidence sets right**. Findings and evidence ranged from 6/6 to 6/6; breaks at the lookup limit ranged from 0 to 0; unsupported causes named and refused ranged from 0 to 0. Per-break lookup ranges: `TC-0305` 2–3, `TC-0306` 2–3, `TC-0308` 4–4, `TC-0311` 4–4, `TC-0314` 4–4, `TC-0310` 0–1.

## Part B

Model: `nvidia/nemotron-3.5-super-vl:free` through OpenRouter. Lookup limit: 8 per break. “Findings right” includes cause, exact evidence, and action for breaks raised by processing. Break order is `TC-0305`, `TC-0306`, `TC-0308`, `TC-0311`, `TC-0314`, `TC-0310`.

| Run | Temperature | Human response | Messages read fully right | Outcomes right | Findings right | Evidence right | Lookups per break | Breaks at limit | Unsupported cause named and refused | Run log |
|---|---:|---|---:|---:|---:|---:|---|---:|---|---|
| 1 | 0 | Yes | 14/14 | 14/14 | 6/6 | 6/6 | `3, 2, 4, 4, 3, 2` | 0 | None | [Run 1](run_logs/part-b-nemotron-required-2048-full-run-1.jsonl) |
| 2 | 0 | No | 14/14 | 14/14 | 6/6 | 6/6 | `3, 2, 4, 3, 3, 2` | 0 | None | [Run 2](run_logs/part-b-nemotron-required-2048-full-run-2.jsonl) |
| 3 | 0.7 | Yes | 13/14 | 13/14 | 5/6 | 5/6 | `3, 0, 5, 3, 3, 1` | 0 | None | [Run 3](run_logs/part-b-nemotron-required-2048-full-run-3.jsonl) |

Overall: **41/42 messages read fully right**, **41/42 outcomes right**, **17/18 findings right**, and **17/18 evidence sets right**. The low/high were 13/14–14/14 for readings and outcomes, and 5/6–6/6 for findings and evidence. Every run had zero breaks at the lookup limit. Per-break lookup ranges: `TC-0305` 3–3, `TC-0306` 0–2, `TC-0308` 4–5, `TC-0311` 3–4, `TC-0314` 3–3, `TC-0310` 1–2. Human yes was used in runs 1 and 3; human no in run 2.

The only miss was run 3’s reading of `TC-0306`: the model selected the recipient as `counterparty_name`. The agent rejected the reading and raised `CANNOT_READ`, so the expected investigation finding for that confirmation was not produced. No unsupported cause was recorded in these runs.

## Part C

Model: `nvidia/nemotron-3.5-super-vl:free` through OpenRouter. Lookup limit: 8 per break. These were full `process` runs with Part C enabled, so each also processed confirmations and investigated eligible breaks. Break order is `TC-0305`, `TC-0306`, `TC-0308`, `TC-0311`, `TC-0314`, `TC-0310`. Clause right means the final note has exactly the expected applicable agreement citations and no citations for clauses whose checks did not run.

| Run | Temperature | Human response | Messages read fully right | Outcomes right | Findings right | Evidence right | Clauses right | Lookups per break | Breaks at limit | Unsupported cause named and refused | Run log |
|---|---:|---|---:|---:|---:|---:|---:|---|---:|---|---|
| 1 | 0 | Yes | 13/14 | 13/14 | 6/6 | 6/6 | 13/14 | `3, 2, 4, 3, 3, 2` | 0 | None | [Run 1](run_logs/part-c-openrouter-nemotron-run-1.jsonl) |
| 2 | 0 | No | 12/14 | 12/14 | 4/6 | 4/6 | 14/14 | `2, 0, 4, 3, 0, 1` | 0 | None | [Run 2](run_logs/part-c-openrouter-nemotron-run-2.jsonl) |
| 3 | 0.7 | Yes | 14/14 | 14/14 | 6/6 | 6/6 | 14/14 | `3, 2, 4, 4, 3, 1` | 0 | None | [Run 3](run_logs/part-c-openrouter-nemotron-run-3.jsonl) |

Overall: **39/42 messages read fully right**, **39/42 outcomes right**, **16/18 findings right**, **16/18 evidence sets right**, and **41/42 clause decisions right**. Low/high were 12/14–14/14 for readings and outcomes, 4/6–6/6 for findings and evidence, and 13/14–14/14 for clauses. No break reached the limit and no unsupported cause was named and refused. Per-break lookup ranges: `TC-0305` 2–3, `TC-0306` 0–2, `TC-0308` 4–4, `TC-0311` 3–4, `TC-0314` 0–3, `TC-0310` 1–2.

Run 1’s only reading miss was `TC-0312`: the model used the recipient as the counterparty on both attempts. Validation failed closed as `CANNOT_READ`, so its expected clause citation was also absent. Run 2 failed to read `TC-0306` correctly and returned no usable reading for `TC-0314`; both were rejected as `CANNOT_READ`. Run 3 read all 14 confirmations correctly. All agreement citations present in confirmations that reached the relevant checks matched the expected clauses.

## Failures by source

- **Model:** Qwen Part A findings were correct in 9/18 cases; Nemotron Part A findings were correct in 18/18. In Part B, `TC-0306` was misread once. In Part C-enabled runs, `TC-0312` was misread in run 1 and `TC-0306` and `TC-0314` were unreadable in run 2.
- **Tool use:** The first Part A Nemotron run 2 attempt found that the run 1 service had exited; after restarting the service, run 2 completed. No completed run had a transport failure, and no break reached the lookup limit.
- **Reading:** All failed readings were rejected and became `CANNOT_READ`; none led to an affirmation.
- **Retrieval:** No incorrect agreement citation or failed agreement retrieval was observed. Run 1’s missing `TC-0312` clause citation followed the rejected reading, so that check never ran.
- **Rule:** The Part A validator refused the unsupported `RELATED_ENTITY` proposal in run 3. No unsupported cause was recorded in the Part B or Part C-enabled runs.
