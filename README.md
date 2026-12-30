# 🌾 RiceGuard AI — Rice Plant Disease Detection

RiceGuard AI is a computer vision application that uses an existing trained Roboflow model to analyze rice leaf images. It combines image-based predictions with a responsive crop health workspace, scan history, analytics and general disease management guidance.

## 🌐 Live Demo

- **Live Application:** [Launch RiceGuard AI](https://riceguard-ai-6p7d.onrender.com/)
- **GitHub Repository:** [View Source Code](https://github.com/tharuntharun2250-ship-it/RiceGuard-AI)

The free hosted service may take a moment to wake up.

## ✨ Features

- Secure account registration, login and logout with hashed passwords and HTTP-only session cookies
- Upload a JPEG, PNG or WebP rice leaf image, or select an original dataset image
- Integrates with the existing hosted rice leaf disease model, version 4
- Display the highest-confidence returned detection, all returned detections and bounding boxes when available
- General disease reference information and next-step guidance
- Private scan history, delete records and export CSV
- Download individual detection reports
- Analytics derived from actual saved scans rather than fabricated demo metrics
- Gallery containing all 201 original rice images
- Responsive desktop and mobile interface

## Model classes

- Bacterial Leaf Blight
- Brown Spot
- Leaf Blast Disease
- Sheath Blight
- Healthy Leaf

## 🛠️ Technologies

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| FastAPI | Backend and REST API |
| HTML, CSS, JavaScript | Responsive frontend |
| Roboflow Hosted API | Existing model inference |
| Pillow | Image validation and preparation |
| SQLite | Account sessions and scan history |
| HTTPX | Hosted API requests |

## Dataset

The repository includes 201 JPEG files supplied by the project owner, originally inside `RICE/train/images/`. They are retained byte-for-byte in `dataset/images/`. `dataset/manifest.json` contains their filenames and SHA-256 digests.

The supplied archive included no annotation files, model weights, training logs or model evaluation metrics. The hosted model ID is `rice-leaf-disease-vzawu/4`. This application integrates that existing model; it does not independently retrain it. Dataset class balance, train/test splits, accuracy, recall and mAP are not reported because they were not provided.

## 🚀 Local setup (Windows)

Prerequisite: Python 3.11 or newer, with Python added to PATH.

1. Extract the project folder.
2. Open the folder in VS Code and open its terminal.
3. Install dependencies:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

4. Configure the model by copying `.env.example` to `.env`, then replace the placeholder with your own Roboflow key. If you received the private local bundle, the existing key is already configured. Never commit the real key to GitHub.
5. Start the application:

```powershell
.venv\Scripts\python.exe -m uvicorn app:app --reload
```

Open http://127.0.0.1:8000/ in your browser. Register a local account, upload a rice leaf image, and select **Analyze image**.

On macOS/Linux, use `.venv/bin/python` instead of `.venv\Scripts\python.exe`.

## Testing

```bash
python -m unittest discover -s tests -v
```

Tests cover authentication, account-specific history, prediction handling, invalid images, upstream failure and exports using mocked model responses. They do not validate the accuracy or availability of the live model.

## Deployment

The app serves both its frontend and API from one Python service.

- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
- Environment variables: `ROBOFLOW_API_KEY`, `ROBOFLOW_MODEL_ID=rice-leaf-disease-vzawu/4`, `ROBOFLOW_API_URL=https://serverless.roboflow.com`, `SECURE_COOKIES=true`.
- For durable accounts and history, configure `DATA_DIR` to a mounted persistent disk. Without persistent storage, SQLite data may be lost after a restart or redeploy.
- Application API documentation is available at `/api/docs`.

This project is designed for a small portfolio demonstration. For wider public use, add email verification, comprehensive abuse protection, stronger shared quotas, backed-up persistent database storage and production monitoring.

## Responsible AI

This application provides AI-assisted screening, not a definitive crop diagnosis. A confidence score represents the model's confidence in an individual prediction and is not its measured accuracy. A missing detection does not establish that a leaf is healthy. Consult agricultural extension professionals before taking disease management action.

Uploaded images are sent to the hosted model for analysis; the app stores result metadata rather than uploaded image files.

## Author

**Tharun P** — B.Sc. Computer Science, Vellore Institute of Technology (VIT).
