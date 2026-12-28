
# Submission Summary, How to Run and Short Answers

## Parts reached

Parts A, B, and C.

## Commands

- Start the MCP server: `python3 server.py`
- Investigate the supplied breaks (Part A): `python3 agent.py investigate`
- Process the confirmation batch (Part B, with Part C enabled): `python3 agent.py process`
- Run the evals: `python3 evals.py`
- Per-break look-up limit: 8

These commands and the reached parts are also recorded in `submission.json`.

## Short answers

1. **A failure you found in an investigation.**

In the first full part B run, I observed multiple investigation responses ending with no-tool-call returned by model. I first suspected tool-call compliance so added a single retry in OpenRouter’s required-tool-call setting. A diagnostics log from tc_service.py revealed responses ending with "finish_reason":"length" and "raw_tool_calls":[]; which meant the token limit was exceeded in these calls due to which the model returned no result. Increasing the token limit solved the issue. I removed the changes from tc_service.py later.

run_logs/part-b-nemotron-toolrequired-full-run-1-diagnostics.jsonl
TC-0303: task=investigate, finish_reason=length, raw_tool_calls=[], normalized_tool_call_count=0
TC-0311: task=investigate, finish_reason=length, raw_tool_calls=[], normalized_tool_call_count=0


2. **Your guards.**

The agent has a deterministic-layer that checks model's proposed cause against records returned during that investigation. validate_finding() in agent.py (line 829) performs this verification and rejects unsupported proposals, derives the evidence IDs and records CAUSE_NOT_FOUND. These checks happen in the agent, so a model suggestion alone cannot record an unsupported cause or call an affirmation, break, or human-approval tool.


3. **A model twice as capable, or half.**

With a stronger model, I’d keep the policy checks and evidence validation unchanged, but use it for broader investigations. The model can choose better lookups, but it still shouldn’t be able to bypass deterministic guards. With a weaker model, I’d reduce model dependence: parse clearly labeled fields deterministically, and fail closed to CANNOT_READ or CAUSE_NOT_FOUND.
The runs support this: Nemotron got 17/18 investigation findings and 41/42 readings right, while Qwen3:8b got 9/18 Part A findings right. The remaining Nemotron miss was a sender/recipient reading error, so stronger tool use doesn’t remove the need for independent reading checks.
