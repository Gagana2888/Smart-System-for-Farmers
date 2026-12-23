# 🌾 Smart System for Farmers

A multilingual (English & Kannada) agriculture assistance platform with a **Streamlit** frontend, **Starlette + Uvicorn** backend API, **SQLite** database, **Random Forest** crop recommendation model, and **YOLO** kiosk person-detection greeting.

---

## Project Structure

```text
Farming System/
├── backend/              # Starlette REST API, routers, schemas, and domain services
├── frontend/             # Streamlit UI, styles, translations, API client, and views
├── database/             # SQLite setup and scheme seeding
├── ml/                   # Crop ML training script and saved model weights
├── data/                 # Dataset (Crop_recommendation.csv), schemes.json, SQLite DB
├── assets/audio/         # Welcome and report MP3 files
├── tests/                # Automated unittest suite
├── .env.example          # Environment variable template
├── requirements.txt      # Python dependencies
└── README.md             # Setup and run instructions
```

---

## Setup & Installation

1. Open PowerShell in the project root folder:
   ```powershell
   cd "c:\Users\gagan\OneDrive\Documents\Farming System"
   ```

2. (If setting up on a fresh machine) Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

3. Configure your OpenWeather API key:
   - Copy `.env.example` to `.env` and set `OPENWEATHER_API_KEY=...`
   - *(If you already have `.streamlit/secrets.toml` with `[openweathermap] api_key`, the backend also reads it automatically as a fallback.)*

4. Train the Random Forest crop model (already generated in `ml/models/crop_model.pkl`, re-run anytime with):
   ```powershell
   python -m ml.train_crop_model
   ```

---

## How to Run the Application

Open **two terminals** inside `c:\Users\gagan\OneDrive\Documents\Farming System`:

### Terminal 1 — Start the Backend API Server
```powershell
uvicorn backend.main:app --reload --port 8000
```
- Health check URL: `http://127.0.0.1:8000/health`

### Terminal 2 — Start the Frontend UI
```powershell
streamlit run frontend/app.py
```
- Web application: `http://localhost:8501`

---

## Running Automated Tests

```powershell
python -m unittest discover -s tests -v
```
