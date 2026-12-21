import os
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch

import demo_scenario
import lifecycle as lc

class DemoTest(unittest.TestCase):
    def test_isolated_walkthrough_passes_and_preserves_current_db(self):
        with tempfile.TemporaryDirectory() as directory:
            db=os.path.join(directory,"existing.sqlite")
            lc.intake(db,"existing","refund")
            with patch.dict(os.environ,{"FDE_DB":db,"RELAY_WEBHOOK_URL":"https://invalid.example",
                                        "RELAY_CRM_URL":"https://invalid.example"}), \
                 patch("urllib.request.build_opener",side_effect=AssertionError("Unexpected network call")):
                for _ in range(2):
                    report=demo_scenario.run_demo()
                    self.assertTrue(report["passed"],report)
                    self.assertEqual(len(report["checks"]),9)
            self.assertEqual(lc.summary(db)["pending"],1)
            self.assertEqual(lc.get(db,"existing")["message"],"refund")

    def test_sample_loader_is_idempotent_and_preserves_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            db=os.path.join(directory,"demo.sqlite")
            with patch.dict(os.environ,{"RELAY_SHADOW_ASYNC":"0"}):
                first=demo_scenario.load_samples(db)
                lc.approve(db,first[0]["id"],"billing","Operator")
                lc.resolve(db,first[0]["id"],"Done")
                second=demo_scenario.load_samples(db)
            self.assertEqual(first,second)
            self.assertEqual(lc.summary(db),{"pending":2,"routed":0,"resolved":1,"notifications_queued":1})
            with closing(lc.connect(db)) as conn:
                self.assertEqual(conn.execute("SELECT count(*) FROM intake_receipts").fetchone()[0],3)
                self.assertEqual(conn.execute("SELECT count(*) FROM case_events").fetchone()[0],5)

if __name__=="__main__":
    unittest.main()
