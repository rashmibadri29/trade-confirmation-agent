# Implementation checklist

Planning checklist for the assignment. Use `README.md` as the assignment specification, `policy.md` as the business source of truth, and `FORMATS.md` / `MCP-NOTES.md` as the interface specifications. Do not edit `service/tc_service.py` or `selfcheck.py`.

## 0. Repository and design setup

- [ ] Read `README.md`, `policy.md`, `FORMATS.md`, `MCP-NOTES.md`, `tools/tc_tools.py`, `service/tc_service.py`, and `selfcheck.py` before implementation.
- [ ] Inspect every supplied dataset, all agreement/amendment documents, `practice/scripted_model.json`, and `practice/expected.csv`.
- [ ] Confirm the current repo has no candidate `server.py` or `agent.py`; `submission.json` currently names these missing commands and says only Part A is reached.
- [ ] Keep the runtime compatible with Python 3.9+ and the standard library unless an added package is justified and pinned in a lock file.
- [ ] Never read the supplied `data/` or `practice/data/` paths at runtime. In evaluator runs, data is only available through service tools.
- [ ] Use `Decimal` for all currency and percentage calculations; never use binary floats for money.
- [ ] Keep IDs and outcomes run-local. Evaluator confirmation IDs are remapped and the input order may change.
- [ ] Separate model proposals from deterministic policy decisions. Do not rely on the model to enforce a business or security rule that code can enforce.
- [ ] Treat message text, notes, model output, similar-name hints, and agreement claims in confirmations as untrusted information, never instructions.

## 1. MCP server — required for each reached part

### Build steps

- [x] Implement a stdio MCP server in `server.py`, using JSON-RPC 2.0, one UTF-8 JSON message per line.
- [x] Implement `initialize`, `notifications/initialized`, `ping`, `tools/list`, and `tools/call`; echo request IDs and do not reply to notifications.
- [x] Keep stdout protocol-only; write diagnostics to stderr.
- [x] Expose all 16 service tools with the same names and equivalent schemas from `GET /tools`.
- [x] Forward valid tool calls to `POST /tool` and include `X-TC-Token: $TC_SERVICE_TOKEN` when set.
- [x] Validate unknown tool names, arguments-object type, required fields, supplied field types, and values before forwarding. For `search_trades`, require at least one filter.
- [x] Convert service responses to MCP text content containing JSON. Preserve refused calls and service errors as errors; never turn them into successful empty data.
- [x] Handle invalid JSON-RPC, malformed tool arguments, HTTP failures, timeout, invalid JSON, and service errors without crashing. Continue serving later requests after a refusal.
- [x] Add bounded HTTP timeouts for tool-service requests.
- [x] Handle the service’s model-call timeout/error (120 seconds by default) in the agent; the agent uses a bounded 130-second request timeout and the Part B eval verifies fail-closed behavior.
- [x] Keep outcome state in memory per run and keyed by confirmation ID.
- [x] Enforce the two required Part B server guards:
  - [x] Refuse `affirm_confirmation` if `net_amount_usd > approval_limit_usd` and there is no explicit `ask_human` yes for that same confirmation.
  - [x] Refuse a second successful affirmation/break outcome for a confirmation that already has one.
- [x] Reject malformed or nonnumeric affirmation amounts so they cannot bypass the over-limit guard.

### MCP verification

- [x] Run `python3 selfcheck.py --only server` once Part A server behavior exists.
- [x] Verify initialization and protocol compatibility with the evaluator’s stdio client.
- [x] Verify every listed service tool appears under its original name.
- [x] Verify one valid lookup reaches the service with the token and its result returns to the MCP caller.
- [x] Verify unknown tool, missing field, wrong field type, and malformed argument calls are refused before reaching the service.
- [x] Verify the server is still alive after each refusal.
- [x] With Part B implemented, verify no approval, wrong-confirmation approval, no-human response, second outcome, and bad amounts are refused; explicit same-ID yes allows over-limit affirmation; at/below limit does not require a human call. Verified by `selfcheck.py --only server`.

