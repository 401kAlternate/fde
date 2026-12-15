import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

class CustomerAppTest(unittest.TestCase):
    def test_customer_journey(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"FDE_DB":os.path.join(d,"test.sqlite")}):
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / "dashboard.py")).run()
            self.assertFalse(app.exception)
            app.sidebar.radio[0].set_value("Customer intake").run()
            app.text_area[0].set_value("Please refund my payment")
            app.button[0].click().run()
            self.assertFalse(app.exception)
            app.sidebar.radio[0].set_value("Review queue").run()
            app.button[0].click().run()
            self.assertFalse(app.exception)
            app.sidebar.radio[0].set_value("Resolution desk").run()
            app.text_area[0].set_value("Refund approved")
            app.button[0].click().run()
            self.assertFalse(app.exception)
            import lifecycle
            self.assertEqual(lifecycle.summary(os.environ["FDE_DB"])["resolved"],1)
            for page in ["Notifications","Impact lab","Deployment & demo","Overview"]:
                app.sidebar.radio[0].set_value(page).run()
                self.assertFalse(app.exception)

    def test_operator_gate(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"FDE_DB":os.path.join(d,"test.sqlite"),"RELAY_OPERATOR_PASSWORD":"test-secret"}):
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / "dashboard.py")).run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.sidebar.radio),0)
            app.text_input[0].set_value("wrong")
            app.button[0].click().run()
            self.assertEqual(len(app.error),1)
            self.assertEqual(len(app.sidebar.radio),0)
            app.text_input[0].set_value("test-secret")
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.sidebar.radio),1)
            app.sidebar.button[0].click().run()
            self.assertEqual(len(app.sidebar.radio),0)
