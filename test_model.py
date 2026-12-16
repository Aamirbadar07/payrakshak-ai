"""Deterministic regression checks, not a fraud-detection quality benchmark."""
import unittest

from intent_model import analyze, classify, context_model, intent_model


class ModelTests(unittest.TestCase):
    def test_inference_across_languages(self):
        cases = [
            ("A cancelled purchase should be reimbursed", "receive"),
            ("I am going to pay the tailor", "send"),
            ("I am confused about what this request means", "unclear"),
            ("मुझे पैसे वापस मिलेंगे", "receive"),
            ("main dost ko paise bhej raha hoon", "send"),
        ]
        for text, label in cases:
            with self.subTest(text=text):
                predicted, confidence = classify(intent_model, text)
                self.assertEqual(predicted, label)
                self.assertTrue(0 <= confidence <= 1)

    def test_context_model(self):
        for text, label in [
            ("Someone on an unsolicited call threatened to close the bank account", "concern"),
            ("I checked my purchase invoice at the regular store", "ordinary"),
            ("unknown caller turant fees maang raha hai", "concern"),
            ("मैंने बिल की पुष्टि की है", "ordinary"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(classify(context_model, text)[0], label)

    def test_direction_and_context_flags(self):
        result = analyze(
            "I am expecting a refund of 5000 rupees",
            "A person says I must pay a fee before my refund can be released",
            "send", 5000,
        )
        self.assertEqual(result["level"], "STOP & VERIFY")
        self.assertEqual({f["type"] for f in result["flags"]}, {"mismatch", "pressure"})

    def test_pressure_independent_of_direction(self):
        result = analyze(
            "I need to send some money.",
            "An unknown caller is threatening me and demanding that I transfer money immediately.",
            "send", 5000,
        )
        self.assertEqual(result["level"], "STOP & VERIFY")
        self.assertEqual([f["type"] for f in result["flags"]], ["pressure"])

    def test_mismatched_payee_requires_review(self):
        result = analyze(
            "I want to pay my plumber for the repair",
            "I confirmed the repair amount in person",
            "send", 2500, "Amit Sharma", "Raj Kumar",
        )
        self.assertEqual(result["level"], "REVIEW REQUIRED")
        self.assertEqual([f["type"] for f in result["flags"]], ["recipient"])

    def test_match_does_not_promise_safety(self):
        result = analyze(
            "I want to pay for groceries at my shop",
            "This is my regular grocery merchant and I verified the bill",
            "send", 350, " demo grocery ", "Demo Grocery",
        )
        self.assertEqual(result["level"], "NO MISMATCH FOUND")
        self.assertIn("not a safety guarantee", result["advice"])

    def test_uncertainty_is_not_silently_accepted(self):
        result = analyze("I cannot tell what this does", "", "send", 10)
        self.assertEqual(result["level"], "REVIEW REQUIRED")
        self.assertIn("context", {f["type"] for f in result["flags"]})


if __name__ == "__main__":
    unittest.main()