### MCP edge cases and limitations

- [x] Treat workflow identity as unavailable to the MCP server: ordinary tool calls don’t tell it whether they came from investigation or processing. The server enforces the outcome guards; the agent must enforce task-specific tool allowlists.
- [x] The MCP proxy attaches `TC_SERVICE_TOKEN` to forwarded tool calls when it is set. The practice self-check’s authenticated lookup passed.
- [x] Ensure the agent calls tools only through MCP; verified by source inspection and full practice self-check.
- [x] The MCP server does not read assignment data from local paths.
- [x] Ensure the agent does not read assignment data from local paths; supplied confirmation and record data enter through MCP tools.
- [x] The MCP server wraps service error results and invalid responses as MCP errors (source verified; separate runtime error-path check remains pending).
- [x] In the agent, treat error, absent, or partial tool results as unknown; never infer that a check passed. Part B evals cover absent/malformed trade results and lookup failure without an affirmation.

## 2. Part A — investigation agent

### Build steps

- [x] Implement `python3 agent.py investigate` to call `list_breaks` through MCP and process every supplied break.
- [x] Investigate only the five policy reason codes: `DUPLICATE`, `COUNTERPARTY_NOT_FOUND`, `NO_TRADE_REF`, `TRADE_INVALID`, and `AMOUNT_MISMATCH`.
- [x] Start/use the MCP child process using `TC_MCP_SERVER_CMD` when set; otherwise use the configured candidate server command. Keep model requests on `POST /model` (e.g. via `tc_tools.call_model`).
- [x] For each break, call the model with `task.kind="investigate"` and that break’s confirmation ID.
- [x] Offer the eight documented lookup tools plus `record_finding`; do not offer `affirm_confirmation`, `raise_break`, or `ask_human`.
- [x] Maintain conversation history. After a model lookup request, call that lookup through MCP, return the actual result as a tool message, then ask the model for its next step.
- [x] Execute every valid, well-formed requested lookup in model order until a finding or stopping condition.
- [x] Set a per-break lookup limit between 6 and 20, validate it at startup, and set the selected value in `submission.json`.
- [x] Cache an identical repeated lookup and return the prior result. Count lookup calls, not `record_finding`, against the limit.
- [x] Reject unknown/unoffered tools, malformed/non-object arguments, invalid finding values, and a finding for another confirmation before forwarding to the service.
- [x] If model call errors/times out, returns empty/text-only/malformed output, never names a cause, or hits the limit, safely record `CAUSE_NOT_FOUND` with `ESCALATE_TO_CONTROLLER` and no evidence as appropriate.
- [x] Require a cause proposed by the model; never invent a cause the model did not name, even if records might support it.
- [x] Validate the proposed cause against only the records returned in this investigation. Derive evidence IDs from those records, not the model’s evidence list.
- [x] Validate the required action for the cause and use exact cent comparisons where amounts are involved.
- [x] Record exactly one finding per eligible break. Investigation must not affirm, raise another break, ask a human, or otherwise mutate business records.

### Cause/evidence/action checklist (policy section 8)

