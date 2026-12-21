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
            self.assertFalse(app.exception)
            self.assertTrue(any(x.label=="Source namespace" for x in app.text_input))
            self.assertEqual(len(app.get("file_uploader")),1)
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

    def test_hosted_sandbox_full_journey_with_isolated_sessions(self):
        import lifecycle as lc
        import delivery
        import crm_sync
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{
            "RENDER":"true","RELAY_PUBLIC_DEMO":"0","FDE_DB":os.path.join(d,"private.sqlite"),
            "RELAY_OPERATOR_PASSWORD":"secret","OPENAI_API_KEY":"fake","OPENAI_MODEL":"fake",
            "RELAY_WEBHOOK_URL":"https://invalid.example","RELAY_CRM_URL":"https://invalid.example",
            "RELAY_SHADOW_ASYNC":"1","RENDER_GIT_COMMIT":"a"*40,
        }), patch("urllib.request.build_opener",side_effect=AssertionError("Unexpected network call")):
            private=os.environ["FDE_DB"]
            lc.intake(private,"private","do not show")
            entry=str(Path(__file__).resolve().parents[1] / "dashboard.py")
            first=AppTest.from_file(entry).run()
            second=AppTest.from_file(entry).run()
            button=lambda app,label: next(b for b in app.button if b.label==label)
            select_page=lambda app,page: app.sidebar.radio[0].set_value(page).run()
            self.assertFalse(first.exception)
            self.assertFalse(second.exception)
            self.assertTrue(any("Deployed commit: aaaaaaaaaaaa" in c.value for c in first.sidebar.caption))
            db1=first.session_state["relay_public_workspace"].path
            db2=second.session_state["relay_public_workspace"].path
            self.assertNotEqual(db1,db2)
            select_page(first,"Customer configuration")
            self.assertEqual(len(first.text_input),0)
            button(first,"Save configuration").click().run()
            self.assertFalse(first.exception)
            select_page(first,"Customer intake")
            self.assertEqual(len(first.text_area),0)
            self.assertEqual(len(first.get("file_uploader")),0)
            for _ in range(2):
                button(first,"Submit request").click().run()
                self.assertFalse(first.exception)
            self.assertEqual(lc.summary(db1)["pending"],1)
            self.assertEqual(lc.summary(db2)["pending"],0)
            select_page(first,"Review queue")
            self.assertEqual(len(first.text_input),0)
            self.assertFalse(any(b.label=="Generate AI suggestion" for b in first.button))
            button(first,"Approve and route").click().run()
            self.assertFalse(first.exception)
            select_page(first,"Resolution desk")
            self.assertEqual(len(first.text_area),0)
            button(first,"Resolve request").click().run()
            self.assertFalse(first.exception)
            select_page(first,"Notifications")
            button(first,"Send to mock receiver").click().run()
            self.assertFalse(first.exception)
            self.assertEqual(delivery.receipts(db1)[0]["status"],"accepted")
            select_page(first,"CRM integration")
            button(first,"Sync to mock CRM").click().run()
            self.assertFalse(first.exception)
            self.assertTrue(crm_sync.records(db1)[0]["external_id"].startswith("mock-crm-"))
            for page in ["Escalations","Audit trail","AI quality","Impact lab","Deployment & demo","Overview"]:
                select_page(first,page)
                self.assertFalse(first.exception)
            button(first,"Load three sample tickets").click().run()
            self.assertEqual(lc.summary(db1)["resolved"],1)
            self.assertEqual(lc.summary(db1)["pending"],2)
            next(b for b in first.sidebar.button if b.label=="Reset my demo").click().run()
            self.assertFalse(first.exception)
            reset_path=first.session_state["relay_public_workspace"].path
            self.assertNotEqual(reset_path,db1)
            self.assertFalse(Path(db1).exists())
            self.assertEqual(lc.summary(reset_path)["pending"],0)
            self.assertEqual(lc.summary(db2)["pending"],0)
            self.assertEqual(lc.get(private,"private")["message"],"do not show")
            self.assertEqual(lc.summary(private)["pending"],1)
            first.session_state["relay_public_workspace"].close()
            second.session_state["relay_public_workspace"].close()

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

    def test_crm_reconciliation_workspace(self):
        import lifecycle as lc
        import crm_sync as crm
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{
            "FDE_DB":os.path.join(d,"crm.sqlite"),"RELAY_OPERATOR_PASSWORD":"test-secret",
            "RELAY_CRM_URL":"https://invalid.example","RENDER":"","RELAY_PUBLIC_DEMO":"0"}):
            db=os.environ["FDE_DB"]
            lc.intake(db,"crm-case","refund")
            lc.approve(db,"crm-case","billing")
            lc.resolve(db,"crm-case","Synthetic resolution")
            def lost(payload):
                raise TimeoutError()
            with self.assertRaises(crm.SyncBlocked):
                crm.sync(db,"crm-case",lost)
            with patch("urllib.request.build_opener",side_effect=AssertionError("No network during reconciliation")):
                app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / "dashboard.py")).run()
                app.text_input[0].set_value("test-secret")
                app.button[0].click().run()
                app.sidebar.radio[0].set_value("CRM integration").run()
                self.assertFalse(app.exception)
                self.assertTrue(any(m.label=="Verification required" and m.value=="1" for m in app.metric))
                self.assertFalse(any(b.label=="Synchronize" for b in app.button))
                next(x for x in app.text_input if x.label.startswith("Verified external CRM ID")).set_value("synthetic-crm-id")
                next(x for x in app.text_input if x.label=="Non-sensitive CRM verification reference").set_value("synthetic-ledger")
                submit=lambda: next(b for b in app.button if b.label=="Record verified CRM outcome")
                submit().click().run()
                self.assertTrue(app.error)
                self.assertEqual(crm.records(db)[0]["state"],"review_required")
                next(c for c in app.checkbox if c.label.startswith("I verified the CRM receiver")).check()
                submit().click().run()
                self.assertFalse(app.exception)
                self.assertEqual(crm.records(db)[0]["state"],"synced")
                self.assertEqual(crm.records(db)[0]["external_id"],"synthetic-crm-id")
                self.assertEqual(len(crm.reconciliations(db)),1)

    def test_fde_release_decision_workspace(self):
        import lifecycle as lc
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{
            "FDE_DB":os.path.join(d,"release.sqlite"),"RELAY_OPERATOR_PASSWORD":"",
            "RENDER":"","RELAY_PUBLIC_DEMO":"0","RELAY_SHADOW_ASYNC":"0"}):
            db=os.environ["FDE_DB"]
            lc.intake(db,"private-case","private synthetic ticket must not affect release packet")
            with patch("urllib.request.build_opener",side_effect=AssertionError("Unexpected network")):
                app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / "dashboard.py")).run()
                app.sidebar.radio[0].set_value("AI quality").run()
                self.assertFalse(app.exception)
                self.assertTrue(any("HOLD SHADOW ONLY" in w.value for w in app.warning))
                self.assertTrue(any("FDE Project 004" in h.value for h in app.subheader))
                self.assertEqual(len(app.get("download_button")),1)
                next(s for s in app.slider if s.label=="Priority review capacity (%)").set_value(100).run()
                self.assertFalse(app.exception)
                self.assertTrue(any("HOLD SHADOW ONLY" in w.value for w in app.warning))
            self.assertEqual(lc.summary(db)["pending"],1)
