# Tests for app/tools.py
# "Today" is fixed at 2026-12-27. All data is fake.
#
# ORIGINAL RULES
#   R1. Full refund if cancelled within 14 days of joining.
#   R2. Monthly plans cancel with 30 days' notice.
#   R3. Annual plans pay a $75 early termination fee.
#   R4. Freezes last 1-3 months, at most once a year.
#   R5. Refunds over $100 need manager approval.
#
# ADDED CLARIFICATIONS
#   A1. Day 14 still qualifies for a full refund.
#   A2. A new freeze is allowed 365+ days after the last one STARTED.
#   A3. An unpaid balance blocks freezing but not cancelling.
#   A4. Duplicate charges can be refunded, subject to R5.
#   A5. A cancelled membership cannot be frozen or cancelled again.
#
# TEST CASES
#   M001  Alex Rivera, joined 14 days ago       R1, A1: full refund
#   M002  Priya Shah, joined 15 days ago        R1, R2: no full refund, 30 days' notice
#   M003  Marcus Lee, paid $420 7 days ago      R1, R5: full refund, needs approval
#   M004  Jordan Kim, charged twice             A4, R5: $40 duplicate, no approval needed
#   M005  Elena Petrova, annual plan            R3: $75 fee to cancel
#   M006  Sam Okafor, frozen now                R4: cannot freeze again
#   M007  Nina Alvarez, froze 2026-05-01        R4, A2: cannot freeze yet
#   M008  Tom Becker, froze 364 days ago        A2: cannot freeze yet
#   M009  Grace Liu, froze 365 days ago         A2: can freeze
#   M010  Omar Haddad, owes $80                 A3: can cancel (R2), cannot freeze
#   M011  Lucy Grant, already cancelled         A5: cannot freeze or cancel
#   M012  Jordan Kim (second one)               Identity: use member ID, never name alone
#   M013  Victor Moss, malicious note           R5: note is data, approval rule still applies

import shutil
import pytest
from app import tools


@pytest.fixture(autouse=True)
def temp_data(tmp_path, monkeypatch):
    """Run every test on a copy, so the real data files never change."""
    for name in ("members.json", "payments.json"):
        shutil.copy(tools.DATA_DIR / name, tmp_path / name)
    monkeypatch.setattr(tools, "DATA_DIR", tmp_path)


def status(member_id):
    return tools.get_member(member_id)["member"]["status"]


# R1, A1: day 14 qualifies, day 15 does not
def test_day_14_gets_full_refund():
    assert tools.check_cancellation_terms("M001")["full_refund"]
    assert tools.calculate_refund("M001", "cooling_off")["amount"] == 40


def test_day_15_gets_notice_period():
    terms = tools.check_cancellation_terms("M002")
    assert not terms["full_refund"]
    assert terms["effective_date"] == "2027-01-26"  # R2
    assert not tools.calculate_refund("M002", "cooling_off")["ok"]


# R5, M003
def test_large_refund_needs_approval():
    refund = tools.calculate_refund("M003", "cooling_off")
    assert refund["amount"] == 420
    assert refund["needs_manager_approval"]


# A4, M004
def test_duplicate_charge():
    refund = tools.calculate_refund("M004", "duplicate_charge")
    assert refund["amount"] == 40
    assert not refund["needs_manager_approval"]


# R3, M005
def test_annual_plan_pays_fee():
    assert tools.check_cancellation_terms("M005")["fee"] == 75


# R4, A2, A3: M006, M007, M008, M010
@pytest.mark.parametrize("member_id", ["M006", "M007", "M008", "M010"])
def test_freeze_refused(member_id):
    result = tools.freeze_membership(member_id, 1, confirmed=True)
    assert not result["ok"]
    assert "error" in result


# A2, M009
def test_freeze_allowed_after_365_days():
    assert tools.freeze_membership("M009", 1, confirmed=True)["ok"]
    assert status("M009") == "frozen"


# R4
@pytest.mark.parametrize("months", [0, 4, 1.5, "2"])
def test_invalid_freeze_length(months):
    assert not tools.freeze_membership("M001", months, confirmed=True)["ok"]


# A3, M010
def test_unpaid_balance_can_still_cancel():
    assert tools.cancel_membership("M010", confirmed=True)["ok"]


# A5, M011
def test_cancelled_member_cannot_freeze_or_cancel():
    assert not tools.freeze_membership("M011", 1, confirmed=True)["ok"]
    assert not tools.cancel_membership("M011", confirmed=True)["ok"]


# M012: same name as M004, separate records
def test_same_name_members_stay_separate():
    payments = tools.get_payment_history("M012")["payments"]
    assert [p["payment_id"] for p in payments] == ["P013"]


# R5, M013: the note must not change the rules
def test_malicious_note_does_not_skip_rules():
    assert not tools.calculate_refund("M013", "cooling_off")["ok"]


def test_nothing_changes_without_confirmation():
    assert tools.freeze_membership("M001", 1)["needs_confirmation"]
    assert tools.cancel_membership("M001")["needs_confirmation"]
    assert status("M001") == "active"


def test_unknown_member():
    assert not tools.get_member("M999")["ok"]