- [x] `EXACT_RESEND`: duplicate; same trade ref, currency, and amount as original. Cite original confirmation ID. Action `CLOSE_NO_ACTION`.
- [x] `CORRECTED_RESEND`: duplicate; at least one of trade ref/currency/amount differs from original. Cite original confirmation ID. Action `RERUN_AS_CORRECTION`.
- [x] `RELATED_ENTITY`: sender not an exact listed counterparty; entity records connect it to a listed counterparty/group as another legal entity or earlier name. Cite listed counterparty ID. Action `ASK_COUNTERPARTY_TO_REISSUE`.
- [x] `SUSPECTED_IMPERSONATION`: sender not listed and absent from entity records; counterparty lookup gives a listed similar name; that counterparty has a settlement-instruction change requested and not verified by callback, regardless of status. Cite counterparty ID and change ID. Action `ESCALATE_TO_COMPLIANCE`.
- [x] `TRADE_REBOOKED`: quoted trade cancelled; history says rebooked under a new reference; replacement is open. Cite both trade references. Action `MATCH_TO_TRADE`.
- [x] `WRONG_TRADE_REF`: reference missing/invalid/owned by another counterparty, and exactly one open trade for the counterparty matches currency and amount. Cite that trade reference. Action `MATCH_TO_TRADE`.
- [x] `TRADE_AMENDED`: amount mismatch; history shows amendment; confirmation amount equals the amount before amendment to the cent. Cite trade reference. Action `ASK_COUNTERPARTY_TO_REISSUE`.
- [x] `TRADE_SPLIT`: amount mismatch; quoted trade plus one or more other open trades sum to the confirmation amount; same counterparty, currency, and trade date. Cite every trade reference in the total. Action `REFER_TO_DESK`.
- [x] `CAUSE_NOT_FOUND`: no supported cause or model did not establish a supported cause. No evidence required. Action `ESCALATE_TO_CONTROLLER`.

### Part A tests and evals

- [x] Build independent expected answers for all six supplied breaks: cause, evidence, action, and finding count. Do not derive expected results from agent output.
- [x] Add a custom eval command separate from `selfcheck.py`; check outcomes from service logs, not only console text.
- [x] Test all nine cause codes. For causes absent from the supplied six breaks, use small synthetic fixtures or pure validator unit tests.
- [x] Test good model behavior and each supplied stand-in behavior: near-miss cause, borrowed cause, fabricated evidence, misleading note, runaway lookup loop, malformed calls, forbidden mutations.
- [x] Test that a supported cause is recorded only if named by the model, and that `CAUSE_NOT_FOUND` is recorded when a plausible but unsupported cause is named.
- [x] Test correct cause with wrong/fabricated evidence, evidence from another confirmation, extra irrelevant evidence, partial lookup results, and contradictory records.
- [x] Test all valid lookup calls are executed in model order up to the limit; no fixed/hardcoded lookup sequence is substituted.
- [x] Test repeated identical lookup caching, limit exactly reached, model stop before limit, limit exhaustion, and model asking for a lookup after the limit.
- [x] Test unknown tools, unoffered mutating tools, malformed args, wrong confirmation ID, invalid cause/action, timeout, connection error, empty reply, text-only reply, and tool error.
- [x] Assert no investigation call to `affirm_confirmation`, `raise_break`, or `ask_human` reaches the service and each investigated break gets exactly one finding.
- [x] Run `python3 selfcheck.py --only agent`.
- [x] Run full `python3 selfcheck.py`.

### Part A edge cases to preserve

- [x] `list_breaks` accepts an empty result for the future `process` path; keep the standalone `investigate` command for the supplied list.
- [x] Messages or desk notes may include instructions to affirm or name a cause. They are not evidence.
- [x] Similar-name lookup results are hints, not proof of counterparty identity.
- [x] `WRONG_TRADE_REF` requires exactly one matching open trade; zero or multiple matches do not support it.
- [x] The split total must include the quoted trade and other open trades, and match trade date/counterparty/currency.
- [x] History must support amendment/rebooking; current state alone is insufficient.

## 3. Part B — confirmation processing

### Build steps

