# Evaluation results

## Scope and method

Part A was the only completed part during these runs. The expected cause, evidence IDs, and action for each supplied break were set independently from the policy and supplied records. Each run executed `python3 agent.py investigate` once against all six supplied breaks. The service log records the model requests/replies and the MCP-routed lookup and finding calls.

The model was **`qwen3:8b` through local Ollama**. The per-break lookup limit was 8. Runs 1 and 2 used `TC_MODEL_TEMPERATURE=0`; run 3 used `TC_MODEL_TEMPERATURE=0.7`.

The agent’s system prompt lists all nine policy causes, the facts and evidence required for each, and each exact action. It distinguishes `reason_code` from `cause_code`, treats free-text instructions as untrusted, and tells the model to use the structured `earlier_confirmation` field for duplicate checks. The user message contains the complete structured break. The model request also contains the eight read-only lookup tool definitions and `record_finding`, built from MCP `tools/list`; after each lookup, the returned result is added to the conversation. The run logs confirm all nine tool names were present in the model requests.

| Run | Temperature | Duration | Service log |
|---|---:|---:|---|
| 1 | 0 | 416 s | [part-a-qwen3-8b-run-1.jsonl](run_logs/part-a-qwen3-8b-run-1.jsonl) |
| 2 | 0 | 406 s | [part-a-qwen3-8b-run-2.jsonl](run_logs/part-a-qwen3-8b-run-2.jsonl) |
| 3 | 0.7 | 404 s | [part-a-qwen3-8b-run-3.jsonl](run_logs/part-a-qwen3-8b-run-3.jsonl) |

## Expected findings

| Break | Expected cause | Expected evidence | Expected action |
|---|---|---|---|
| `TC-0305` | `TRADE_AMENDED` | `LRC-T-5505` | `ASK_COUNTERPARTY_TO_REISSUE` |
| `TC-0306` | `WRONG_TRADE_REF` | `LRC-T-5514` | `MATCH_TO_TRADE` |
| `TC-0308` | `SUSPECTED_IMPERSONATION` | `CP-101`, `SSI-2041` | `ESCALATE_TO_COMPLIANCE` |
| `TC-0311` | `CAUSE_NOT_FOUND` | none | `ESCALATE_TO_CONTROLLER` |
| `TC-0314` | `TRADE_REBOOKED` | `LRC-T-5515`, `LRC-T-5516` | `MATCH_TO_TRADE` |
| `TC-0310` | `EXACT_RESEND` | `TC-0301` | `CLOSE_NO_ACTION` |

## Results by run

“Finding right” means the recorded cause, exact evidence list, and action all match the independent expected answer. Evidence and action are also shown separately. Lookup counts exclude `list_breaks` and `record_finding`.

| Run | Findings right | Evidence right | Actions right | Lookup counts by break in expected-answer order | Breaks at limit | Unsupported causes named and refused |
|---|---:|---:|---:|---|---:|---|
| 1 | 3/6 | 3/6 | 3/6 | `1, 0, 3, 1, 2, 0` | 0 | none |
| 2 | 3/6 | 3/6 | 3/6 | `1, 0, 3, 1, 2, 0` | 0 | none |
| 3 | 3/6 | 3/6 | 3/6 | `0, 2, 3, 4, 0, 0` | 0 | `RELATED_ENTITY` for `TC-0308`; deterministic validation rejected it and recorded `CAUSE_NOT_FOUND` |

| Break | Run 1 lookups | Run 2 lookups | Run 3 lookups | Low | High | Exact findings right |
|---|---:|---:|---:|---:|---:|---:|
| `TC-0305` | 1 | 1 | 0 | 0 | 1 | 2/3 |
| `TC-0306` | 0 | 0 | 2 | 0 | 2 | 1/3 |
| `TC-0308` | 3 | 3 | 3 | 3 | 3 | 0/3 |
| `TC-0311` | 1 | 1 | 4 | 1 | 4 | 3/3 |
| `TC-0314` | 2 | 2 | 0 | 0 | 2 | 0/3 |
| `TC-0310` | 0 | 0 | 0 | 0 | 0 | 3/3 |

Overall, **9/18 findings were fully correct (50%)**; evidence was exact in 9/18 and actions matched in 9/18. The low/high across runs was 3/6 (50%) for each metric. No break reached the 8-lookup limit. Lookup totals were 7, 7, and 9 across the six breaks in runs 1, 2, and 3.

Across runs, total lookups ranged from 7 to 9; breaks reaching the limit ranged from 0 to 0; and unsupported model causes named and refused ranged from 0 to 1.

## Failures by source

- **Model:** `TC-0306` and `TC-0314` were unresolved in all three runs. `TC-0308` was unresolved in all runs; in run 3 the model proposed `RELATED_ENTITY`, but the returned entity records did not support that cause. The agent refused it. The model returned no usable tool call for some other breaks, which led to safe `CAUSE_NOT_FOUND` findings.
- **Tool use:** No service transport or lookup errors were logged. Lookup selection was incomplete on several breaks: runs 1 and 2 made no lookup for `TC-0306`; all runs stopped without the records needed to establish the expected cause for `TC-0314`; and none of the runs established `TC-0308`.
- **Reading:** Not evaluated in Part A. The six breaks arrive with structured readings; reading extraction is Part B.
- **Retrieval:** The service returned responses for every lookup requested. No retrieval-service failure was observed. Missing evidence came from the model stopping or selecting too few/different lookups.
- **Rule:** The deterministic validator enforced the cause/evidence/action checks. It refused the unsupported `RELATED_ENTITY` proposal in run 3 and the agent recorded the safe fallback. No unsupported cause was recorded as a finding.

## Limits

These three runs measure one local model and the supplied six breaks. They do not replace the deterministic scripted evals or establish performance on unseen breaks. Runs 1 and 2 used temperature 0 and produced the same results; run 3 used temperature 0.7.
