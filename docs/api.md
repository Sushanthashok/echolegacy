# EchoLegacy REST API Reference

All requests must include `Content-Type: application/json` unless uploading multipart audio.
Endpoints requiring authentication must include `Authorization: Bearer <JWT_TOKEN>`.

Interactive Swagger UI is available at: `http://localhost:8000/docs`

---

## Authentication (`/auth`)

### 1. Register User
- **Method:** `POST /auth/register`
- **Payload:**
```json
{
  "email": "parvati@echolegacy.demo",
  "name": "Parvati Nair",
  "password": "demo1234password",
  "role": "storyteller"
}
```
- **Response (201 Created):**
```json
{
  "id": "32971330-135c-43fe-aba8-803015367ea8",
  "email": "parvati@echolegacy.demo",
  "name": "Parvati Nair",
  "role": "storyteller",
  "is_active": true
}
```

### 2. Login
- **Method:** `POST /auth/login`
- **Payload:**
```json
{
  "email": "parvati@echolegacy.demo",
  "password": "demo1234password"
}
```
- **Response (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user_id": "32971330-135c-43fe-aba8-803015367ea8",
  "name": "Parvati Nair",
  "role": "storyteller"
}
```

### 3. Current User (`/auth/me`)
- **Method:** `GET /auth/me`
- **Headers:** `Authorization: Bearer <TOKEN>`

---

## Interview Sessions (`/sessions`)

### 1. Start Session
- **Method:** `POST /sessions`
- **Headers:** `Authorization: Bearer <STORYTELLER_TOKEN>`
- **Payload:**
```json
{
  "life_stage": "childhood",
  "permission": "all_family"
}
```
- **Response (201 Created):**
```json
{
  "id": "session-uuid",
  "story_id": "story-uuid",
  "status": "pending_consent",
  "current_question": null,
  "life_stage": "childhood",
  "consent_recorded": false,
  "answer_count": 0
}
```

### 2. Record Explicit Consent
- **Method:** `POST /sessions/{id}/consent`
- **Response (200 OK):**
```json
{
  "session_id": "session-uuid",
  "status": "active",
  "first_question": "What is your earliest memory of the home you grew up in?"
}
```

### 3. Submit Audio Answer
- **Method:** `POST /sessions/{id}/answer`
- **Content-Type:** `multipart/form-data`
- **Form Fields:**
  - `audio`: binary WebM / WAV audio file
  - `question`: "What is your earliest memory of the home you grew up in?"
- **Response (200 OK):**
```json
{
  "answer_id": "answer-uuid",
  "transcript": "I remember the veranda and listening to the rain during the monsoons.",
  "next_question": "What did you and your family like to do on the veranda while it rained?",
  "session_status": "active"
}
```

### 4. Skip Current Question
- **Method:** `POST /sessions/{id}/skip`
- **Response (200 OK):**
```json
{
  "skipped": true,
  "next_question": "Who was the person outside your family who had the biggest influence on you?"
}
```

### 5. Complete Session
- **Method:** `POST /sessions/{id}/complete`
- **Response (200 OK):**
```json
{
  "status": "completed",
  "story_id": "story-uuid"
}
```

---

## Story Archive & Management (`/stories`)

### 1. List Stories
- **Method:** `GET /stories?skip=0&limit=50`
- **Headers:** `Authorization: Bearer <TOKEN>`
- **Response (200 OK):** Array of stories filtered by user's access permissions.

### 2. Full-Text Search (FTS5)
- **Method:** `GET /stories/search?q=Kerala&theme=Childhood&decade=1950s`
- **Response (200 OK):** Ranked list of matching stories.

### 3. Get Story Detail
- **Method:** `GET /stories/{id}`
- **Response (200 OK):**
```json
{
  "id": "story-uuid",
  "title": "Monsoon Memories",
  "summary": "Parvati shares vivid memories of growing up in rural Kerala...",
  "full_transcript": "I grew up in a small village in Kerala...",
  "keywords": ["monsoon", "Kerala", "grandmother", "childhood", "rain"],
  "themes": ["Family & Heritage", "Childhood", "Nature"],
  "people": [{"name": "Grandmother", "relationship": "grandmother"}],
  "places": ["Kerala", "village veranda"],
  "timeline_year": "1950s",
  "timeline_confidence": "medium",
  "permission": "all_family",
  "status": "published",
  "enrichment_reviewed": true,
  "segments": [
    {
      "id": "segment-uuid",
      "index": 0,
      "segment_index": 0,
      "start_sec": 0.0,
      "end_sec": 4.5,
      "text": "I grew up in a small village in Kerala.",
      "edited_text": null
    }
  ]
}
```

### 4. Edit Transcript Segments
- **Method:** `PATCH /stories/{id}/segments`
- **Headers:** `Authorization: Bearer <STORYTELLER_TOKEN>`
- **Payload:**
```json
[
  { "index": 0, "text": "I grew up in a small village in Kerala near the backwaters." }
]
```

### 5. AI Enrich Story
- **Method:** `POST /stories/{id}/enrich`
- Re-runs LLM enrichment with JSON schema validation on the full transcript.

### 6. Export Archive (ZIP)
- **Method:** `GET /stories/{id}/export`
- **Response:** `application/zip` containing:
  - `metadata.json`
  - `transcript.txt`
  - `segments.json`
  - `recording.webm` (or `.wav`)

### 7. Delete Story
- **Method:** `DELETE /stories/{id}`

---

## Administration (`/admin`)

- `GET /admin/audit-log?limit=50`: Returns immutable chronological audit log.
- `GET /admin/users`: Lists all users, active status, and roles.
- `DELETE /admin/delete-all-data`: Permanent deletion of stories and recordings (Admin only).
