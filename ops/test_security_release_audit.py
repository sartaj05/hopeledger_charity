import unittest

from security_release_audit import SECRET_PATTERNS, REQUIRED_TEMPLATE_MARKERS


class SecurityReleaseAuditTests(unittest.TestCase):
    def test_secret_patterns_detect_private_keys_and_live_razorpay_keys(self):
        self.assertTrue(SECRET_PATTERNS[0].search("-----BEGIN PRIVATE KEY-----"))
        self.assertTrue(SECRET_PATTERNS[2].search("rzp_live_123456"))

    def test_release_templates_have_non_empty_security_contract(self):
        self.assertGreaterEqual(len(REQUIRED_TEMPLATE_MARKERS), 6)
        self.assertTrue(all(label for _marker, label in REQUIRED_TEMPLATE_MARKERS))


if __name__ == "__main__":
    unittest.main()
