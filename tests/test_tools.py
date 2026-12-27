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