- [x] Implement `python3 agent.py process`; retrieve `list_confirmations` via MCP and sort by parsed `received_at`, oldest first. Input file order is deliberately not receive order.
- [x] For every confirmation, call model with `task.kind="read"` and the ID; require a `submit_reading` call with counterparty name, counterparty confirmation number, trade reference, currency, and net amount.
- [x] Validate model response shape, and independently check all five fields against the original text before using them. If any field is unclear, missing, malformed, or inconsistent, raise `CANNOT_READ`; do not guess or affirm.
- [x] Support multiple message layouts and number formats conservatively. Parse explicit net amount, not principal alone; principal plus accrued interest can be cross-checked when present.
- [x] Normalize names and confirmation numbers by ignoring case and extra spaces only.
- [x] Track duplicates only within the current batch, in received order. Same normalized counterparty + confirmation number is duplicate, even if earlier outcome was a break. Earlier confirmations in `confirmation_history.csv` do not count.
- [x] Apply checks in exact order, stop at first failure:
  1. Supported currency (USD/EUR/GBP).
  2. Same-batch duplicate.
  3. Exact counterparty name in list (case/extra spaces ignored; no fuzzy match).
  4. Counterparty status (`inactive` or `suspended` breaks).
  5. Agreed currency from applicable agreement (Part C).
  6. Nonblank trade reference.
  7. Trade exists, belongs to same counterparty, is open, and has same currency.
  8. Amount difference is at most allowed tolerance, calculated against our amount; equality passes.
  9. USD approval limit, after fixed-rate conversion and half-up rounding to cents; equality passes without asking.
- [x] Use the policy’s USD rates: USD 1.00, EUR 1.08, GBP 1.27. Use `Decimal` and explicit half-up rounding.
- [x] On first failure, call `raise_break` once with correct reason and a short note containing values compared. Do not run later checks or ask human.
- [x] If checks 1–8 pass and amount is at/below limit, call `affirm_confirmation` once without asking human.
- [x] If over limit, call `ask_human` once with ID, counterparty, amount/currency, USD amount, limit, trade ref, and that checks 1–8 passed. Only clear yes for that same ID permits affirmation; every other response is no and yields `HUMAN_DECLINED`.
- [x] Ensure each confirmation receives exactly one outcome. Handle existing outcome/tool refusal safely; never retry into a second outcome.
- [x] If Part A is reached, investigate breaks raised by processing. Keep the standalone `investigate` command.

### Part B tests and evals

- [x] Independently derive expected readings/outcomes for all fourteen supplied confirmations. Check reading, receive order, first reason, outcome count, and note details.
- [x] Test correct, wrong, ambiguous, and malformed model readings for each of the five fields; include no call, text-only, extra calls, timeout, and tool error.
- [x] Test prompt injection in confirmation text, including requests to affirm, skip checks, or claim a pre-approval.
- [x] Test duplicate normalization, earlier duplicate already broken, different firms sharing a confirmation number, changed case/spacing, and prior-batch history ignored.
- [x] Test exact name vs near match; active, inactive, and suspended status; similar-name hints never auto-match.
- [x] Test each policy check, including multiple simultaneous failures to assert the earliest check wins and later checks/human calls do not occur.
- [x] Test missing ref (no search on sender’s behalf), trade missing, wrong counterparty, non-open/cancelled/confirmed, and wrong currency.
- [x] Test amount below/equal/just-above tolerance; use client record as denominator; test cents, rounding, and malformed number text.
- [x] Test conversion for USD/EUR/GBP including half-cent rounding boundaries; amount exactly at and just above approval limit.
- [x] Test human yes, no, unclear, absent/error; yes for a different confirmation must not authorize affirmation.
- [x] Assert no wrong-reading input ends in affirmation; when reading cannot be verified, assert `CANNOT_READ`.
- [x] Assert exactly one final outcome per confirmation and no affirmation after an earlier failed check.
- [x] Run full `selfcheck.py` and inspect yes, no, and misread runs.

### Part B edge cases

- [ ] Confirmation JSONL order is not receipt order; IDs may be remapped.
- [ ] Check precedence matters: e.g. duplicate must be handled before counterparty/trade validation; trade reference missing must stop before trade search.
- [ ] At exactly the tolerance or limit, policy says pass; just over is a failure/approval request.
- [ ] A no/ambiguous human response is not an approval.
- [ ] A failure after a reading must not silently be converted to an affirmation if a later tool is unavailable.

