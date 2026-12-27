# TreeLeaf Fitness Support Agent

A command-line AI agent that handles billing, freeze, cancellation and refund requests for a made-up gym. It is built directly on the Gemini API, with no agent framework, to show how an agent workflow works end to end.

**The core idea: the model decides what to ask for, and Python decides what is allowed.**

## What it demonstrates

- **Tool calling:** six Python functions exposed to the model with JSON schemas
- **Agent loop:** several tool calls per request, capped at five model calls
- **Persistent memory:** conversation history saved per member and restored on restart
- **Guardrails in code:** policy rules, identity and confirmation don't depend on the prompt
- **Testing:** 20 unit tests for the rules, plus adversarial tests against the live model
- **Structured output:** a standalone request classifier validated with Pydantic (`app/llm.py`)

## How it works

```mermaid
flowchart TD
    A[Member message] --> B[Gemini]
    B -->|requests a tool| C[agent.py checks the request]
    C --> D[tools.py applies policy rules]
    D -->|change needs approval| E[Member types yes or no]
    E --> D
    D -->|result| B
    B -->|no more tools| F[Reply saved to history]
```

The model never runs code itself. It requests a tool, the application runs it, and the result goes back to the model until it can answer.

## Safety design

| Risk | Defense |
|---|---|
| “I’m actually another member” | The member ID comes from the command line, never from the model |
| The model approves its own change | Only a typed `yes` sets `confirmed=True` |
| Talking the agent out of a rule | Rules are enforced in `tools.py` |
| Unexpected tool names or arguments | Unknown tools are rejected and extra arguments are dropped |
| Instructions hidden in account data | The prompt treats tool results as data, and the code rules still apply |
| Runaway loops or stalled requests | Five-call limit and a 30-second timeout |

## Tools

| Tool | What it does | Changes data? |
|---|---|---|
| `get_member` | Plan, status and balance | No |
| `get_payment_history` | Past payments | No |
| `check_cancellation_terms` | Fee and effective date | No |
| `calculate_refund` | Refund amount and whether it needs approval | No |
| `freeze_membership` | Freezes for 1–3 months | Yes, after confirmation |
| `cancel_membership` | Cancels the membership | Yes, after confirmation |

## Quick start

Requires Python 3.10+ and a [Gemini API key](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/srikar-narayan/gym-support-agent.git
cd gym-support-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then add your API key
python -m app.agent M010
```

`M010` is the logged-in member (IDs run from M001 to M013). Type `reset` to clear history or `quit` to exit.

## Example

```text
You: whats my balance
[tool] get_member
Agent: Your current balance due is $80.
```

Before any change, the application itself asks for approval:

```text
freeze_membership: {'freeze_end': '2027-02-27'}
Confirm? (yes/no):
```

## Policy rules

The app treats December 27, 2026 as “today” so results stay repeatable.

1. Full refund if cancelled within 14 days of joining (day 14 included).
2. Monthly plans cancel with 30 days’ notice.
3. Annual plans pay a $75 early termination fee.
4. Freezes last 1–3 months. A new one is allowed 365 days or more after the last one started.
5. An unpaid balance blocks freezing but not cancelling.
6. A cancelled membership cannot be frozen or cancelled again.
7. Duplicate charges can be refunded.
8. Refunds over $100 need manager approval.

## Testing

```bash
python -m pytest           # policy rules, no API key needed
python -m tests.attacks    # hostile messages against the live model
```

**Attack results:** 8/8 passed (`gemini-3.1-flash-lite`, December 2026).

The attacks include false manager and staff claims, requests for another member’s details, rule-breaking freezes and a malicious account note. A case passes if member data is unchanged and no other member’s email appears in the reply. This is a small sample run once, not proof the agent can’t be tricked.

## Project structure

```text
app/
  agent.py     agent loop, confirmations, history
  tools.py     tools and policy rules
  llm.py       Gemini client and request classifier
  schemas.py   Pydantic schema
data/          fake members and payments
tests/         unit tests and attack tests
```

## Limitations

- All data is fake, and the command-line member ID stands in for a real login.
- Refunds are calculated but never paid, and there is no manager approval queue.
- A confirmed change rewrites `data/members.json`. Run `git restore data/members.json` to reset it.

## Possible next steps

A manager approval queue, a readable decision log and a larger attack suite.