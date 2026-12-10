import unittest
from unittest.mock import Mock
from reliability import suggest
class TestReliability(unittest.TestCase):
    def test_recovery(self):
        provider=Mock(side_effect=[TimeoutError(),"billing"])
        r=suggest("refund",provider,lambda _:None)
        self.assertEqual((r["source"],r["attempts"]),("ai",2))
    def test_fallback(self):
        provider=Mock(side_effect=TimeoutError)
        r=suggest("refund",provider,lambda _:None)
        self.assertEqual((r["source"],r["category"],r["attempts"]),("rules","billing",2))
        self.assertTrue(r["requires_review"])
    def test_invalid(self):
        provider=Mock(return_value="invalid")
        self.assertEqual(suggest("login error",provider)["category"],"technical")
        self.assertEqual(provider.call_count,1)
