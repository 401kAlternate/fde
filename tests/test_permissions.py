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
            key=response.json()["id"]
            url=f"/v2/cases/{key}/shadow"
            self.assertEqual(client.get(url,headers=h("intake")).status_code,403)
            self.assertEqual(client.get(url,headers=h("report")).status_code,403)
            self.assertEqual(client.get(url).status_code,401)
            shadow=client.get(url,headers=h("operator"))
            self.assertEqual(shadow.status_code,200)
            self.assertEqual(shadow.json()["model_version"],"tfidf-centroid-v2.0")
            self.assertIsNotNone(shadow.json()["category"])
            self.assertEqual(client.get("/v2/cases/missing/shadow",headers=h("operator")).status_code,404)
            self.assertEqual(client.get("/v2/cases",headers=h("operator")).status_code,200)
            self.assertEqual(client.get("/v2/metrics",headers=h("report")).status_code,200)
            self.assertEqual(client.get("/v2/metrics",headers=h("unknown")).status_code,401)
            self.assertEqual(client.get("/v2/cases",headers=h("admin")).status_code,200)
            with patch.dict(os.environ,{"FDE_REPORT_TOKEN":"admin"}):
                self.assertEqual(client.get("/v2/metrics",headers=h("admin")).status_code,503)

    def test_async_queue_scopes(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"FDE_DB":os.path.join(d,"test.sqlite"),"FDE_API_TOKEN":"admin","FDE_INTAKE_TOKEN":"intake","FDE_OPERATOR_TOKEN":"operator","FDE_REPORT_TOKEN":"report","RELAY_SHADOW_ASYNC":"1"}):
            from shadow_worker import run_once
            client=TestClient(app)
            def h(token): return {"Authorization":"Bearer "+token}
            result=client.post("/v2/cases",headers=h("intake"),json={"message":"refund"})
            self.assertEqual(result.status_code,201)
            key=result.json()["id"]
            url=f"/v2/cases/{key}/shadow-job"
            self.assertEqual(client.get(url,headers=h("intake")).status_code,403)
            self.assertEqual(client.get(url,headers=h("operator")).json()["status"],"queued")
            self.assertEqual(client.get("/v2/jobs/shadow",headers=h("operator")).status_code,403)
            self.assertEqual(client.get("/v2/jobs/shadow",headers=h("report")).json()["queued"],1)
            self.assertEqual(run_once(os.environ["FDE_DB"]),"succeeded")
            self.assertEqual(client.get(url,headers=h("operator")).json()["status"],"succeeded")
            self.assertEqual(client.get(f"/v2/cases/{key}/shadow",headers=h("operator")).status_code,200)
