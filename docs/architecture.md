# KrishiAI System Architecture & Technical Reference

## 1. End-to-End Multi-Agent Flow

```
Farmer (React UI / Voice / Leaf Image / Soil Inputs)
  └─> Flask REST API (JWT Auth + Pydantic Validation)
        └─> LangGraph Central Orchestrator (MemorySaver Checkpointing)
              ├─> input_processing (Text / Whisper STT / Image / Soil Params)
              ├─> language_detection (en / hi / kn)
              ├─> intent_classification
              └─> Parallel Conditional Routing
                    ├─> disease_agent (EfficientNetB0 + Curated Treatment KB)
                    ├─> weather_agent (Open-Meteo Geocoding & Forecast API)
                    ├─> soil_crop_agent (RandomForestClassifier + Cultivation KB)
                    └─> government_agent (ChromaDB RAG + Official Schemes)
              └─> result_aggregation
              └─> response_generation (Gemini Flash/Pro grounded synthesis)
              └─> Optional gTTS Multilingual Audio Output
```

---

## 2. MongoDB Atlas Collections (`krishiai`)

| Collection | Purpose | Key Indexes |
| --- | --- | --- |
| `users` | Authentication accounts (`farmer`, `admin`) | `email` (unique), `role` |
| `farmer_profiles` | Farm district, soil type, crops, preferred language | `user_id` (unique) |
| `chat_history` | Persistent chatbot & voice turns with citations | `(user_id, created_at)`, `(session_id, created_at)` |
| `disease_predictions` | Leaf disease inference history | `(user_id, created_at)` |
| `treatment_recommendations` | Linked verified treatment guidance | `(crop, disease)` |
| `crop_recommendations` | Soil NPK + climate crop prediction history | `(user_id, created_at)` |
| `weather_history` | Open-Meteo retrieval snapshots | `(user_id, retrieved_at)` |
| `government_schemes` | Verified official Central/State scheme records | `scheme_id` (unique), `category` |
| `government_notifications` | Daily monitored official portal notices | `content_hash` (unique), `detected_at`, `category` |
| `user_notifications` | Per-farmer read/unread state | `(user_id, notification_id)` (unique) |
| `monitoring_logs` | Daily 8:00 AM IST portal scan logs | `started_at` |
| `admin_activity` | Audit trail of admin runs and scheduler toggles | `(admin_id, created_at)` |

---

## 3. REST API Summary

- **Health**: `GET /api/health`
- **Auth & Profile**: `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `PUT /api/auth/profile`
- **Disease Detection**: `GET /api/disease/info`, `GET /api/disease/artifacts/<filename>`, `POST /api/disease/predict`, `GET /api/disease/history`, `GET /api/disease/report/<id>`
- **Crop Recommendation**: `GET /api/crop/info`, `GET /api/crop/artifacts/<filename>`, `POST /api/crop/recommend`, `GET /api/crop/history`, `GET /api/crop/report/<id>`
- **Weather**: `GET /api/weather/current`, `GET /api/weather/history`
- **Government Schemes & Notifications**: `GET /api/government/schemes`, `POST /api/government/ask`, `GET /api/government/notifications`, `GET /api/government/notifications/unread`, `PATCH /api/notifications/<id>/read`, `PATCH /api/notifications/read-all`, `GET /api/government/monitoring/status`
- **Admin (RBAC Protected)**: `GET /api/admin/overview`, `POST /api/government/monitoring/run`, `GET /api/admin/monitoring/logs`, `POST /api/admin/monitoring/toggle`
- **Chatbot & Voice**: `POST /api/chat`, `GET /api/chat/history`, `DELETE /api/chat/history`, `POST /api/voice/transcribe`, `POST /api/voice/ask`, `POST /api/voice/tts`, `GET /api/voice/audio/<filename>`
