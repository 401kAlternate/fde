import os,tempfile,unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app
import lifecycle as lc

class SharedAPITest(unittest.TestCase):
    def test_shared_lifecycle(self):
        with tempfile.TemporaryDirectory() as d:
            db=os.path.join(d,"relay.sqlite")
            with patch.dict(os.environ,{"FDE_DB":db,"FDE_API_TOKEN":"test-token"}):
                client=TestClient(app)
                headers={"Authorization":"Bearer test-token"}
                self.assertEqual(client.get("/v2/cases").status_code,401)
                response=client.post("/v2/cases",json={"message":"Refund my payment"},headers=headers)
                self.assertEqual(response.status_code,201)
                key=response.json()["id"]
                self.assertEqual(lc.get(db,key)["status"],"pending")
                lc.approve(db,key,"billing","Demo operator")
                self.assertEqual(client.get("/v2/cases",headers=headers).json()[0]["owner"],"Demo operator")
                response=client.post(f"/v2/cases/{key}/resolve",json={"resolution":"Refund completed"},headers=headers)
                self.assertEqual(response.status_code,200)
                self.assertEqual(lc.get(db,key)["status"],"resolved")
                self.assertEqual(client.get("/v2/metrics",headers=headers).json()["notifications_queued"],1)
                self.assertEqual(client.post(f"/v2/cases/{key}/resolve",json={"resolution":"Duplicate"},headers=headers).status_code,409)
