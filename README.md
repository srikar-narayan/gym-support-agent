# Gym Support Agent

A command-line AI support agent for Ironleaf Fitness, a made-up gym. Work in progress.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then add your Gemini API key
python -m app.main
```

## Policy rules

- Full refund if cancelled within 14 days of joining.
- Monthly plans cancel with 30 days' notice.
- Annual plans pay a $75 early termination fee.
- Freezes last 1-3 months, at most once a year.
- Refunds over $100 need manager approval.

All data is fake.
