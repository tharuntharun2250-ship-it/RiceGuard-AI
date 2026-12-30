# Publishing RiceGuard AI

## GitHub

Create a new empty public repository named `RiceGuard-AI` in your intended GitHub account. Do not upload the private ZIP file or .env. The app includes a .gitignore so the key, database and local virtual environment are not committed.

From the extracted folder, in the VS Code terminal:

```powershell
git init
git add .
git status
git commit -m "Publish RiceGuard AI rice disease detection project"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/RiceGuard-AI.git
git push -u origin main
```

Before committing, check the status output and confirm .env is not staged. Replace YOUR-USERNAME with the account where the repository was created.

GitHub description: AI-powered rice leaf disease detection application integrating a trained Roboflow model, secure accounts, scan history, analytics and an original image dataset.

Suggested topics: python, fastapi, roboflow, computer-vision, agriculture, rice, disease-detection, image-processing, sqlite.

## Live deployment

Create a Python Web Service on Render from this repo. Choose the commands and environment configuration in README.md. Keep the model key in the service environment variable settings. If you don't configure a persistent disk, account and scan data can disappear on redeploy. Test registration, prediction and reports against the deployed URL before sharing it.

## LinkedIn project

Title: RiceGuard AI — Rice Plant Disease Detection System

Description:
RiceGuard AI is a computer vision application integrating an existing trained Roboflow model to screen rice leaf images for possible disease patterns. It includes secure authentication, image upload, model predictions with confidence scores, scan history, analytics, downloadable reports and a gallery of 201 original rice images. Built with Python, FastAPI, Roboflow, Pillow, SQLite, HTML, CSS and JavaScript.

Skills: Python, Computer Vision, REST APIs, FastAPI, Image Processing, SQLite, JavaScript.

Add the real GitHub repository URL and verified live deployment URL when available.

## LinkedIn announcement

Excited to share RiceGuard AI, a computer vision project focused on rice plant disease detection. 🌾

The application integrates a trained Roboflow model with a responsive workspace for leaf image analysis, prediction confidence, secure accounts, scan history, analytics and downloadable reports. It also preserves an original collection of 201 rice images.

This project helped me explore how computer science and AI can be applied to agricultural challenges. Model results are designed for screening and are not a substitute for expert crop diagnosis.

Tech stack: Python | FastAPI | Roboflow | Pillow | SQLite | HTML, CSS & JavaScript

GitHub: [Add verified repository link]

#ComputerScience #ComputerVision #Python #FastAPI #Roboflow #AgriTech #PortfolioProject

## Portfolio card

Title: RiceGuard AI
Category: AI · Computer Vision · Agriculture
Description: Rice leaf disease screening application using an existing hosted Roboflow model, with image analysis, private scan history, analytics, downloadable reports and 201 original dataset images.
Technologies: Python, FastAPI, Roboflow, SQLite, JavaScript
Links: GitHub and live demo (add only after verifying).

## Résumé bullet

Developed a rice leaf disease screening application integrating a trained Roboflow model with a FastAPI backend, responsive user interface, secure authentication, scan history and downloadable prediction reports; preserved 201 original dataset images.
