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

    def test_notification_reconciliation(self):
        import lifecycle as lc
        import delivery
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"FDE_DB":os.path.join(d,"test.sqlite"),"RELAY_OPERATOR_PASSWORD":"test-secret","RELAY_WEBHOOK_URL":""}):
            db=os.environ["FDE_DB"]
            lc.intake(db,"recovery-case","refund")
            lc.approve(db,"recovery-case","billing","Operator")
            lc.resolve(db,"recovery-case","Synthetic resolution")
            def lost_response(payload): raise TimeoutError()
            self.assertEqual(delivery.deliver(db,"recovery-case",lost_response),"unknown")
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / "dashboard.py")).run()
            app.text_input[0].set_value("test-secret")
            app.button[0].click().run()
            app.sidebar.radio[0].set_value("Notifications").run()
            self.assertFalse(app.exception)
            app.text_input[0].set_value("synthetic-receiver-record")
            submit=lambda: next(b for b in app.button if b.label=="Record verified outcome")
            submit().click().run()
            self.assertTrue(app.error)
            self.assertEqual(delivery.unresolved(db)[0]["status"],"unknown")
            app.checkbox[0].check()
            submit().click().run()
            self.assertFalse(app.exception)
            self.assertEqual(delivery.unresolved(db),[])
            self.assertEqual(delivery.receipts(db)[0]["status"],"accepted")
            self.assertEqual(len(delivery.reconciliation_history(db)),1)
