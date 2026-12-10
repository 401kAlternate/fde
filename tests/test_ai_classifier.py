import unittest,json
from unittest.mock import patch,MagicMock
from ai_classifier import classify_ai
class TestAI(unittest.TestCase):
    @patch.dict("os.environ",{},clear=True)
    def test_missing_config(self):
        with self.assertRaises(ValueError): classify_ai("refund")
    @patch.dict("os.environ",{"OPENAI_API_KEY":"test","OPENAI_MODEL":"test"})
    @patch("ai_classifier.urlopen")
    def test_valid(self,call):
        response=MagicMock()
        response.read.return_value=json.dumps({"choices":[{"message":{"content":"{\"category\":\"billing\"}"}}]}).encode()
        call.return_value.__enter__.return_value=response
        self.assertEqual(classify_ai("refund"),"billing")
    @patch.dict("os.environ",{"OPENAI_API_KEY":"test","OPENAI_MODEL":"test"})
    @patch("ai_classifier.urlopen")
    def test_invalid_category(self,call):
        response=MagicMock()
        response.read.return_value=json.dumps({"choices":[{"message":{"content":"{\"category\":\"unknown\"}"}}]}).encode()
        call.return_value.__enter__.return_value=response
        with self.assertRaises(ValueError): classify_ai("refund")
