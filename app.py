"""RiceGuard AI: same trained Roboflow model, modern API and local workspace."""
import base64
import csv
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent
for line in (ROOT / ".env").read_text().splitlines() if (ROOT / ".env").exists() else []:
    if line.strip() and not line.startswith("#") and "=" in line:
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())
MODEL = os.getenv("ROBOFLOW_MODEL_ID", "rice-leaf-disease-vzawu/4")
API_URL = os.getenv("ROBOFLOW_API_URL", "https://serverless.roboflow.com").rstrip("/")
API_KEY = os.getenv("ROBOFLOW_API_KEY", "")
DATA = Path(os.getenv("DATA_DIR", str(ROOT / "data")))
if not DATA.is_absolute():
    DATA = ROOT / DATA
DATA.mkdir(parents=True, exist_ok=True)
DB = DATA / "riceguard.sqlite3"
COOKIE = "riceguard_session"
SECURE = os.getenv("SECURE_COOKIES", "false").lower() == "true"
MAX_BYTES = 8 * 1024 * 1024
GLOBAL_SCAN_LIMIT = int(os.getenv("GLOBAL_SCAN_LIMIT", "100"))
Image.MAX_IMAGE_PIXELS = 24_000_000
IMAGES = sorted((ROOT / "dataset/images").glob("*.jpg"))
DISEASES = {
    "Bacterial Leaf Blight": {"summary": "A bacterial disease associated with yellowing and drying leaf margins.", "action": "Inspect nearby plants, record field conditions and consult a local agricultural extension specialist about resistant varieties and field sanitation."},
    "Brown Spot": {"summary": "Brown lesions may indicate fungal disease or nutrient stress.", "action": "Check crop nutrition and water management. Ask an agronomist to distinguish disease from other causes before selecting a treatment."},
    "Leaf Blast Disease": {"summary": "A fungal disease often associated with spindle-shaped leaf lesions.", "action": "Inspect the crop and discuss resistant varieties, balanced nutrition and locally recommended disease management with an extension specialist."},
    "Sheath Blight": {"summary": "A fungal disease that commonly affects leaf sheaths and dense canopies.", "action": "Inspect lower sheaths and field density; seek confirmation and locally approved management advice."},
    "Healthy Leaf": {"summary": "The model identified a healthy-leaf class in the submitted image.", "action": "Continue monitoring the crop. An image prediction does not establish that the whole plant or field is disease-free."},
}
@contextmanager
def db():
    connection = sqlite3.connect(DB, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()

with db() as conn:
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, user_id INTEGER REFERENCES users(id), expires INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS scans (id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), filename TEXT NOT NULL, label TEXT NOT NULL, confidence REAL, detections TEXT NOT NULL, created_at INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS attempts (user_id INTEGER REFERENCES users(id), created_at INTEGER NOT NULL);
    """)

app = FastAPI(title="RiceGuard AI", version="1.0.0", docs_url="/api/docs", redoc_url=None)
app.mount("/assets", StaticFiles(directory=ROOT / "static"), name="assets")
app.mount("/dataset/images", StaticFiles(directory=ROOT / "dataset/images"), name="dataset")

class Credentials(BaseModel):
    email: str
    password: str
    name: str = ""

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    result = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1)
    return salt + ":" + result.hex()

def current_user(request, required=True):
    token = request.cookies.get(COOKIE, "")
    with db() as conn:
        user = conn.execute("SELECT users.id, users.name, users.email FROM sessions JOIN users ON users.id=sessions.user_id WHERE token_hash=? AND expires>?", (digest(token), int(time.time()))).fetchone()
    if user is None and required:
        raise HTTPException(401, "Sign in to scan an image or view your saved results.")
    return dict(user) if user else None

def set_session(response, user_id):
    token = secrets.token_urlsafe(32)
    with db() as conn:
        conn.execute("DELETE FROM sessions WHERE expires<=?", (int(time.time()),))
        conn.execute("INSERT INTO sessions VALUES(?,?,?)", (digest(token), user_id, int(time.time()) + 86400 * 7))
    response.set_cookie(COOKIE, token, httponly=True, secure=SECURE, samesite="strict", max_age=86400*7)

@app.get("/")
def home():
    return FileResponse(ROOT / "static/index.html")

@app.get("/api/status")
def status():
    return {"model": MODEL, "configured": bool(API_KEY and API_KEY != "YOUR_ROBOFLOW_API_KEY"), "dataset_count": len(IMAGES), "classes": list(DISEASES)}

@app.get("/api/me")
def me(request: Request):
    return {"user": current_user(request, False)}

@app.post("/api/register")
def register(data: Credentials, response: Response):
    email, name = data.email.strip().lower(), data.name.strip()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 254 or not 2 <= len(name) <= 80:
        raise HTTPException(400, "Enter a valid name and email address.")
    if not 8 <= len(data.password) <= 128:
        raise HTTPException(400, "Password must contain 8–128 characters.")
    password_hash = hash_password(data.password)
    try:
        with db() as conn:
            user_id = conn.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)", (name, email, password_hash)).lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(409, "An account already exists with this email.")
    set_session(response, user_id)
    return {"user": {"id": user_id, "name": name, "email": email}}

@app.post("/api/login")
def login(data: Credentials, response: Response):
    if len(data.password) > 128 or len(data.email) > 254:
        raise HTTPException(400, "Invalid credentials.")
    with db() as conn:
        user = conn.execute("SELECT * FROM users WHERE email=?", (data.email.strip().lower(),)).fetchone()
    if not user or not hmac.compare_digest(hash_password(data.password, user["password"].split(":")[0]), user["password"]):
        raise HTTPException(401, "Invalid email or password.")
    set_session(response, user["id"])
    return {"user": {"id": user["id"], "name": user["name"], "email": user["email"]}}

@app.post("/api/logout")
def logout(request: Request, response: Response):
    with db() as conn:
        conn.execute("DELETE FROM sessions WHERE token_hash=?", (digest(request.cookies.get(COOKIE, "")),))
    response.delete_cookie(COOKIE, secure=SECURE, samesite="strict", httponly=True)
    return {"ok": True}

@app.get("/api/dataset")
def dataset(offset: int = 0, limit: int = 24):
    offset, limit = max(0, offset), max(1, min(48, limit))
    return {"count": len(IMAGES), "images": [{"name": p.name, "url": "/dataset/images/" + p.name} for p in IMAGES[offset:offset+limit]]}

def prepare_image(raw):
    try:
        with Image.open(io.BytesIO(raw)) as opened:
            if opened.format not in ("JPEG", "PNG", "WEBP"):
                raise ValueError("Unsupported image")
            image = ImageOps.exif_transpose(opened).convert("RGB")
            image.thumbnail((1600, 1600))
            buffer = io.BytesIO()
            image.save(buffer, "JPEG", quality=90)
            return buffer.getvalue(), image.size
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(400, "Choose a valid JPEG, PNG or WebP image.")

def infer(image):
    if not API_KEY or API_KEY == "YOUR_ROBOFLOW_API_KEY":
        raise HTTPException(503, "Model credentials are not configured. Add your Roboflow key on the server.")
    # The original model is unchanged. This uses the documented hosted API.
    try:
        response = httpx.post(f"{API_URL}/{MODEL}", content=base64.b64encode(image), headers={"Authorization": f"Bearer {API_KEY}", "Content-Type":"application/x-www-form-urlencoded"}, timeout=45)
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict) or not isinstance(result.get("predictions"), list):
            raise ValueError("Invalid inference response")
        return result
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, f"Roboflow returned HTTP {exc.response.status_code}. Check model access, key and usage quota.")
    except (httpx.RequestError, ValueError):
        raise HTTPException(502, "Could not reach the model service or read its response. Please try again.")

def normalize(result):
    predictions = []
    for p in result.get("predictions", []):
        if not isinstance(p, dict):
            continue
        try:
            confidence = float(p["confidence"])
            if not 0 <= confidence <= 1:
                continue
            item = {"label": str(p["class"])[:100], "confidence": confidence}
            if all(k in p for k in ("x", "y", "width", "height")):
                box = [float(p[k]) for k in ("x", "y", "width", "height")]
                if all(abs(v) < 1e6 for v in box):
                    item["box"] = box
            predictions.append(item)
        except (TypeError, KeyError, ValueError):
            continue
    return sorted(predictions, key=lambda p: p["confidence"], reverse=True)

def advisory(label):
    key = label.lower().replace("_"," ").replace("-"," ")
    for name, info in DISEASES.items():
        if name.lower() == key:
            return info
    return {"summary": "No verified disease information is available for this label.", "action": "Seek expert confirmation before taking action."}

@app.post("/api/predict")
async def predict(request: Request, file: UploadFile = File(...)):
    user = current_user(request)
    raw = await file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "Image must be smaller than 8 MB.")
    image, size = prepare_image(raw)
    now = int(time.time())
    with db() as conn:
        conn.execute("DELETE FROM attempts WHERE created_at<?", (now - 3600,))
        if conn.execute("SELECT COUNT(*) FROM attempts").fetchone()[0] >= GLOBAL_SCAN_LIMIT:
            raise HTTPException(429, "The workspace scan limit has been reached. Try again later.")
        if conn.execute("SELECT COUNT(*) FROM attempts WHERE user_id=?", (user["id"],)).fetchone()[0] >= 10:
            raise HTTPException(429, "Hourly scan limit reached. Try again later.")
        conn.execute("INSERT INTO attempts VALUES(?,?)", (user["id"], now))
    from starlette.concurrency import run_in_threadpool
    result = await run_in_threadpool(infer, image)
    detections = normalize(result)
    top = detections[0] if detections else {"label":"No detection", "confidence":None}
    filename = Path(file.filename or "image.jpg").name[:150]
    with db() as conn:
        scan_id = conn.execute("INSERT INTO scans(user_id,filename,label,confidence,detections,created_at) VALUES(?,?,?,?,?,?)", (user["id"], filename, top["label"], top["confidence"], json.dumps(detections), now)).lastrowid
    return {"id": scan_id, "filename": filename, "label": top["label"], "confidence": top["confidence"], "detections": detections, "image_size":list(size), "created_at": now, "advisory": advisory(top["label"]) if detections else {"summary":"No detections were returned by the model.", "action":"Try a clearer image of the affected leaf. No detection does not imply a healthy crop."}}

def scan_rows(user_id):
    with db() as conn:
        rows = conn.execute("SELECT id, filename, label, confidence, detections, created_at FROM scans WHERE user_id=? ORDER BY id DESC", (user_id,)).fetchall()
    return [dict(row) | {"detections": json.loads(row["detections"])} for row in rows]

@app.get("/api/history")
def history(request: Request):
    return {"scans": scan_rows(current_user(request)["id"])}

@app.delete("/api/history/{scan_id}")
def delete_scan(scan_id: int, request: Request):
    with db() as conn:
        changed = conn.execute("DELETE FROM scans WHERE id=? AND user_id=?", (scan_id, current_user(request)["id"])).rowcount
    if not changed:
        raise HTTPException(404, "Scan not found.")
    return {"ok":True}

@app.get("/api/export")
def export(request: Request):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date (UTC)", "File", "Model label", "Confidence (%)", "Detections"])
    for row in scan_rows(current_user(request)["id"]):
        filename = row["filename"]
        if filename.startswith(("=", "+", "-", "@", "\t", "\r")):
            filename = "'" + filename
        label = row["label"]
        if label.startswith(("=", "+", "-", "@", "\t", "\r")):
            label = "'" + label
        writer.writerow([time.strftime("%Y-%m-%d %H:%M",time.gmtime(row["created_at"])), filename, label, round(row["confidence"]*100,2) if row["confidence"] is not None else "", len(row["detections"])])
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv; charset=utf-8", headers={"Content-Disposition":"attachment; filename=riceguard-scan-history.csv"})

@app.get("/api/diseases")
def diseases():
    return DISEASES
