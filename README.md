# EchoLegacy – AI-Powered Oral History Preservation System

> *"Technology makes storytelling easier and never replaces the storyteller's voice or choices."*

EchoLegacy is a voice-first oral history preservation platform designed for older family members. It guides storytellers through natural, respectful conversations, automatically generating contextual follow-up questions, timecoded transcripts, and rich semantic metadata — while keeping full ownership and privacy in the storyteller's hands.

---

## Key Features

1. **Voice-First Elder Interface:** One-button recording, waveform visualization, pause/resume, and speech-synthesis (reads questions aloud).
2. **Accessibility Features:** Top accessibility bar with one-click **Large Text** toggle and **High Contrast** mode, plus complete keyboard navigation.
3. **Conversational AI Engine:**
   - Starter question banks across 6 life stages (*Childhood, Family, Work, Migration, Traditions, Life Lessons*).
   - Context-aware follow-ups referencing specific details from the storyteller's latest answer.
   - Intelligent decline detection that immediately pivots away from sensitive topics if the elder hesitates.
   - Provider-agnostic LLM interface with Google Gemini and offline Mock provider for testing.
4. **Speech-to-Text & Transcript Synchronization:**
   - Word and segment-level timestamps linked directly to original recordings.
   - Synced audio player that highlights sentences as they are spoken.
   - In-place transcript editing so storytellers can correct misheard names or dialects.
5. **AI Metadata Enrichment:** Strict JSON schema extraction (validated with retries) for title, 3-sentence summary, keywords, themes, people mentioned (with relationships), places, and estimated time eras.
6. **Family Portal & FTS5 Search:** Fast full-text search powered by SQLite FTS5, plus instant filter chips for themes and decades.
7. **Privacy & Data Sovereignty:** Explicit consent recorded before every session; granular permissions (*Private / Selected Family / All Family*); full audit logging; standalone ZIP export (audio + transcripts + metadata JSON); and complete data erasure.

---

## Tech Stack

- **Frontend:** React 19, Vite, TypeScript, Tailwind CSS, Lucide icons, Zustand (auth & accessibility state).
- **Backend:** Python FastAPI, SQLAlchemy, Pydantic v2, bcrypt password hashing, python-jose (JWT auth).
- **Database:** SQLite with WAL mode & FTS5 virtual table with auto-sync triggers (schema portable to PostgreSQL).
- **AI / LLM:** Google Gemini API / MockLLMProvider, Pydantic schema validation.
- **Testing:** pytest (28 tests, 100% pass), FTS5 search evaluation script (95% precision), WER evaluation harness, and human rating rubric aggregator.

---

## Quick Start (Running the App)

### Prerequisites
- Python 3.11+
- Node.js 18+ & npm

### 1. Start the Backend Server
```bash
# From the project root:
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Backend API will be running at `http://localhost:8000`  
Interactive Swagger docs: `http://localhost:8000/docs`

### 2. Start the Frontend Server
```bash
# In a second terminal window:
cd frontend
npm run dev
```
Frontend will be running at `http://localhost:5173`

---

## Seeding Demo Data

To initialize the database with demo accounts, sample audio, and 3 rich oral history stories:
```bash
python seed.py
```

### Pre-configured Demo Accounts:
| Role | Email | Password | Access |
| :--- | :--- | :--- | :--- |
| **Storyteller** | `parvati@echolegacy.demo` | `demo1234` | Full voice studio, transcript editor, privacy controls |
| **Family Member** | `arjun@echolegacy.demo` | `demo1234` | Family portal, FTS5 search, synced audio playback, ZIP export |
| **Administrator** | `admin@echolegacy.demo` | `admin1234` | System audit logs, user management, data erasure |

---

## 2-Minute Walkthrough Demo Script

Follow these steps for an interactive evaluation demo:

### Minute 1: The Voice Storytelling Experience
1. Navigate to `http://localhost:5173/login`.
2. Click **"Parvati (Storyteller)"** to fast-fill credentials and click **Sign In**.
3. On the **My Stories** dashboard, click **"New Story Session"**.
4. Select the life stage **"Childhood & Growing Up"** and click **"Continue to Consent"**.
5. Review the consent guarantee (*"You own your story"*), then click **"I Agree & Begin Speaking"**.
6. Click **"Read question to me"** to hear the browser read the starter question aloud.
7. Click the red **Mic button** to begin recording:
   - Notice the animated waveform reacting in real-time.
   - Click **Pause** and **Resume** to demonstrate storyteller pacing control.
   - Click **Finish** to submit the answer.
8. The AI transcribes the answer and immediately presents a tailored, context-aware follow-up question!
9. Click **"Skip Question"** to demonstrate respectful topic skipping without pressure.
10. Click **"Finish & Review Story"** to transition to the Story Studio.

### Minute 2: Editing, Synced Playback & Family Discovery
1. In the **Story Studio**:
   - Press **Play** on the audio player — see the transcript sentences illuminate in real time as the audio plays.
   - Click on any sentence in the transcript to instantly seek audio playback to that exact second.
   - Click **"Edit"** beside any sentence to adjust a word, then click **"Save"**.
   - Expand the **Story Tags & Metadata** panel to view the AI-extracted summary, keywords, people, and era.
   - Click **"Export Archive (ZIP)"** to demonstrate downloading the complete raw recording, transcript, and metadata JSON.
2. Log out and log back in as **"Arjun (Family Member)"**.
3. Open the **Family Portal**:
   - Type `"Kerala"` or `"printing press"` in the search bar and press **Search** to test the SQLite FTS5 engine.
   - Click the **"Childhood"** theme chip or **"1950s"** decade chip to filter stories.
   - Open any story card to enjoy the family oral history archive.

---

## Running the Evaluation & Test Scripts

```bash
# 1. Run all 28 automated unit & integration tests
pytest backend/tests -v

# 2. Run the 20-query FTS5 search precision evaluation (95% pass)
python backend/tests/scripts/search_evaluation.py

# 3. Run the follow-up question relevance report (4.80/5.00 rating)
python backend/tests/scripts/aggregate_ratings.py

# 4. Run the Word Error Rate (WER) evaluation harness
python backend/tests/scripts/wer_evaluation.py
```

---

## Documentation Links

- [System Architecture & Mermaid Diagrams](file:///s:/echolegacy/docs/architecture.md)
- [REST API Specifications & Examples](file:///s:/echolegacy/docs/api.md)
- [Comprehensive Test & Evaluation Report](file:///s:/echolegacy/docs/test-report.md)
- [Follow-up Question Evaluation Rubric](file:///s:/echolegacy/docs/rubric.md)
- [User Guide for Elders and Families](file:///s:/echolegacy/docs/user-guide.md)
- [Honest Status & Engineering Report](file:///s:/echolegacy/docs/honest-status.md)
