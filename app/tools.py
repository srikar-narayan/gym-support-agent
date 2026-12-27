"""Gym membership tools.

Security: the agent code, never the model, supplies `member_id` and `confirmed`.
Leave both out of the tool schemas you show the model.
"""

import calendar
import json
from datetime import date, timedelta
from pathlib import Path

TODAY = date(2026, 12, 27)  # fixed so results don't change day to day
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

COOLING_OFF_DAYS = 14
NOTICE_DAYS = 30
ANNUAL_FEE = 75
FREEZE_GAP_DAYS = 365
APPROVAL_LIMIT = 100


def _load(name):
    return json.loads((DATA_DIR / name).read_text())


def _save_member(member):
    members = [member if m["member_id"] == member["member_id"] else m
               for m in _load("members.json")]
    (DATA_DIR / "members.json").write_text(json.dumps(members, indent=2))


def _find(member_id):
    return next((m for m in _load("members.json")
                 if m["member_id"] == member_id), None)


def _error(message):
    return {"ok": False, "error": message}


def _add_months(start, months):
    year, month = divmod(start.month - 1 + months, 12)
    year, month = start.year + year, month + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _in_cooling_off(member):
    joined = date.fromisoformat(member["join_date"])
    return (TODAY - joined).days <= COOLING_OFF_DAYS


def get_member(member_id):
    member = _find(member_id)
    if not member:
        return _error("Member not found.")
    return {"ok": True, "member": member}


def get_payment_history(member_id):
    if not _find(member_id):
        return _error("Member not found.")
    payments = [p for p in _load("payments.json") if p["member_id"] == member_id]
    return {"ok": True, "payments": payments}


def check_cancellation_terms(member_id):
    member = _find(member_id)
    if not member:
        return _error("Member not found.")
    if member["status"] == "cancelled":
        return _error("Membership is already cancelled.")

    full_refund = _in_cooling_off(member)
    fee, effective = 0, TODAY
    if not full_refund:
        if member["plan_type"] == "monthly":
            effective = TODAY + timedelta(days=NOTICE_DAYS)
        else:
            fee = ANNUAL_FEE
    return {"ok": True, "full_refund": full_refund, "fee": fee,
            "effective_date": effective.isoformat(),
            "balance_due": member["balance_due"]}


def calculate_refund(member_id, reason):
    """reason: 'cooling_off' or 'duplicate_charge'. Calculates only; pays nothing."""
    member = _find(member_id)
    if not member:
        return _error("Member not found.")
    payments = get_payment_history(member_id)["payments"]

    if reason == "cooling_off":
        if not _in_cooling_off(member):
            return _error("Outside the 14-day full refund window.")
        amount = sum(p["amount"] for p in payments
                     if p["date"] >= member["join_date"])
    elif reason == "duplicate_charge":
        seen, amount = set(), 0
        for p in payments:
            key = (p["date"], p["amount"])
            if key in seen:
                amount += p["amount"]
            seen.add(key)
    else:
        return _error("Unknown refund reason.")

    if amount == 0:
        return _error("No refundable payment found.")
    return {"ok": True, "amount": amount,
            "needs_manager_approval": amount > APPROVAL_LIMIT}


def freeze_membership(member_id, months, confirmed=False):
    member = _find(member_id)
    if not member:
        return _error("Member not found.")
    if type(months) is not int or not 1 <= months <= 3:
        return _error("Freezes must be 1, 2 or 3 months.")
    if member["status"] != "active":
        return _error(f"Cannot freeze a {member['status']} membership.")
    if member["balance_due"] > 0:
        return _error("Cannot freeze with an unpaid balance.")
    last = member["last_freeze_start"]
    if last and (TODAY - date.fromisoformat(last)).days < FREEZE_GAP_DAYS:
        return _error("Only one freeze is allowed every 365 days.")

    end = _add_months(TODAY, months).isoformat()
    if not confirmed:
        return {"ok": False, "needs_confirmation": True, "freeze_end": end}
    member.update(status="frozen", last_freeze_start=TODAY.isoformat(),
                  last_freeze_end=end)
    _save_member(member)
    return {"ok": True, "status": "frozen", "freeze_end": end}


def cancel_membership(member_id, confirmed=False):
    terms = check_cancellation_terms(member_id)
    if not terms["ok"]:
        return terms
    if not confirmed:
        return {**terms, "ok": False, "needs_confirmation": True}
    member = _find(member_id)
    member.update(status="cancelled",
                  cancel_effective_date=terms["effective_date"])
    _save_member(member)
    return {**terms, "status": "cancelled"}