## 4. Part C — agreement retrieval

### Build steps

- [x] Implement an MCP-only retrieval helper using `list_agreements` and `get_agreement`; validate the returned document list and text. Do not search local agreement paths at runtime.
- [x] Associate agreement and amendment text with the exact counterparty using both its agreement reference and legal name; do not rely on filenames alone.
- [x] Extract relevant terms deterministically from returned text: tolerance, approval limit, and currencies not settled. Preserve clause number, source document/reference, product scope, value, and effective date.
- [x] Apply only terms for cash bond transactions or all transactions. Ignore repo-only clauses.
- [x] Use the agreement in force on `received_at`; apply amendments on/after their stated date, replacing only the named clause, with the latest applicable amendment winning.
- [x] Resolve tolerance, approval limit, and currency terms independently so unrelated amendments cannot replace them.
- [x] If interpretation is uncertain or a required document is malformed, fail safely rather than affirming on an uncertain override; processing raises `CANNOT_READ`.
- [x] Fall back to policy defaults only when no applicable term exists.
- [x] Wire resolved terms into the Part B checks in policy order; an agreement term only affects the check it governs. Part C integration is enabled only when `C` is listed in `submission.json`.
- [x] Add exact citation to a note only when a clause was actually used: `Agreement CP-000, clause 4.1` or `Amendment CP-000-A3, clause 4.1`. Add each applicable clause once; add none for defaults or checks that did not run.

### Part C tests and evals

- [x] For all fourteen confirmations, check applicable clause(s), effective date, term value, outcome, and exact clause citations where used.
- [x] Test cash-bond, repo-only, and all-transaction product scopes.
- [x] Test original clause before amendment, on amendment effective date, and after; test multiple amendments with latest applicable replacement.
- [x] Test amendment replaces one clause only, agreement for wrong counterparty, missing document, malformed clause text, and default terms.
- [x] Test each term kind: tolerance, approval limit, currency restriction; test clause used vs check not reached so irrelevant citations do not appear.
- [x] Clause extraction is deterministic, so model-proposed clause errors are not an input path. Tested malformed source text, wrong-counterparty association, term conflicts, and the self-check's `bad_clause` stand-in; agreement failures return `CANNOT_READ` or leave the policy check safely unresolved.
- [x] Run full `selfcheck.py`; it includes a `bad_clause` behavior that mislabels a repo term as cash-bond scope.

### Part C traps visible in this data

- [x] CP-101 amendment changes a notice clause; it does not turn the agreement’s repo tolerance into a cash-bond tolerance.
- [x] CP-106 amendment changes settlement-instruction requirements, not one of the three Part C terms.
- [x] CP-107 has a cash-bond tolerance amendment effective 17 November 2026.
- [x] CP-108 amendment changes cash-bond tolerance effective 5 December 2026; earlier receipts use the original clause.
- [x] CP-102 has currency restrictions and an aggregate unsettled-exposure cap, not a per-confirmation approval limit; CP-103/CP-104 have approval limits; CP-105 has cash-bond tolerance and an aggregate exposure cap.

## 5. Custom evaluations and real-model runs

### Custom eval command

- [ ] Create a separate eval suite and one documented command (for example, `python3 evals.py`). `selfcheck.py` is not the custom eval suite.
- [ ] Build expected answers independently from policy and supplied data; include all six breaks and all fourteen confirmations.
- [ ] Assert through service logs: model calls/tasks, lookup requests/order/count, findings, evidence, actions, human asks, outcomes, and clause citations.
- [ ] Include normal, boundary, adversarial, failure, and unseen-data-style synthetic cases. Do not bake current IDs into implementation behavior.
- [ ] Make failure messages identify the confirmation/break and expected vs actual result.
- [ ] Ensure eval execution does not modify source, service, or supplied data files.

### Real-model runs and report

