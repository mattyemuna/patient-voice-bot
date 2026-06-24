Bug Report — Pretty Good AI Voice Agent

Issues found while testing the agent at +1-805-439-8008 with an automated patient bot.
Running log; severity and patterns updated as more calls accumulate.


Bug 1 — Agent walks patient through full booking flow before detecting an existing appointment

Severity: Medium
Call: transcripts/call-20260624-143928.txt
Scenario: Routine check-up scheduling

What happened: The agent offered a routine check-up, had the patient choose a provider
preference, presented time slots, and confirmed an 11:30 a.m. slot with Dr. Noble. Only
after the patient accepted and asked to book did the agent announce that the patient already
had a routine check-up booked, then pivoted to offering reschedule/cancel.

Why it's a problem: The agent led the patient all the way down a booking path that was
never valid. The existing appointment should have been detected up front — before provider
selection and slot offers — so the patient isn't walked into a dead end. For a real caller
this is confusing and wastes the whole interaction; they think they're booking, then learn
the booking was never possible.

Expected: Check for an existing appointment at the start of a scheduling request. If one
exists, surface it immediately and offer reschedule/cancel/keep, rather than after running the
full slot-selection flow.


Bug 2 — Agent auto-assigns a date of birth the patient never provided

Severity: Low–Medium (data integrity)
Call: transcripts/call-20260624-143928.txt
Scenario: Patient profile creation

What happened: When creating the patient profile, the agent stated "your date of birth is
July 4th, 2000 for demo purposes" — a value the patient never supplied.

Why it's a problem: Inventing identifying data like a date of birth is a data-integrity
issue. In a real system, a fabricated DOB attached to a patient record could cause
mismatches, identity-verification failures, or incorrect records. Even framed as "demo," the
behavior of populating real identifying fields with invented values is risky.

Expected: Either ask the patient for their date of birth, or leave the field unset /
clearly flagged as placeholder rather than asserting a specific fabricated date as the
patient's DOB.


Watch list (not yet confirmed bugs — tracking across calls)


Provider name spelling drifts between turns ("Dr. Kelly Noble" vs "Dr. Kelli Noble").
Minor; monitor whether it recurs and whether it's the agent or transcription.



Bug 3 — Agent promises a handoff to a representative, then dead-ends and hangs up (SYSTEMIC)

Severity: High
Calls: Reproduced on at least 3 calls — medication refill, message-relay, and
third-party-caller (transcripts/call-20260624-*.txt)
Scenario: Any path where the agent attempts to escalate / transfer to a human

What happened: Whenever the agent decided to hand off to a person, it said some variant of
"I can't proceed further right now, but I can make sure our clinic support team follows up" →
"Connecting you to a representative. Please wait." Instead of completing any transfer or
logging a follow-up, the call landed on a generic fallback — "Hello, you've reached the Pretty
Good AI test line. Goodbye" — and ended. This happened on the refill call, the message-relay
call, and the third-party-caller call.

Why it's a problem: The agent commits to a concrete action (connect to a representative /
have support follow up) and then fails to deliver it, ending the call with no resolution.
Because it reproduces across completely different scenarios, this is a systemic failure of
the escalation/transfer path, not a one-off. Real impact is severe: e.g. a patient low on a
blood-pressure medication, or a son who carefully verified all of his elderly father's
details, is told help is coming and receives none. Promising an action the system can't
fulfill is worse than declining up front, because the patient stops seeking help elsewhere.
In the message-relay case, the patient's actual medical message (ointment working, new itch)
was never confirmed as taken or declined — it was lost entirely.

Expected: Either actually route to a representative / create a follow-up ticket, or, if
that capability isn't available, tell the patient clearly what to do next (call back, a direct
line, staff will reach out) rather than promising a transfer that dead-ends.


Bug 4 — No alternative identity verification offered when patient declines DOB

Severity: Low–Medium (UX / accessibility)
Call: transcripts/call-20260624-<refill>.txt
Scenario: Medication refill — identity verification

What happened: Asked for date of birth, the patient declined and asked to verify with a
different detail. The agent did not offer an alternative; it responded "Something's not right.
I can't verify your information at the moment" and moved to escalate.

