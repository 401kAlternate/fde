import os
import tempfile
import unittest
from unittest.mock import Mock,patch
from contextlib import closing
import lifecycle as lc
import decision_provenance as p

class ProvenanceTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.db=os.path.join(d.name,"case.sqlite")
        self.env=patch.dict(os.environ,{"OPENAI_MODEL":"synthetic-model","OPENAI_API_KEY":"secret-test-value"})
        self.env.start()
        self.addCleanup(self.env.stop)
        lc.intake(self.db,"a","Private synthetic refund text")
        lc.intake(self.db,"b","login error")

    def test_consent_and_pending_before_network(self):
        provider=Mock(return_value="general")
        with self.assertRaises(ValueError): p.generate(self.db,"a",provider=provider)
        lc.approve(self.db,"b","technical")
        with self.assertRaises(ValueError): p.generate(self.db,"b",consent=True,provider=provider)
        provider.assert_not_called()

    def test_persistence_human_override_and_data_minimization(self):
        row=p.generate(self.db,"a",consent=True,provider=lambda _: "technical")
        self.assertEqual(row["source"],"ai")
        self.assertEqual(lc.get(self.db,"a")["status"],"pending")
        self.assertEqual(p.suggestions(self.db,"a"),[row])
        lc.approve(self.db,"a","billing","Operator",suggestion_id=row["suggestion_id"])
        decision=p.decisions(self.db)[0]
        self.assertEqual((decision["rule_prediction"],decision["suggested_category"],decision["reviewed_category"]),("billing","technical","billing"))
        self.assertEqual(p.metrics(self.db)["ai_review_agreement"],0)
        self.assertNotIn("Private synthetic refund text",repr(p.suggestions(self.db)))
        self.assertNotIn("secret-test-value",repr(p.suggestions(self.db)))

    def test_fallback_and_unlinked_reviews(self):
        provider=Mock(side_effect=TimeoutError)
        row=p.generate(self.db,"a",consent=True,provider=provider,sleep=lambda _:None)
        self.assertEqual((row["source"],row["attempts"],row["category"]),("rules",2,"billing"))
        lc.approve(self.db,"a","billing",suggestion_id=row["suggestion_id"])
        lc.approve(self.db,"b","technical")
        stats=p.metrics(self.db)
        self.assertEqual((stats["reviews"],stats["fallbacks"],stats["linked_suggestion_reviews"]),(2,1,1))
        self.assertIsNone(stats["ai_review_agreement"])

    def test_cross_case_and_transaction_rollback(self):
        row=p.generate(self.db,"a",consent=True,provider=lambda _: "billing")
        with self.assertRaises(ValueError): lc.approve(self.db,"b","billing",suggestion_id=row["suggestion_id"])
        with self.assertRaises(ValueError): lc.approve(self.db,"a","billing"," ",suggestion_id=row["suggestion_id"])
        self.assertEqual(lc.get(self.db,"a")["status"],"pending")
        self.assertEqual(lc.get(self.db,"b")["status"],"pending")
        self.assertEqual(p.decisions(self.db),[])
        lc.approve(self.db,"a","billing",suggestion_id=row["suggestion_id"])
        with self.assertRaises(ValueError): lc.approve(self.db,"a","general")
        self.assertEqual(len(p.decisions(self.db)),1)

    def test_completed_after_concurrent_review_unlinked(self):
        def provider(_):
            lc.approve(self.db,"a","billing")
            return "general"
        row=p.generate(self.db,"a",consent=True,provider=provider)
        self.assertEqual(row["category"],"general")
        self.assertIsNone(p.decisions(self.db)[0]["suggestion_id"])
        self.assertEqual(p.metrics(self.db)["linked_suggestion_reviews"],0)

    def test_multiple_suggestions_link_exact_one(self):
        first=p.generate(self.db,"a",consent=True,provider=lambda _: "general")
        second=p.generate(self.db,"a",consent=True,provider=lambda _: "billing")
        lc.approve(self.db,"a","general",suggestion_id=first["suggestion_id"])
        self.assertEqual(p.decisions(self.db)[0]["suggestion_id"],first["suggestion_id"])
        self.assertNotEqual(first["suggestion_id"],second["suggestion_id"])
