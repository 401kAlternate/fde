import unittest
from datetime import datetime, timezone
from sla import measure

class SLATest(unittest.TestCase):
    def test_metrics(self):
        start="2026-01-01T00:00:00+00:00"
        cases=[{"created":start,"resolved":"2026-01-02T00:00:00+00:00","status":"resolved"},
               {"created":start,"resolved":"2026-01-02T01:00:00+00:00","status":"resolved"},
               {"created":start,"resolved":None,"status":"pending"}]
        result=measure(cases,24,datetime(2026,1,3,tzinfo=timezone.utc))
        self.assertEqual(result,{"met":1,"missed":1,"overdue":1,"open":1,"attainment":50})
        self.assertIsNone(measure([],24)["attainment"])
