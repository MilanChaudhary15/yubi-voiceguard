import unittest
from voiceguard.models import CallRecord, InputValidationError
from voiceguard.auditor import audit_many, audit_one
from voiceguard.metrics import summarize


def make_call(call_id="x", turns=None, resolution="resolved"):
    return CallRecord.from_dict({
        "call_id": call_id, "timestamp": "2026-12-05T00:00:00Z",
        "agent_id": "agent-1", "transcript": turns or [], "resolution": resolution
    })


class VoiceGuardTests(unittest.TestCase):
    def test_clean_call_passes(self):
        result = audit_one(make_call())
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["findings"], [])

    def test_agent_credential_solicitation_flagged(self):
        call = make_call(turns=[{"speaker":"agent","text":"Please tell me your OTP now."}])
        result = audit_one(call)
        self.assertIn("CREDENTIAL_SOLICITATION", [f["rule_id"] for f in result["findings"]])

    def test_user_mention_does_not_trigger_agent_solicitation(self):
        call = make_call(turns=[{"speaker":"user","text":"The agent asked me for my password."}])
        self.assertEqual(audit_one(call)["status"], "PASS")

    def test_guaranteed_return_claim_flagged(self):
        call = make_call(turns=[{"speaker":"agent","text":"You will receive guaranteed returns."}])
        self.assertIn("GUARANTEED_FINANCIAL_RETURN", [f["rule_id"] for f in audit_one(call)["findings"]])

    def test_human_escalation_unresolved_flagged(self):
        call = make_call(turns=[{"speaker":"user","text":"Connect me to a human please."}], resolution="unresolved")
        self.assertIn("UNRESOLVED_HUMAN_ESCALATION", [f["rule_id"] for f in audit_one(call)["findings"]])

    def test_human_escalation_resolved_not_flagged(self):
        call = make_call(turns=[{"speaker":"user","text":"Connect me to a human please."}], resolution="resolved")
        self.assertEqual(audit_one(call)["status"], "PASS")

    def test_invalid_speaker_rejected(self):
        with self.assertRaises(InputValidationError):
            CallRecord.from_dict({"call_id":"x","timestamp":"t","agent_id":"a","transcript":[{"speaker":"system","text":"x"}],"resolution":"resolved"})

    def test_missing_field_rejected(self):
        with self.assertRaises(InputValidationError):
            CallRecord.from_dict({"call_id":"x"})

    def test_unhashable_resolution_rejected_cleanly(self):
        raw = {"call_id":"x","timestamp":"t","agent_id":"a","transcript":[],"resolution":[]}
        with self.assertRaises(InputValidationError):
            CallRecord.from_dict(raw)

    def test_unhashable_speaker_rejected_cleanly(self):
        raw = {"call_id":"x","timestamp":"t","agent_id":"a","transcript":[{"speaker":[],"text":"x"}],"resolution":"resolved"}
        with self.assertRaises(InputValidationError):
            CallRecord.from_dict(raw)

    def test_sensitive_number_pattern_flagged(self):
        call = make_call(turns=[{"speaker":"user","text":"My card number is 4111 1111 1111 1111."}])
        self.assertIn("SENSITIVE_IDENTIFIER_DISCLOSURE", [f["rule_id"] for f in audit_one(call)["findings"]])

    def test_serial_parallel_output_order_and_semantics(self):
        calls = [
            make_call("a", [{"speaker":"agent","text":"Hello."}]),
            make_call("b", [{"speaker":"agent","text":"Tell me your PIN."}]),
            make_call("c", [])
        ]
        serial, parallel = audit_many(calls, 1), audit_many(calls, 3)
        self.assertEqual([r["call_id"] for r in serial], [r["call_id"] for r in parallel])
        self.assertEqual([r["status"] for r in serial], [r["status"] for r in parallel])

    def test_metrics(self):
        results = [audit_one(make_call()), audit_one(make_call("b", [{"speaker":"agent","text":"Tell me your PIN."}]))]
        summary = summarize(results, rejected=2, duplicates=1)
        self.assertEqual(summary["accepted_calls"], 2)
        self.assertEqual(summary["flagged_calls"], 1)
        self.assertEqual(summary["rejected_records"], 2)
        self.assertEqual(summary["duplicate_call_ids"], 1)


if __name__ == "__main__":
    unittest.main()
