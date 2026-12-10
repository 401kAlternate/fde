import unittest,tempfile,subprocess,sys,json,os
from pathlib import Path
class DeploymentSmoke(unittest.TestCase):
    def test_cli_customer_onboarding(self):
        with tempfile.TemporaryDirectory() as d:
            db=str(Path(d)/"pilot.sqlite")
            def run(*args):
                p=subprocess.run([sys.executable,"app.py","--db",db,*args],capture_output=True,text=True,check=True,timeout=20)
                return json.loads(p.stdout)
            self.assertEqual(run("ingest","sample.csv")["inserted"],3)
            self.assertEqual(run("ingest","sample.csv")["inserted"],0)
            self.assertEqual(len(run("queue")),3)
            run("review","1","billing")
            self.assertEqual(run("metrics")["reviewed"],1)
            self.assertEqual(run("evaluate","evaluation.csv")["correct"],9)
