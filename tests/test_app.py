"""Offline tests with a mocked hosted prediction. No API quota is consumed."""
import tempfile
import os
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient

temp = tempfile.TemporaryDirectory()
os.environ["DATA_DIR"] = temp.name
os.environ["SECURE_COOKIES"] = "false"
import app

class RiceGuardTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app.app)
        self.email = f"user-{os.urandom(5).hex()}@example.com"
        self.user = {"name":"Test User","email":self.email,"password":"longtestpassword"}

    def register(self):
        r=self.client.post("/api/register",json=self.user)
        self.assertEqual(r.status_code,200)
        self.assertIn("HttpOnly",r.headers["set-cookie"])
        return r.json()["user"]

    def test_status_dataset_and_ui(self):
        self.assertEqual(self.client.get("/").status_code,200)
        r=self.client.get("/api/status").json()
        self.assertEqual(r["dataset_count"],201)
        self.assertNotIn("api_key",r)
        sample=self.client.get("/api/dataset?limit=1").json()["images"][0]
        self.assertEqual(self.client.get(sample["url"]).status_code,200)

    def test_auth_and_password_hash(self):
        user=self.register()
        self.assertEqual(self.client.get("/api/me").json()["user"]["id"],user["id"])
        with app.db() as conn:
            self.assertNotEqual(conn.execute("SELECT password FROM users WHERE id=?",(user["id"],)).fetchone()[0],self.user["password"])
        self.assertEqual(self.client.post("/api/logout").status_code,200)
        self.assertEqual(self.client.get("/api/history").status_code,401)
        self.assertEqual(self.client.post("/api/login",json=self.user).status_code,200)

    def test_scan_history_export_and_account_isolation(self):
        self.register()
        image=app.IMAGES[0].read_bytes()
        mocked={"predictions":[{"class":"Brown Spot","confidence":.79,"x":50,"y":40,"width":20,"height":30},{"class":"Leaf Blast Disease","confidence":.61}]}
        with patch("app.infer",return_value=mocked):
            r=self.client.post("/api/predict",files={"file":("leaf.jpg",image,"image/jpeg")})
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()["label"],"Brown Spot")
        self.assertEqual(r.json()["confidence"],.79)
        scan_id=r.json()["id"]
        self.assertEqual(len(self.client.get("/api/history").json()["scans"]),1)
        self.assertIn("Brown Spot",self.client.get("/api/export").text)
        other=TestClient(app.app)
        other.post("/api/register",json={"name":"Other User","email":self.email+"x","password":"longtestpassword"})
        self.assertEqual(other.get("/api/history").json()["scans"],[])
        self.assertEqual(other.delete(f"/api/history/{scan_id}").status_code,404)
        self.assertEqual(self.client.delete(f"/api/history/{scan_id}").status_code,200)
        self.assertEqual(self.client.get("/api/history").json()["scans"],[])

    def test_invalid_image_and_no_detection(self):
        self.register()
        self.assertEqual(self.client.post("/api/predict",files={"file":("bad.jpg",b"bad","image/jpeg")}).status_code,400)
        with patch("app.infer",return_value={"predictions":[]}):
            r=self.client.post("/api/predict",files={"file":("leaf.jpg",app.IMAGES[0].read_bytes(),"image/jpeg")})
        self.assertEqual(r.json()["label"],"No detection")
        self.assertIsNone(r.json()["confidence"])

    def test_upstream_error(self):
        self.register()
        from fastapi import HTTPException
        with patch("app.infer",side_effect=HTTPException(502,"Model unavailable")):
            r=self.client.post("/api/predict",files={"file":("leaf.jpg",app.IMAGES[0].read_bytes(),"image/jpeg")})
        self.assertEqual(r.status_code,502)
        self.assertEqual(self.client.get("/api/history").json()["scans"],[])

if __name__=="__main__":
    unittest.main()
