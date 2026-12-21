import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import lifecycle as lc
import public_demo
import delivery
import crm_sync

class PublicDemoTest(unittest.TestCase):
    def test_hosted_mode_auto_detection(self):
        with patch.dict(os.environ, {"RENDER":"true","RELAY_PUBLIC_DEMO":"0"}):
            self.assertTrue(public_demo.enabled())
        with patch.dict(os.environ, {"RENDER":"","RELAY_PUBLIC_DEMO":"1"}):
            self.assertTrue(public_demo.enabled())
        with patch.dict(os.environ, {"RENDER":"","RELAY_PUBLIC_DEMO":"0"}):
            self.assertFalse(public_demo.enabled())

    def test_isolation_reset_and_bounded_samples(self):
        states = [{},{}]
        try:
            a,b=[public_demo.workspace(s).path for s in states]
            self.assertNotEqual(a,b)
            self.assertEqual(public_demo.workspace(states[0]).path,a)
            with patch.dict(os.environ,{"RELAY_SHADOW_ASYNC":"1"}):
                receipts=public_demo.load_samples(a)
                self.assertEqual(receipts,public_demo.load_samples(a))
            self.assertEqual(lc.summary(a)["pending"],3)
            self.assertEqual(len(lc.shadow_predictions(a)),3)
            self.assertEqual(lc.summary(b)["pending"],0)
            with self.assertRaises(ValueError):
                public_demo.submit_sample(a,"arbitrary real customer message")
            public_demo.reset(states[0])
            self.assertFalse(Path(a).exists())
            self.assertEqual(lc.summary(b)["pending"],0)
            new=public_demo.workspace(states[0]).path
            self.assertNotEqual(a,new)
            self.assertEqual(lc.summary(new)["pending"],0)
        finally:
            for state in states:
                public_demo.reset(state)

    def test_mocks_ignore_real_endpoint_config(self):
        state={}
        try:
            db=public_demo.workspace(state).path
            case=public_demo.submit_sample(db,"billing")["id"]
            lc.approve(db,case,"billing","Demo operator")
            lc.resolve(db,case,public_demo.RESOLUTIONS[0])
            with patch.dict(os.environ,{"RELAY_CRM_URL":"https://invalid.example","RELAY_WEBHOOK_URL":"https://invalid.example"}), \
                 patch("urllib.request.build_opener",side_effect=AssertionError("Unexpected network call")):
                self.assertEqual(public_demo.mock_notification(db,case),"accepted")
                self.assertTrue(public_demo.mock_crm(db,case).startswith("mock-crm-"))
                self.assertEqual(delivery.receipts(db)[0]["status"],"accepted")
                self.assertTrue(crm_sync.records(db)[0]["external_id"].startswith("mock-crm-"))
        finally:
            public_demo.reset(state)
