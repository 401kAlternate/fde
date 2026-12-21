import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import candidate_classifier as candidate
import release_gate as gate
from triage import CATEGORIES


class ReleaseGateTest(unittest.TestCase):
    def test_frozen_paired_results_and_hold(self):
        report=gate.run()
        self.assertEqual(report["decision"],"HOLD_SHADOW_ONLY")
        self.assertFalse(report["synthetic_gate_passed"])
        self.assertFalse(report["production_promotion_allowed"])
        self.assertTrue(report["human_approval_required"])
        for name,expected in [
            ("regression_v1",(60,40,56,19,3,18,1,3)),
            ("challenge_v2",(45,19,38,22,3,13,3,5))]:
            d=report["datasets"][name]
            r=d["review_replay"]
            self.assertEqual((d["samples"],d["incumbent_correct"],d["candidate_correct"],
                d["paired_corrected_errors"],d["paired_new_errors"],r["priority_slots"],
                r["fifo"]["candidate_errors_in_priority"],r["prediction_only_priority"]["candidate_errors_in_priority"]),expected)
            self.assertEqual(d["candidate_correct"]-d["incumbent_correct"],
                d["paired_corrected_errors"]-d["paired_new_errors"])
            self.assertEqual(r["total_required_reviews"],d["samples"])
            self.assertFalse(d["gate"]["passed"])
        self.assertIn("general_recall_regression",report["datasets"]["challenge_v2"]["gate"]["failures"])
        self.assertNotIn('"message"',json.dumps(report))
        self.assertEqual(report,gate.run())

    def test_capacity_boundaries_and_deterministic_no_ground_truth_ranking(self):
        d=gate.run()["datasets"]["challenge_v2"]["pairs"]
        for n in range(101):
            report=gate.replay(d,n)
            self.assertEqual(report["priority_slots"],45*n//100)
            self.assertEqual(report["total_required_reviews"],45)
        self.assertEqual(gate.replay(d,0)["prediction_only_priority"]["candidate_errors_in_priority"],0)
        self.assertEqual(gate.replay(d,100)["prediction_only_priority"]["candidate_errors_in_priority"],7)
        changed=[{**p,"expected":"billing" if p["expected"]!="billing" else "technical"} for p in d]
        self.assertEqual(gate.replay(d,30)["prediction_only_priority"]["priority_ids"],
                         gate.replay(changed,30)["prediction_only_priority"]["priority_ids"])
        for n in [-1,101,30.5,True]:
            with self.assertRaises(ValueError):
                gate.run(n)

    def test_checksum_tamper_and_missing_dataset_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            src=gate.DATASETS[0][1]
            new=Path(d)/"tampered.csv"
            new.write_bytes(src.read_bytes()+b"\n")
            new.with_suffix(".sha256").write_text(src.with_suffix(".sha256").read_text())
            with self.assertRaisesRegex(ValueError,"checksum"):
                gate.run(datasets=((gate.DATASETS[0][0],new),gate.DATASETS[1]))
        with self.assertRaisesRegex(ValueError,"Both required"):
            gate.run(datasets=gate.DATASETS[:1])

    def test_training_overlap_and_cross_dataset_overlap(self):
        with self.assertRaisesRegex(ValueError,"Overlapping"):
            gate.run(datasets=((gate.DATASETS[0][0],candidate.DEVELOPMENT),gate.DATASETS[1]))
        with self.assertRaisesRegex(ValueError,"Overlapping"):
            gate.run(datasets=((gate.DATASETS[0][0],gate.DATASETS[1][1]),gate.DATASETS[1]))

    def test_malformed_fixture_and_incompatible_model(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.csv"
            raw=b"id,message,expected_category\n1,sample,billing\n2,sample,billing\n"
            p.write_bytes(raw)
            p.with_suffix(".sha256").write_text(hashlib.sha256(raw).hexdigest())
            with self.assertRaisesRegex(ValueError,"duplicate"):
                gate.read_fixture(p)
        for patch_value in [{"margin":float("nan")},{"requires_review":False},{"version":"other"},
                            {"category":"unknown"},{"attention":"unknown"}]:
            def malformed(message):
                return {**candidate.predict(message),**patch_value}
            with self.assertRaisesRegex(ValueError,"model output"):
                gate.run(challenger=malformed)

    def test_insufficient_support_and_new_class_regression_hold(self):
        pairs=[{"id":category,"expected":category,"incumbent":category,"candidate":category,
                "attention":"standard_review","margin":0.5} for category in CATEGORIES]
        report=gate.assess(pairs)
        self.assertFalse(report["gate"]["passed"])
        self.assertTrue(all(f"{cat}_insufficient_support" in report["gate"]["failures"] for cat in CATEGORIES))
        pairs=[{**p,"id":p["id"]+str(i)} for p in pairs for i in range(30)]
        pairs[0]["candidate"]="technical" if pairs[0]["expected"]!="technical" else "billing"
        r=gate.assess(pairs)
        self.assertGreater(r["candidate_accuracy"],.95)
        self.assertFalse(r["gate"]["passed"])
        self.assertIn(f"{pairs[0]['expected']}_recall_regression",r["gate"]["failures"])

    def test_even_synthetic_pass_does_not_enable_production(self):
        label={}
        for _,path in gate.DATASETS:
            rows,_=gate.read_fixture(path)
            label.update({r["message"]:r["expected_category"] for r in rows})
        perfect=lambda m: {"category":label[m],"version":candidate.VERSION,"attention":"standard_review",
                           "margin":0.4,"requires_review":True}
        r=gate.run(incumbent=lambda m:label[m],challenger=perfect)
        self.assertTrue(r["synthetic_gate_passed"])
        self.assertEqual(r["decision"],"ELIGIBLE_FOR_CONTROLLED_SHADOW_VALIDATION")
        self.assertFalse(r["production_promotion_allowed"])
        self.assertTrue(r["human_approval_required"])
        self.assertIsNone(r["datasets"]["challenge_v2"]["review_replay"]["fifo"]["error_capture"])

    def test_offline_no_external_requests(self):
        with patch("urllib.request.build_opener",side_effect=AssertionError("Unexpected network")):
            self.assertEqual(gate.run()["decision"],"HOLD_SHADOW_ONLY")

    def test_operational_pause_preserves_intake_review_and_queue(self):
        import lifecycle as lc
        import job_queue
        import shadow_worker
        with tempfile.TemporaryDirectory() as d:
            db=str(Path(d)/"pause.sqlite")
            with patch.dict("os.environ",{"RELAY_SHADOW_PAUSED":"0"}):
                lc.intake(db,"before","refund",async_shadow=True)
            with patch.dict("os.environ",{"RELAY_SHADOW_PAUSED":"1"}), \
                 patch("candidate_classifier.predict",side_effect=AssertionError("Inference must pause")), \
                 patch("job_queue.claim",side_effect=AssertionError("Must not claim")):
                lc.intake(db,"sync","refund",async_shadow=False)
                lc.intake(db,"async","refund",async_shadow=True)
                self.assertEqual(shadow_worker.run_once(db),"paused")
                for key in ("sync","async"):
                    p=lc.shadow_predictions(db,key)[0]
                    self.assertEqual(p["attention"],"paused")
                    self.assertIsNone(p["category"])
                    self.assertEqual(job_queue.records(db,key),[])
                    lc.approve(db,key,"billing","Synthetic operator")
                    lc.resolve(db,key,"Synthetic resolution")
                self.assertEqual(job_queue.records(db,"before")[0]["attempts"],0)
            with patch.dict("os.environ",{"RELAY_SHADOW_PAUSED":"0"}):
                self.assertEqual(shadow_worker.run_once(db),"succeeded")
            self.assertEqual(lc.summary(db)["resolved"],2)
            self.assertEqual(job_queue.records(db,"before")[0]["status"],"succeeded")
