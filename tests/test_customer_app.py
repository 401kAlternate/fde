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
            self.assertTrue(any("Shadow candidate:" in c.value for c in app.caption))
            app.button[0].click().run()
            self.assertFalse(app.exception)
            app.sidebar.radio[0].set_value("Resolution desk").run()
            app.text_area[0].set_value("Refund approved")
            app.button[0].click().run()
            self.assertFalse(app.exception)
            import lifecycle
            self.assertEqual(lifecycle.summary(os.environ["FDE_DB"])["resolved"],1)
            for page in ["Notifications","AI quality","Impact lab","Deployment & demo","Overview"]:
                app.sidebar.radio[0].set_value(page).run()
                self.assertFalse(app.exception)
                if page=="Deployment & demo":
                    self.assertTrue(any(m.label=="Resolved synthetic cases" for m in app.metric))

    def test_overview_first_run_walkthrough(self):
        import lifecycle as lc
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"FDE_DB":os.path.join(d,"demo.sqlite"),"RELAY_OPERATOR_PASSWORD":"","RELAY_SHADOW_ASYNC":"0"}):
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / "dashboard.py")).run()
            button=lambda label: next(b for b in app.button if b.label==label)
            self.assertTrue(any("Forward Deployed Engineering" in h.value for h in app.header))
            button("Run isolated acceptance demo").click().run()
            self.assertFalse(app.exception)
            self.assertTrue(any("all checks passed" in x.value for x in app.success))
            self.assertEqual(lc.summary(os.environ["FDE_DB"])["pending"],0)
            for _ in range(2):
                button("Load three sample tickets").click().run()
                self.assertFalse(app.exception)
            self.assertEqual(lc.summary(os.environ["FDE_DB"])["pending"],3)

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

    def test_ai_provenance_and_quality_workspace(self):
        import lifecycle as lc
        import decision_provenance as provenance
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"FDE_DB":os.path.join(d,"test.sqlite"),"RELAY_OPERATOR_PASSWORD":"test-secret","OPENAI_API_KEY":"fake-key","OPENAI_MODEL":"synthetic-model"}):
            db=os.environ["FDE_DB"]
            lc.intake(db,"ai-case","refund")
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / "dashboard.py")).run()
            app.text_input[0].set_value("test-secret")
            app.button[0].click().run()
            app.sidebar.radio[0].set_value("Review queue").run()
            button=lambda label: next(b for b in app.button if b.label==label)
            self.assertTrue(button("Generate AI suggestion").disabled)
            with patch("reliability.suggest",return_value={"category":"technical","source":"ai","attempts":1,"requires_review":True}) as provider:
                app.checkbox[0].check().run()
                button("Generate AI suggestion").click().run()
                provider.assert_called_once()
            self.assertFalse(app.exception)
            self.assertEqual(len(provenance.suggestions(db,"ai-case")),1)
            self.assertEqual(lc.get(db,"ai-case")["status"],"pending")
            next(x for x in app.selectbox if x.label=="Assign category").set_value("billing")
            button("Approve and route").click().run()
            self.assertFalse(app.exception)
            decision=provenance.decisions(db)[0]
            self.assertIsNotNone(decision["suggestion_id"])
            self.assertEqual((decision["suggested_category"],decision["reviewed_category"]),("technical","billing"))
            app.sidebar.radio[0].set_value("AI quality").run()
            self.assertFalse(app.exception)
            self.assertTrue(any("Quality gate NOT MET" in w.value for w in app.warning))
            self.assertTrue(any(m.label=="Rule accuracy" and m.value=="66.7%" for m in app.metric))


    def test_async_shadow_job_workspace(self):
        import lifecycle as lc
        import shadow_worker
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"FDE_DB":os.path.join(d,"test.sqlite"),"RELAY_SHADOW_ASYNC":"1","RELAY_OPERATOR_PASSWORD":""}):
            db=os.environ["FDE_DB"]
            lc.intake(db,"job","refund")
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / "dashboard.py")).run()
            app.sidebar.radio[0].set_value("Review queue").run()
            self.assertFalse(app.exception)
            self.assertTrue(any("Background shadow job: queued" in c.value for c in app.caption))
            self.assertEqual(shadow_worker.run_once(db),"succeeded")
            app.run()
            self.assertTrue(any("Shadow candidate:" in c.value for c in app.caption))
            app.sidebar.radio[0].set_value("AI quality").run()
            self.assertFalse(app.exception)
            self.assertTrue(any("Durable background queue" in h.value for h in app.subheader))