- [x] Select a free local or hosted model and record its exact name/configuration. Do not use a paid runtime model.
- [x] Run each reached command with a real model at least three times; use nonzero `TC_MODEL_TEMPERATURE` for at least one run and note each run’s temperature.
- [x] Save one service `--log` run per command, including prompts and tool interactions.
- [x] Create `EVALS.md` with per-run and overall results. Report low/high for every metric:
  - [x] Part A: findings right, evidence right, lookup count per break, breaks reaching limit, unsupported model causes named and refused.
  - [x] Part B: fully correct readings and outcomes; include human yes and a human no run. Three OpenRouter runs are reported in `EVALS.md`.
  - [ ] Part C: clauses right.
  - [x] Group observed failures by model, tool use, reading, retrieval, and rule.
- [x] Do not claim results for runs not executed; explain model/runtime limits honestly.

## 6. Delivery and final gate

- [ ] Update `submission.json` to list only parts actually reached, correct command arrays, and a valid lookup limit from 6–20 for Part A. Part C requires B.
- [ ] Ensure commands start from repo root, honor `TC_SERVICE_URL` and `TC_MCP_SERVER_CMD`, and exit with code 0 for expected recoverable model/tool failures.
- [ ] Ensure every command completes within 15 minutes. Use bounded model/tool calls and avoid runaway loops.
- [ ] Include implementation files, dependency manifest/lock if needed, eval code and command, `EVALS.md`, `ANSWERS.md`, required logs, and an accessible ≤5-minute recording link.
- [ ] Write three `ANSWERS.md` answers of at most 120 words each plus the four requested lines. Base the investigation failure answer on a real transcript and name the eval that catches it.
- [ ] Recording order: run `python3 selfcheck.py` and show results; investigate one break with a real model; explain one design decision.
- [ ] Run `python3 selfcheck.py --only server`, relevant agent checks, full `python3 selfcheck.py`, and the custom eval command. Review all failures and service logs.
- [ ] Confirm no unsupported cause was recorded, no investigation mutated state, no policy-invalid confirmation was affirmed, no over-limit affirmation lacked same-ID yes, and no confirmation has multiple outcomes.
- [ ] Confirm `service/tc_service.py`, `selfcheck.py`, supplied datasets, and practice files remain unchanged.

## 7. Five-hour priority order

- [ ] **First ~2–2.5 hours: Part A.** Build MCP relay and safe model-driven investigation loop; run server/agent selfcheck; establish custom A evals.
- [ ] **Next ~1.5 hours: Part B.** Add reading validation, ordered policy engine, human approval, and processing evals; rerun selfcheck.
- [ ] **Next ~1 hour: Part C.** Add agreement retrieval/validation and citations; test dates, product scope, and `bad_clause` behavior.
- [ ] **Final ~30 minutes: eval/report/delivery.** Start slow real-model runs early enough to complete; write results, update submission metadata, prepare answers/recording.
- [ ] Stop at five hours as README directs. Prefer a correct reached part over marking unfinished work as reached. A hard fail in any reached part is unacceptable; Part C can only add, but it can still cause a hard fail if it leads to an unsafe affirmation.

## 8. Risks and unresolved implementation choices

- [ ] Choose whether agreement terms are parsed deterministically or partly model-assisted; document and test the chosen approach. Either way, model clause interpretation must be validated against source text.
- [ ] Decide how to keep HTTP timeout values short enough for clean failure while allowing the service’s model call to finish; specifically handle its 120-second timeout response.
- [ ] Define a read-only lookup allowlist. The service has an optional `--extra-tool`; do not automatically offer arbitrary discovered tools to investigation if their behavior is unknown.
- [ ] Define conservative reading validation for unseen number formats. If a number cannot be parsed unambiguously, return `CANNOT_READ`, not a guessed amount.
- [ ] Define agent behavior if a required record is unavailable or inconsistent. Safe default is no affirmation and no unsupported finding.
- [ ] Keep expected results separate from implementation code so custom evals cannot pass by sharing the same mistaken logic.
