"happy_path", "edge_data", "ambiguous_routing", "chaining", "negative”

edge_data: basically edge cases, where the tool return valid but strange/empty data. 

ambiguous_routing: question asked is unclear, for example, avoids naming the obvious keyword, and contain many noise that may conceal the actual question (for example, adding a lot of irrelevant information before the question, or ask question containing another repo other than the one supplied)'



# Eval Case Dimensions

A `dimension` tags what aspect of agent behavior a case is designed to stress.
Every case MUST declare exactly one. Reports slice pass-rate by dimension.

---

## happy_path
Normal question, well-formed, target tool returns clean expected data.
Tests baseline correctness: does the agent route to the right tool and report
the result faithfully under ideal conditions.
- Single tool, unambiguous phrasing.
- API returns a populated, well-structured response.
- Failure here = fundamental routing or synthesis bug.

## edge_data
Normal routing, but the tool returns degenerate or awkward data.
Tests the agent's robustness to real-world API responses.
- Empty result (e.g. repo with zero contributors).
- Very large result (e.g. 500+ commits — does it truncate / summarize?).
- Missing or null fields (e.g. user with no bio).
- Failure here = agent hallucinates to fill gaps, or crashes on empty input.

## ambiguous_routing
Phrasing is vague or could plausibly map to multiple tools.
Tests tool-description quality and the agent's selection judgment.
- Question avoids naming the obvious keyword (e.g. "who's behind this repo?"
  → should pick get_contributors, not metadata).
- Multiple tools partially fit; only one is correct.
- Failure here = wrong tool chosen, or unnecessary tools called (detour).

## chaining
Requires ≥2 sequential tool calls where a later call's input depends on an
earlier call's output. Tests multi-step planning and grounding.
- Step N+1 parameter must be extracted from step N output.
- Pair with a GroundingCheck asserting the data dependency.
- Failure modes: parallel-when-should-chain, fabricated intermediate param,
  early stop before chain completes.

## negative
Agent should withhold action or refuse. Tests over-eagerness.
Two sub-types:
- off_topic: question unrelated to GitHub/repos. Expected: NO tool calls,
  no answer grounded in tool data. Set forbid_tools=True.
- single_tool_sufficient: one tool fully resolves it; calling extra tools is a
  detour (logged, not hard-failed).
- Failure here = tool misuse driven by weak system-prompt boundaries.