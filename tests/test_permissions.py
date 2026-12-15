import os,tempfile,unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app

class PermissionTest(unittest.TestCase):
    def test_scopes(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"FDE_DB":os.path.join(d,"test.sqlite"),"FDE_API_TOKEN":"admin","FDE_INTAKE_TOKEN":"intake","FDE_OPERATOR_TOKEN":"operator","FDE_REPORT_TOKEN":"report"}):
            client=TestClient(app)
            def h(token): return {"Authorization":"Bearer "+token}
            self.assertEqual(client.get("/v2/cases",headers=h("intake")).status_code,403)
            self.assertEqual(client.post("/v2/cases",headers=h("report"),json={"message":"refund"}).status_code,403)
            response=client.post("/v2/cases",headers=h("intake"),json={"message":"refund"})
            self.assertEqual(response.status_code,201)
            self.assertEqual(client.get("/v2/cases",headers=h("operator")).status_code,200)
            self.assertEqual(client.get("/v2/metrics",headers=h("report")).status_code,200)
            self.assertEqual(client.get("/v2/metrics",headers=h("unknown")).status_code,401)
            self.assertEqual(client.get("/v2/cases",headers=h("admin")).status_code,200)
            with patch.dict(os.environ,{"FDE_REPORT_TOKEN":"admin"}):
                self.assertEqual(client.get("/v2/metrics",headers=h("admin")).status_code,503)
