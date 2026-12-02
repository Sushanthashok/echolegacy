# EchoLegacy Architecture & System Design

EchoLegacy preserves the life memories of older family members through a voice-first conversational pipeline: **Speak → Probe → Transcribe → Organize → Revisit**.

## High-Level System Architecture

```mermaid
flowchart TD
    subgraph Client ["Frontend (React + Vite + TypeScript + Tailwind)"]
        UI["Voice UI (Large text, High Contrast, ARIA)"]
        Rec["MediaRecorder (WebM + AnalyserNode Waveform)"]
        Player["Synced Audio Player + Highlighted Transcript"]
        Store["Zustand Auth & Accessibility Store"]
    end

    subgraph Gateway ["FastAPI Gateway & Auth"]
        AuthMiddleware["JWT Auth Middleware & Role Guard"]
        RouterAuth["/auth (Register, Login, Me)"]
        RouterSessions["/sessions (Consent, Answer, Skip, Complete)"]
        RouterStories["/stories (CRUD, FTS5 Search, Segments, Enrich, Export)"]
        RouterAdmin["/admin (Audit Logs, User Roles, Data Erasure)"]
    end

    subgraph Services ["Application Services"]
        AuthService["Auth & Bcrypt Service"]
        AuditService["Audit Log Service"]
        SessionService["Session Orchestrator"]
        StoryService["Story & FTS5 Search Service"]
        STTService["faster-whisper STT Service"]
        EnrichService["Story Enrichment Service"]
    end

    subgraph AIModule ["AI Engine (/backend/app/ai)"]
        InterviewEngine["Interview Engine (Starter Bank + Dynamic Follow-ups)"]
        LLMInterface["LLMProvider (Abstract Interface)"]
        MockLLM["MockLLMProvider (Offline Deterministic)"]
        GeminiLLM["GeminiProvider (Google Gemini API)"]
        EnrichmentSchema["Pydantic Strict JSON Schema + Retry Logic"]
    end

    subgraph Storage ["Storage & Database"]
        SQLite[("SQLite 3 with WAL Mode")]
        FTS5[("FTS5 Virtual Table stories_fts + Auto Triggers")]
        AudioDisk["/storage/audio (Local Filesystem with optional encryption)"]
    end

    Client -->|REST & Audio Uploads| Gateway
    Gateway --> Services
    Services --> AIModule
    Services --> Storage
    AIModule --> LLMInterface
    LLMInterface --> MockLLM
    LLMInterface --> GeminiLLM
    StoryService --> FTS5
```

---

## The 5-Step Story Pipeline

```mermaid
sequenceDiagram
    autonumber
    actor Elder as Storyteller (Elder)
    participant UI as Voice Interface
    participant API as FastAPI Backend
    participant STT as faster-whisper STT
    participant AI as Interview Engine
    participant DB as SQLite + FTS5
    participant Family as Family Member

    Note over Elder,UI: 1. Speak
    Elder->>UI: Selects life stage (e.g., Childhood)
    UI->>API: POST /sessions
    API-->>UI: Returns session + consent prompt
    Elder->>UI: Explicit consent confirmed
    UI->>API: POST /sessions/{id}/consent
    API->>AI: Fetch starter question from bank
    AI-->>API: "What is your earliest memory of home?"
    API-->>UI: First question + TTS audio read aloud

    Elder->>UI: Presses Record & speaks answer
    UI->>API: POST /sessions/{id}/answer (multipart audio WebM)

    Note over API,STT: 2. Transcribe
    API->>STT: Transcribe audio chunk with timestamps
    STT-->>API: Segments & transcript

    Note over API,AI: 3. Probe (Context-Aware Follow-up)
    API->>AI: generate_followup(question, answer, stage)
    alt Declined topic
        AI-->>API: Gentle pivot to comfortable question
    else Normal answer
        AI-->>API: Open-ended follow-up referencing unique detail
    end
    API-->>UI: Returns transcript + next question

    Note over Elder,UI: 4. Organize & Review
    Elder->>UI: Clicks "Finish & Review"
    UI->>API: POST /sessions/{id}/complete
    API->>AI: enrich_story(full_transcript)
    AI-->>API: Title, summary, keywords, themes, people, places, era
    API->>DB: Persist Story + sync FTS5 virtual table
    Elder->>UI: Reviews & edits transcript words + tags

    Note over Family,DB: 5. Revisit
    Family->>UI: Searches "Kerala monsoon grandmother"
    UI->>API: GET /stories/search?q=Kerala&theme=Childhood
    API->>DB: FTS5 MATCH query with permission filters
    DB-->>API: Ranked matching stories
    API-->>UI: Story detail with synced audio playback & highlight
```

---

## Security & Data Integrity

1. **Role-Based Access Control (RBAC):**
   - `storyteller`: Can create, record, edit transcript, review enrichment, and set visibility.
   - `family_member`: Can browse permitted stories (`all_family` or `selected_family`), search, play audio, and download export packages. Cannot view private stories.
   - `admin`: Can view system-wide audit logs, inspect users, and execute full erasure.

2. **Audit Logging:**
   - Every significant action (`session_create`, `consent_record`, `answer_upload`, `story_view`, `story_update`, `story_delete`, `export_zip`) is logged into `audit_logs` with actor ID, IP address, and timestamp.

3. **Storage Portability:**
   - Database schema uses portable SQLAlchemy models compatible with SQLite and PostgreSQL.
   - Stories can be exported at any time as a self-contained ZIP file containing:
     - `metadata.json` (Structured title, summary, keywords, themes, people, places, year)
     - `transcript.txt` (Complete plaintext transcript)
     - `segments.json` (Millisecond-accurate timecoded segments)
     - `recording.wav` or `recording.webm` (Original raw audio recording)
