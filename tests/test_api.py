import unittest,tempfile,os
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app
from triage import ingest
from crm_adapter import export_reviewed
from pathlib import Path
class TestAPI(unittest.TestCase):
    def test_flow(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"FDE_API_TOKEN":"test-token","FDE_DB":str(Path(d)/"db.sqlite")}):
            c=TestClient(app); h={"Authorization":"Bearer test-token"}
            ingest(os.environ["FDE_DB"],"sample.csv")
            self.assertEqual(c.get("/health").status_code,200)
            self.assertEqual(c.get("/v1/tickets").status_code,401)
            self.assertEqual(c.post("/v1/classify",headers=h,json={"message":"refund"}).json()["category"],"billing")
            self.assertEqual(c.post("/v1/tickets/1/review",headers=h,json={"category":"billing"}).status_code,200)
            self.assertEqual(c.post("/v1/tickets/1/review",headers=h,json={"category":"billing"}).status_code,409)
            self.assertEqual(c.get("/v1/metrics",headers=h).json()["reviewed"],1)
            self.assertEqual(export_reviewed(os.environ["FDE_DB"],Path(d)/"export.json"),1)
