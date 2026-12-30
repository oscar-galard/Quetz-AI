---
name: yanng-laya-skill
description: >
  yanng's community skill (unofficial). Make fast, local, typed decisions with Laya, the open-source System One decision
  model (Apache 2.0): pick one option, score on a rubric, or get the probability that a
  statement is true, with no text generation and no API key. Use when code or an agent
  needs a narrow judgment (routing, triage, moderation, relevance, guardrails, "is this
  done?") that would otherwise be an LLM prompt-and-parse step, when adding Laya to an
  application, or when replacing TypeSafe Jev with a self-hosted model. Not for open
  questions, summaries, writing or multi-step reasoning.
---

# Decide with Laya

_yanng-laya-skill by yanng. Unofficial community skill, not affiliated with ConvAI Innovations (the makers of Laya) or TypeSafe AI._

Laya reads a **state** (text or a JSON object) and answers **typed questions** about it in
one forward pass. It returns a probability for every option instead of generated text, so
there is nothing to parse and nothing to hallucinate. It runs on CPU, NVIDIA GPUs and Apple
Silicon, and serves the same `POST /v1/systemone` API as TypeSafe Jev.

Use Laya for bounded judgments that code can act on. Keep rules, arithmetic, dates, lookups
and execution in code. Use an LLM when the answer has to be written.

## 1. Find or set up a runtime

Check what is available before writing anything:

- **MCP tools present** (`laya_predict`, `laya_preset`, `laya_route`, `laya_status`): call
  `laya_status` first to see which checkpoints are loaded and on which device.
- **Python project**: `pip install laya` (Python 3.10+). Weights download on first use.
- **Other languages, or existing Jev client code**: run the Jev-compatible server and call it
  over HTTP (see step 5).

To give an agent the MCP tools:

```bash
pip install "laya[mcp]"
claude mcp add laya -e LAYA_DEVICE=cpu -- laya-mcp-server   # cuda or mps if available
```

The MCP server preloads the `english` and `multilingual` checkpoints. `LAYA_THREADS` caps
CPU threads (keep it at or below physical cores).

## 2. Design the questions

| Need | `type` | `criteria` | Answer field |
|---|---|---|---|
| One option from a set | `choice` | object: `{label: description}` | `choice` |
| A level on an ordered scale | `score` | list, lowest to highest | `score` (expected level) |
| Is a statement true? | `noul` | optional, keys `true` and `false` | `noul` (P(yes)) |

Rules that matter most:

1. **Ask all questions about one state in one call.** Laya answers them in one batched
   forward pass: on a GPU, ten questions take roughly twice as long as one, far less than ten
   calls. On CPU the cost grows with each question, so ask only what the code will use.
2. **Describe options, do not just name them.** The keys are what you get back; the values
   are what the model reads: `{"billing": "invoices, payments, refunds"}`.
3. **Add a way out.** Include an `other` / `none` option when nothing may fit.
4. **Keep a `choice` under about 20 options.** All options share a fixed token budget in the
   decision head, so long lists blur together (see step 4).
5. **One narrow judgment per question.** Split "is this a good ticket?" into the parts you
   actually branch on, and combine them in code.
6. **Put context in the state, not the instructions.** Use named fields:
   `{"subject": ..., "body": ..., "customer_tier": ...}`.
7. **Prefer a two-option `choice` over `noul` on the English checkpoint** when a yes/no answer
   seems to follow the wording of the labels instead of the text:
   `{"A": "yes, the review is positive", "B": "no, the review is negative"}`.

MCP and HTTP calls need `state` as a **non-empty JSON object** (wrap plain text as
`{"text": "..."}`). The Python library also accepts a plain string.

## 3. Read the answer and decide in code

Each answer includes `probabilities` for every option, `confidence` and `answer_confidence`.

- **Gate on `answer_confidence`**, the probability of the returned answer. `confidence`
  measures how concentrated the distribution is and is not calibrated: do not compare it
  with the same threshold.
- **There is no universal threshold.** The shipped checkpoints are over-confident, and
  `laya-multilingual` has no fitted temperatures. Measure on the user's labelled data (step 6).
- Route low-confidence cases to a person or a larger model; do not act on them silently.

```python
from laya import Router

router = Router(preload=True)   # create once; English -> "english", others -> "multilingual"
state = {"body": "We were billed twice for March. Refund the duplicate or we cancel."}
questions = {
    "department": {"type": "choice", "instructions": "Which team should handle this?",
                   "criteria": {"billing": "invoices, payments, refunds",
                                "technical": "bugs, outages, errors",
                                "other": "anything else"}},
    "churn_risk": {"type": "noul", "instructions": "Does the customer threaten to cancel?"},
}
answer = router.predict(state, questions)["answers"]["department"]
if answer["answer_confidence"] >= THRESHOLD:   # chosen from labelled data
    route(answer["choice"])
else:
    send_to_human(state, suggestion=answer["choice"])
```

For many states with the same questions, use `laya.load(...)` and
`agent.predict_batch(states, questions, batch_size=64)`; results keep input order. Batching
helps a lot on GPU and little on CPU.

## 4. Pick the checkpoint and handle hard cases

- **Language**: let the `Router` choose, or pass `model="multilingual"` for any non-English
  input. The English checkpoint degrades sharply on non-Latin scripts while staying confident.
- **Long input**: the English checkpoint reads 512 tokens by default (multilingual 1,024).
  Filter the state to the fields the question needs, or raise `max_len` per call.
- **Many labels (20+)**: raise the option budget per call
  (`router.predict(state, questions, head_max_len=512, max_len=1024)`), split into a coarse
  question and a fine one, or narrow candidates first with `laya.predict_shortlist`. Measure:
  on Banking77's 77 intents, `head_max_len=512` moved accuracy from about 0.36 to 0.43.
- **Ready-made workflows**: `laya_preset` (MCP) runs `guard`, `moderation`, `triage` or
  `model_router` without hand-written questions.

## 5. Serve it to other code

```bash
pip install "laya[serve]"
LAYA_DEVICE=cuda LAYA_PRELOAD=1 laya-serve        # POST http://localhost:8000/v1/systemone
```

The request and answer format match TypeSafe Jev, so a Jev client only needs a new base URL
(with the TypeSafe SDK, set `TYPESAFE_BASE_URL`). Set `LAYA_API_KEY` and put the server behind
TLS before exposing it beyond localhost. Community alternatives: `ollaya` (Ollama-style CLI,
port 11435) and native runtimes for MLX, Core ML, ONNX and C++.

## 6. Verify before trusting it

Label 50 to 200 real examples. Measure overall accuracy, then accuracy on the decisions
above the threshold and the share of cases that stay automated. Raise the threshold until
that accuracy is acceptable. If results are not good enough: reword the options, split the
question, or fine-tune Laya on the labelled data (the upstream repository has a notebook).
Re-measure after changing the checkpoint, precision or question wording.

## Limits to state plainly

- Zero-shot accuracy is moderate: in an independent test Laya was close to TypeSafe Jev on
  two-label sentiment but well behind on 77-label intent and on non-English text.
- It cannot generate text, explain its answer, do arithmetic or reason over several steps.
- Probabilities need calibration on the user's data before automation.

More: [laya-ai.com guides](https://laya-ai.com/guides/how-to-use-laya) ·
[Laya on GitHub](https://github.com/NandhaKishorM/laya) ·
[benchmark against Jev](https://laya-ai.com/system-one-models/benchmark)
