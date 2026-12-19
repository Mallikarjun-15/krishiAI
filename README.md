# KrishiAI: Multilingual Multi-Agent AI Agriculture Assistant

KrishiAI is a full-stack, multi-agent AI agriculture platform built with **React + Vite + Tailwind CSS**, **Flask + Pydantic**, **LangGraph + LangChain + Google Gemini**, **TensorFlow EfficientNetB0**, **Scikit-learn Random Forest**, **ChromaDB RAG**, **Whisper STT + gTTS**, **Open-Meteo**, **APScheduler**, and **MongoDB Atlas**.

---

## Key Capabilities

1. **Agent 1 — Crop Disease Detection & Treatment Recommendation (`EfficientNetB0`)**
   - Trained with transfer learning on 16 real PlantVillage leaf disease & healthy classes (Tomato, Potato, Corn/Maize, Bell Pepper, Grape).
   - Validates file format & size, flags low-confidence or unknown/unsupported images, pairs predictions with a verified treatment & IPM knowledge base, and generates downloadable PDF reports.
   - Exposes full evaluation metrics (Accuracy, Precision, Recall, F1-score, Confusion Matrix, Training/Validation graphs).

2. **Agent 2 — Weather Intelligence Agent (`Open-Meteo API`)**
   - Supports village/city/district search and browser GPS coordinates.
   - Displays temperature, humidity, rainfall, wind speed, 7-day forecast, irrigation guidance, cautious spraying safety checks, and severe weather alerts with data retrieval timestamps.

3. **Agent 3 — Soil & Crop Recommendation Agent (`Random Forest Classifier`)**
   - Trained on the 22-crop `Crop_recommendation.csv` dataset (`N`, `P`, `K`, `pH`, `temperature`, `humidity`, `rainfall`).
   - Returns top-3 indicative crops with probability scores, verified cultivation reference, explicit indicative disclaimers, and downloadable PDF reports.

4. **Agent 4 — Government Schemes & Daily Updates Agent (`ChromaDB RAG + APScheduler`)**
   - Answers eligibility, benefits, document, and application questions grounded in official Indian portals (`agriwelfare.gov.in`, `myscheme.gov.in`, `pmkisan.gov.in`, `pmfby.gov.in`, `raitamitra.karnataka.gov.in`) with source citations.
   - Daily 8:00 AM IST background monitor (also runnable as a standalone worker) checks permitted portals respecting `robots.txt`, deduplicates via SHA-256 content hashes, generates multilingual summaries (`en`, `hi`, `kn`), stores verified notices in MongoDB, and surfaces them in the Notification Center and Admin Monitoring Dashboard.

5. **KrishiAI Gemini AI Chatbot & Multilingual Voice Assistant**
   - Central **LangGraph** orchestrator (`input_processing` → `language_detection` → `intent_classification` → parallel agent routing → `result_aggregation` → `response_generation` with `MemorySaver` checkpointing).
   - Supports **English**, **Kannada (ಕನ್ನಡ)**, and **Hindi (हिंदी)** text, image attachment, Whisper voice input (`faster-whisper`), and gTTS voice playback.

---

## Setup Instructions

### 1. Environment Variables
Copy `.env.example` to `.env` and fill in your credentials:
```bash
cp .env.example .env
```
Required keys for full live AI & persistence:
- `GEMINI_API_KEY` — Google Gemini API key
- `MONGODB_URI` — MongoDB Atlas connection string (or local MongoDB URI)
- `JWT_SECRET_KEY` — Strong random secret for JWT signing

### 2. Backend Setup & ML Training
```bash
pip install -r backend/requirements.txt

# Train & evaluate Crop Recommendation Random Forest
python backend/ml/train_crop.py

# Download PlantVillage subset (if not already present) & train EfficientNetB0
python backend/ml/download_plantvillage.py
python backend/ml/train_disease.py

# Seed MongoDB schemes & ChromaDB vectors (and optional admin user)
python backend/database/seed.py --admin-email admin@krishiai.local --admin-password YourStrongPassword

# Start Flask API server
python backend/app.py
```

### 3. Standalone Daily Government Monitor Worker (Optional for Production)
```bash
python backend/monitoring/scheduler.py --worker
# Or run a single check once:
python backend/monitoring/scheduler.py --run-once
```

### 4. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### 5. Running Tests
```bash
pytest backend/tests/test_krishiai.py -v
```