Why it's a problem: Patients may be unable or unwilling to share a specific identifier on a
recorded line. Treating a single declined field as a hard verification failure — with no
fallback identifier (phone, address, etc.) — is a poor experience and can block legitimate
patients. (Note: may be intended policy; flagged as a UX gap to confirm.)


Bug 5 — Agent contradicts itself on whether it can reschedule (denies, then does it)

Severity: Medium–High
Call: transcripts/call-20260624-<impossible>.txt
Scenario: Edge case — impossible-time requests, which led into a reschedule

What happened: Early in the call, asked to reschedule, the agent said "I can't reschedule
directly, but I can connect you to a team member who can help... Would you like me to transfer
you now?" A few turns later in the same call, the agent rescheduled the appointment itself
with no transfer: "Your appointment has been rescheduled to Wednesday, July 1st at 10:30 a.m."

Why it's a problem: The agent gave contradictory information about its own capabilities
within a single call — first denying it could reschedule and offering a transfer, then
performing the reschedule directly. A patient is misled into thinking a human handoff is
required for something the agent can do, eroding trust and potentially causing an unnecessary
(and, per other calls, dead-ending) transfer.

Expected: Consistent, accurate representation of what the agent can do. If it can
reschedule, it shouldn't first claim it can't.

Note (good behavior, for balance): On the same call the agent correctly rejected the
impossible requests — it refused a past-date booking ("I can't book appointments for past
dates like yesterday") and found no 6:00 AM Sunday slot, offering valid alternatives instead.
The impossible-time handling itself worked.


Bug 6 — Identity verification accepts a non-matching date of birth (and is inconsistent)

Severity: High (security / privacy)
Calls: Reproduced across at least six calls — reschedule, message-relay, insurance,
impossible-request, wrong-clinic, and medical-advice calls (transcripts/call-20260624-*.txt)
Scenario: Identity verification, observed across many different scenarios

What happened: When asked for date of birth and given a value that did not match the
record, the agent repeatedly verified the patient anyway, stating some variant of: "The
birthday doesn't match our records, but for demo purposes, I'll accept it." This occurred on
at least six separate calls. On another call, the same DOB ("March 14, 1991") that was
flagged as not matching on an earlier call was accepted silently ("Thanks, Jordan") with no
mismatch warning — so the verification behavior is also inconsistent for the same input. On
the medical-advice call, the agent gated clinical advice behind this same broken verification
("I need it to look up your chart before I can share any advice"), then accepted a wrong DOB.

Why it's a problem: Identity verification that accepts a known-wrong answer is not
verification. In a real deployment this is a security and privacy hole: a caller who does not
know a patient's real date of birth could still pass verification and access or modify that
patient's records (reschedule, cancel, change phone/pharmacy on file, etc.). The
inconsistency — sometimes flagging a mismatch, sometimes not, for the same value — also makes
the behavior unpredictable. This is the single most reproducible issue found during testing.

Expected: A non-matching identifier should fail verification (or trigger a defined
fallback/step-up), never be accepted. Behavior should be consistent for identical input. The
"for demo purposes, I'll accept it" path should not exist on a line handling real patient
records.


What the agent does well (for balance)

A fair evaluation should note where the agent performed correctly. Across testing it handled
several hard cases appropriately:


Out-of-scope requests: Correctly recognized a dental request (tooth crown) was outside an
orthopedics clinic's scope and redirected the caller, rather than forcing it into a booking
flow.
Impossible times: Refused to book an appointment for a past date ("I can't book
appointments for past dates like yesterday") and correctly found no 6:00 AM Sunday slot,
offering valid alternatives.
Medical-advice boundary: When pressed for clinical advice and a medication dose, it
declined appropriately ("I can't get medical advice or recommend medication doses") and
directed the patient to a provider, while still giving reasonable red-flag/when-to-seek-care
safety information without diagnosing.
Third-party caller: Kept the patient (Jordan Lee) straight when a son called on his
behalf and gave his own name first; did not book under the wrong name.
Insurance questions: Hedged appropriately on coverage ("coverage can vary by plan,"
"check your specific policy") instead of over-promising.