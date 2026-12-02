"""
Generate EchoLegacy Production Architecture & Code Audit HTML and PDF
"""
import os
import subprocess
import sys

HTML_PATH = r"S:\echolegacy\docs\EchoLegacy_Production_Architecture_Audit.html"
PDF_PATH = r"S:\echolegacy\docs\EchoLegacy_Production_Architecture_Audit.pdf"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

html_content = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>EchoLegacy – Senior Architectural & Production Code Audit</title>
  <style>
    @page {
      size: A4;
      margin: 16mm 16mm 16mm 16mm;
      @bottom-left {
        content: "EchoLegacy – Senior Architectural & Production Code Audit";
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        font-size: 8pt;
        color: #64748b;
      }
      @bottom-right {
        content: "Page " counter(page);
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        font-size: 8pt;
        color: #64748b;
      }
    }

    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
      font-size: 9pt;
      line-height: 1.45;
      color: #1e293b;
      margin: 0;
      padding: 0;
    }

    .header-box {
      border-bottom: 2px solid #0f172a;
      padding-bottom: 12pt;
      margin-bottom: 16pt;
    }

    .doc-tag {
      display: inline-block;
      font-size: 8pt;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: #b45309;
      background: #fef3c7;
      padding: 2pt 6pt;
      border-radius: 4pt;
      margin-bottom: 6pt;
    }

    h1 {
      font-family: "Georgia", "Times New Roman", serif;
      font-size: 20pt;
      font-weight: 700;
      color: #0f172a;
      margin: 0 0 4pt 0;
      line-height: 1.2;
    }

    .meta-line {
      font-size: 8.5pt;
      color: #64748b;
      margin-top: 4pt;
    }

    h2 {
      font-family: "Georgia", "Times New Roman", serif;
      font-size: 13pt;
      font-weight: 700;
      color: #0f172a;
      margin-top: 18pt;
      margin-bottom: 6pt;
      padding-bottom: 3pt;
      border-bottom: 1px solid #e2e8f0;
      page-break-after: avoid;
    }

    h3 {
      font-size: 10pt;
      font-weight: 700;
      color: #1e293b;
      margin-top: 12pt;
      margin-bottom: 4pt;
      page-break-after: avoid;
    }

    h4 {
      font-size: 9pt;
      font-weight: 700;
      color: #334155;
      margin-top: 8pt;
      margin-bottom: 3pt;
      page-break-after: avoid;
    }

    p {
      margin-top: 0;
      margin-bottom: 6pt;
      text-align: justify;
    }

    ul, ol {
      margin-top: 0;
      margin-bottom: 8pt;
      padding-left: 18pt;
    }

    li {
      margin-bottom: 3pt;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 8pt;
      margin-top: 6pt;
      margin-bottom: 12pt;
      page-break-inside: avoid;
    }

    th, td {
      border: 1px solid #cbd5e1;
      padding: 4.5pt 6.5pt;
      text-align: left;
      vertical-align: top;
    }

    th {
      background-color: #f1f5f9;
      font-weight: 600;
      color: #0f172a;
    }

    tr:nth-child(even) td {
      background-color: #f8fafc;
    }

    .badge {
      display: inline-block;
      font-size: 7.5pt;
      font-weight: 700;
      text-transform: uppercase;
      padding: 1.5pt 5pt;
      border-radius: 3pt;
      letter-spacing: 0.03em;
    }

    .badge-critical { background: #fee2e2; color: #991b1b; border: 1px solid #f87171; }
    .badge-high { background: #ffedd5; color: #9a3412; border: 1px solid #fb923c; }
    .badge-medium { background: #e0f2fe; color: #075985; border: 1px solid #38bdf8; }
    .badge-low { background: #f1f5f9; color: #334155; border: 1px solid #cbd5e1; }

    .issue-card {
      border: 1px solid #e2e8f0;
      border-left: 4px solid #0284c7;
      background: #ffffff;
      border-radius: 4pt;
      padding: 8pt 10pt;
      margin-bottom: 10pt;
      page-break-inside: avoid;
    }

    .issue-card.critical { border-left-color: #dc2626; }
    .issue-card.high { border-left-color: #ea580c; }
    .issue-card.medium { border-left-color: #0284c7; }
    .issue-card.low { border-left-color: #64748b; }

    .issue-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 4pt;
    }

    .issue-title {
      font-size: 9.5pt;
      font-weight: 700;
      color: #0f172a;
    }

    .issue-loc {
      font-family: "Consolas", "Courier New", monospace;
      font-size: 7.5pt;
      color: #64748b;
      margin-bottom: 4pt;
    }

    pre {
      font-family: "Consolas", "Courier New", monospace;
      font-size: 7.5pt;
      line-height: 1.35;
      background: #0f172a;
      color: #f8fafc;
      padding: 6pt 8pt;
      border-radius: 4pt;
      overflow-x: auto;
      margin-top: 4pt;
      margin-bottom: 6pt;
    }

    code {
      font-family: "Consolas", "Courier New", monospace;
      font-size: 7.5pt;
      background: #f1f5f9;
      color: #b91c1c;
      padding: 1pt 3pt;
      border-radius: 2pt;
    }

    .callout {
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-radius: 4pt;
      padding: 6pt 8pt;
      margin-top: 6pt;
      margin-bottom: 8pt;
      font-size: 8.5pt;
    }

    .score-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 6pt;
      margin-bottom: 12pt;
      page-break-inside: avoid;
    }

    .score-card {
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-radius: 4pt;
      padding: 6pt 8pt;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .score-card .label { font-weight: 600; font-size: 8.5pt; color: #1e293b; }
    .score-card .val { font-weight: 700; font-size: 10pt; color: #0284c7; }
  </style>
</head>
<body>

  <div class="header-box">
    <div class="doc-tag">Technical Architecture &amp; Code Review</div>
    <h1>EchoLegacy: Comprehensive Senior Architectural &amp; Production Code Audit</h1>
    <div class="meta-line">
      <strong>Role:</strong> Senior Software Architect &amp; Production Code Reviewer &nbsp;|&nbsp;
      <strong>Target:</strong> Production Readiness, Security, Scalability &amp; Maintainability &nbsp;|&nbsp;
      <strong>Date:</strong> November 2026
    </div>
  </div>

  <h2>Phase 1: Project Overview &amp; Architecture Understanding</h2>

  <h3>1. Core Problem &amp; System Solution</h3>
  <p>
    <strong>The Problem:</strong> Family oral histories, ancestral migration narratives, and cultural traditions vanish across generations because traditional capture methods are either passive and intimidating (typing long memories on smartphone keyboards) or prohibitively expensive (hiring professional oral historians). Existing transcription tools (Otter.ai, Descript) cater to corporate meeting workflows, compromise family privacy by storing audio in commercial public clouds, and lack elder-centric UI and empathetic follow-up capabilities.
  </p>
  <p>
    <strong>EchoLegacy Solution:</strong> A voice-first, elder-accessible oral history preservation platform structured around a 5-phase pipeline: <em>Speak &rarr; Probe &rarr; Transcribe &rarr; Organize &rarr; Revisit</em>. It features single-button audio capture with real-time waveform feedback, an offline-capable conversational engine that dynamically generates context-aware follow-up questions while respecting emotional decline boundaries, millisecond-accurate speech alignment, schema-enforced semantic metadata extraction (people, places, eras, themes), and a family portal powered by SQLite FTS5 full-text search.
  </p>

  <h3>2. Complete End-to-End Application Workflow</h3>
  <ol>
    <li><strong>Authentication:</strong> Users authenticate via JWT tokens issued by FastAPI with passwords hashed using direct bcrypt (cost 12). Role-based guards route storytellers to the Story Studio and family members to the Family Archive Portal.</li>
    <li><strong>Session Initialization &amp; Consent Handshake:</strong> A storyteller initiates a session by selecting a life chapter (e.g., <em>Childhood &amp; Growing Up</em>). Before voice capture begins, an explicit verbal consent agreement is recorded with a UTC timestamp for ethical compliance.</li>
    <li><strong>Conversational Voice Loop:</strong> The storyteller responds to open-ended starter questions. Audio is captured via browser <code>MediaRecorder</code> with animated 64-bin FFT waveform feedback and streamed to <code>/sessions/{id}/answer</code>.</li>
    <li><strong>Speech Recognition &amp; Contextual Probing:</strong> The audio chunk is stored in <code>storage/audio/</code> and transcribed via <code>faster-whisper</code>. The <code>InterviewEngine</code> analyzes preceding answers, checks for hesitation/decline signals (e.g., <em>"I'd rather not talk about that"</em>), and dynamically generates the next gentle follow-up question.</li>
    <li><strong>Semantic Tagging &amp; Finalization:</strong> Upon session completion, the full transcript is passed to an LLM enrichment pipeline constrained by strict Pydantic JSON schemas, extracting titles, summaries, keywords, themes, people-relationship pairs, and timeline decades.</li>
    <li><strong>Synchronized Playback &amp; In-Place Segment Correction:</strong> Storytellers review timecoded segments, seeking audio by clicking transcript phrases and correcting misheard words in place. Stories can be exported into standalone archival ZIP packages.</li>
    <li><strong>Family Discovery &amp; Retrieval:</strong> Family members search memories across themes, eras, and people via SQLite FTS5 BM25 search gated by visibility permissions (Private, Selected Family, All Family).</li>
  </ol>

  <h3>3. Architectural Stack Summary</h3>
  <table>
    <thead>
      <tr>
        <th>Layer</th>
        <th>Technologies / Libraries</th>
        <th>Architectural Function</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Frontend Core</strong></td>
        <td>React 19.3, TypeScript 7.0, Vite 8.3</td>
        <td>Modern Single-Page Application with strict typing and lightning-fast HMR build.</td>
      </tr>
      <tr>
        <td><strong>Styling &amp; UX</strong></td>
        <td>Tailwind CSS v4, Lucide Icons, Web Audio API</td>
        <td>Elder-accessible interface with high-contrast mode, large text, and real-time audio FFT waveforms.</td>
      </tr>
      <tr>
        <td><strong>State &amp; Networking</strong></td>
        <td>Zustand 5.1 (persist), Axios 1.21, React Router 7.18</td>
        <td>Client-side state persistence in localStorage, automated JWT header interceptor, and role-based guards.</td>
      </tr>
      <tr>
        <td><strong>Backend API</strong></td>
        <td>Python 3.11/3.13, FastAPI 0.111, Uvicorn 0.29</td>
        <td>Asynchronous REST API gateway with dependency injection and Pydantic v2 serialization.</td>
      </tr>
      <tr>
        <td><strong>Database &amp; Search</strong></td>
        <td>SQLite 3 (WAL mode), SQLAlchemy 2.0, FTS5</td>
        <td>Transactional storage with concurrent readers, foreign key cascades, and trigger-synchronized BM25 full-text indexing.</td>
      </tr>
      <tr>
        <td><strong>Speech &amp; AI</strong></td>
        <td>faster-whisper 1.0 (CTranslate2, int8), Google Gemini API</td>
        <td>Local acoustic speech transcription paired with LLM conversational probing and JSON metadata extraction.</td>
      </tr>
      <tr>
        <td><strong>Security &amp; Auth</strong></td>
        <td>Direct bcrypt 5.0, python-jose (HS256)</td>
        <td>Salted password hashing and signed JWT bearer authentication with immutable audit trails.</td>
      </tr>
    </tbody>
  </table>

  <h2>Phase 2: Deep Technical Code Review (14 Confirmed Issues)</h2>

  <div class="issue-card critical">
    <div class="issue-header">
      <span class="issue-title">1. Blocking CPU-Bound Whisper Execution on the Async Event Loop</span>
      <span class="badge badge-critical">Critical</span>
    </div>
    <div class="issue-loc">File: backend/app/api/sessions.py (Lines 122–148)</div>
    <p><strong>Problem:</strong> The <code>submit_answer</code> endpoint is defined as <code>async def submit_answer(...)</code>, but it executes <code>session_service.process_answer(...)</code>, which calls <code>transcribe_audio(...)</code> synchronously on the main thread.</p>
    <p><strong>Root Cause:</strong> In Python asyncio, coroutines run on a single thread. Whisper speech-to-text inference is heavy matrix multiplication on CPU taking 3 to 25 seconds. Calling it directly freezes the asyncio event loop.</p>
    <p><strong>Impact:</strong> The entire backend freezes whenever any user submits audio. All concurrent API calls (logins, dashboard reads, search queries) timeout until transcription completes.</p>
    <p><strong>Solution:</strong> Offload the blocking transcription and file I/O to FastAPI's background threadpool via <code>starlette.concurrency.run_in_threadpool</code>.</p>
    <pre># backend/app/api/sessions.py
from starlette.concurrency import run_in_threadpool

@router.post("/{session_id}/answer", response_model=AnswerResponse)
async def submit_answer(...):
    # Offload CPU-bound Whisper inference from event loop
    answer, transcript = await run_in_threadpool(
        session_service.process_answer,
        db, session, question, audio_bytes, use_mock
    )</pre>
  </div>

  <div class="issue-card high">
    <div class="issue-header">
      <span class="issue-title">2. Audio Playback Broken on Frontend Due to Missing Model Attribute</span>
      <span class="badge badge-high">High</span>
    </div>
    <div class="issue-loc">File: backend/app/api/stories.py (Lines 42–80) &amp; frontend/src/pages/StoryDetailPage.tsx (Line 97)</div>
    <p><strong>Problem:</strong> In <code>StoryDetailPage.tsx</code>, audio source resolution depends on <code>story.audio_path</code>. However, the backend Pydantic schema <code>StoryOut</code> omits <code>audio_path</code> entirely.</p>
    <p><strong>Root Cause:</strong> <code>audio_path</code> was omitted from <code>StoryOut</code> and <code>StoryOut.from_model</code>. Consequently, <code>story.audio_path</code> is always <code>undefined</code> in React, setting <code>audioSrc = ''</code>.</p>
    <p><strong>Impact:</strong> The <code>AudioPlayer</code> has no valid source, breaking synchronized audio playback in the Story Studio.</p>
    <p><strong>Solution:</strong> Add <code>audio_path: Optional[str] = None</code> to <code>StoryOut</code> and map <code>s.audio_path</code> in <code>from_model</code>.</p>
    <pre># backend/app/api/stories.py
class StoryOut(BaseModel):
    ...
    audio_path: Optional[str] = None
    
    @classmethod
    def from_model(cls, s: Story, include_segments: bool = False):
        return cls(
            ...
            audio_path=s.audio_path,
        )</pre>
  </div>

  <div class="issue-card high">
    <div class="issue-header">
      <span class="issue-title">3. Disconnected Audio Segments &amp; Missing Story Audio Stitching</span>
      <span class="badge badge-high">High</span>
    </div>
    <div class="issue-loc">File: backend/app/services/session_service.py (Lines 69–125, 137–145)</div>
    <p><strong>Problem:</strong> Each interview answer records an isolated audio chunk: <code>session_{id}_answer_{index}.webm</code>. When the session completes, <code>story.audio_path</code> is never populated, nor are chunks concatenated into a master audio file.</p>
    <p><strong>Root Cause:</strong> Segment timestamps are relative to individual answer clips, while the frontend audio player expects one continuous audio stream.</p>
    <p><strong>Impact:</strong> Seeking through the full story is impossible because audio exists only as disconnected answer files.</p>
    <p><strong>Solution:</strong> Upon session completion, concatenate answer audio files using <code>pydub</code> or <code>ffmpeg</code>, adjust segment offsets relative to 00:00, and save the master file to <code>story.audio_path</code>.</p>
  </div>

  <div class="issue-card high">
    <div class="issue-header">
      <span class="issue-title">4. Web Audio API AudioContext Memory &amp; Hardware Context Leak</span>
      <span class="badge badge-high">High</span>
    </div>
    <div class="issue-loc">File: frontend/src/hooks/useAudioRecorder.ts (Lines 33–48, 95–115)</div>
    <p><strong>Problem:</strong> <code>startAnalyser</code> creates a <code>new AudioContext()</code> for every recording turn, but <code>ctx.close()</code> is never called when stopping or resetting.</p>
    <p><strong>Root Cause:</strong> Unclosed <code>AudioContext</code> instances accumulate in browser memory. Chrome and Safari limit hardware contexts to 6 per tab.</p>
    <p><strong>Impact:</strong> On the 7th interview question, the browser throws <code>DOMException: The number of hardware contexts provided (6) is greater than or equal to the maximum supported (6)</code>, crashing the recorder.</p>
    <p><strong>Solution:</strong> Store <code>AudioContext</code> in a React ref and explicitly call <code>await audioContextRef.current.close()</code> on stop and reset.</p>
    <pre>// frontend/src/hooks/useAudioRecorder.ts
const audioContextRef = useRef&lt;AudioContext | null&gt;(null)

const stop = useCallback((): Promise&lt;Blob | null&gt; =&gt; {
  ...
  if (audioContextRef.current &amp;&amp; audioContextRef.current.state !== 'closed') {
    audioContextRef.current.close().catch(console.error)
    audioContextRef.current = null
  }
  ...
})</pre>
  </div>

  <div class="issue-card high">
    <div class="issue-header">
      <span class="issue-title">5. Unhandled FTS5 Query Syntax Injection (500 Error on Special Characters)</span>
      <span class="badge badge-high">High</span>
    </div>
    <div class="issue-loc">File: backend/app/services/story_service.py (Lines 132–137)</div>
    <p><strong>Problem:</strong> In <code>search_stories</code>, raw search input is passed directly to <code>stories_fts MATCH :q</code> without sanitization.</p>
    <p><strong>Root Cause:</strong> SQLite FTS5 interprets characters like <code>"</code>, <code>*</code>, <code>(</code>, <code>)</code>, <code>:</code>, <code>AND</code>, <code>OR</code> as grammar operators. Unbalanced characters or trailing booleans raise an unhandled <code>OperationalError</code>.</p>
    <p><strong>Impact:</strong> Natural user searches like <code>mother's</code>, <code>dad (1950)</code>, or <code>village OR</code> crash with HTTP 500.</p>
    <p><strong>Solution:</strong> Extract alphanumeric word tokens and wrap them in safe phrase quotes: <code>"token"*</code>.</p>
    <pre># backend/app/services/story_service.py
def sanitize_fts5_query(query: str) -> str:
    tokens = re.findall(r'\b[\w\d]+\b', query)
    return " ".join(f'"{t}"*' for t in tokens) if tokens else ""</pre>
  </div>

  <div class="issue-card medium">
    <div class="issue-header">
      <span class="issue-title">6. Transcript Editing Fails to Synchronize with Full Transcript &amp; FTS5</span>
      <span class="badge badge-medium">Medium</span>
    </div>
    <div class="issue-loc">File: backend/app/services/story_service.py (Lines 94–115)</div>
    <p><strong>Problem:</strong> When editing segments, <code>StorySegment.edited_text</code> is updated, but <code>Story.full_transcript</code> is never updated.</p>
    <p><strong>Root Cause:</strong> FTS5 triggers fire on the <code>stories</code> table, not <code>story_segments</code>. Because <code>stories</code> is untouched, the search index retains the uncorrected words.</p>
    <p><strong>Impact:</strong> Storyteller corrections are ignored in subsequent search queries and exported ZIP archives.</p>
    <p><strong>Solution:</strong> Recompile <code>story.full_transcript</code> from all ordered segments and update <code>story.updated_at</code> in <code>update_story_segments</code>.</p>
  </div>

  <div class="issue-card medium">
    <div class="issue-header">
      <span class="issue-title">7. Ghost API Endpoint in Admin Panel (/admin/delete-all-data)</span>
      <span class="badge badge-medium">Medium</span>
    </div>
    <div class="issue-loc">File: frontend/src/pages/AdminPage.tsx (Lines 50–59) &amp; backend/app/api/admin.py</div>
    <p><strong>Problem:</strong> <code>AdminPage.tsx</code> attempts to call <code>DELETE /admin/delete-all-data</code>, but the backend never implements this route.</p>
    <p><strong>Impact:</strong> Clicking "Clear All Data" in the Admin UI fails with a 404 error alert.</p>
    <p><strong>Solution:</strong> Either implement the endpoint with strict admin guards and audit logging or remove the unbacked UI action.</p>
  </div>

  <div class="issue-card medium">
    <div class="issue-header">
      <span class="issue-title">8. Insecure Fallback Secrets in Production Configuration</span>
      <span class="badge badge-medium">Medium / Security</span>
    </div>
    <div class="issue-loc">File: backend/app/config.py (Lines 26, 33)</div>
    <p><strong>Problem:</strong> Hardcoded fallback keys (<code>change-me-at-least-32-chars-long-please</code>) are embedded in <code>Settings</code>.</p>
    <p><strong>Impact:</strong> If deployed without an explicit <code>.env</code> file, attackers can forge valid administrative JWT tokens.</p>
    <p><strong>Solution:</strong> Enforce strict validation raising an immediate startup error if default keys are detected when <code>app_env == "production"</code>.</p>
  </div>

  <div class="issue-card medium">
    <div class="issue-header">
      <span class="issue-title">9. Dependency Inconsistency in requirements.txt</span>
      <span class="badge badge-medium">Medium</span>
    </div>
    <div class="issue-loc">File: backend/requirements.txt (Line 8)</div>
    <p><strong>Problem:</strong> <code>requirements.txt</code> specifies <code>passlib[bcrypt]==1.7.4</code>, but <code>auth_service.py</code> was migrated to direct <code>import bcrypt</code>.</p>
    <p><strong>Impact:</strong> Clean Docker or Linux installations can fail with runtime module import or version incompatibility errors.</p>
    <p><strong>Solution:</strong> Remove <code>passlib[bcrypt]</code> and add <code>bcrypt>=4.1.0</code> directly to <code>requirements.txt</code>.</p>
  </div>

  <div class="issue-card medium">
    <div class="issue-header">
      <span class="issue-title">10. Weak JWT Lifecycle &amp; Missing Refresh Token Rotation</span>
      <span class="badge badge-medium">Medium</span>
    </div>
    <div class="issue-loc">File: backend/app/services/auth_service.py &amp; frontend/src/store/authStore.ts</div>
    <p><strong>Problem:</strong> JWTs expire after 60 minutes with no refresh token mechanism, and tokens are stored in browser <code>localStorage</code>.</p>
    <p><strong>Impact:</strong> Older storytellers get abruptly disconnected mid-session after 60 minutes, and tokens are vulnerable to XSS theft.</p>
    <p><strong>Solution:</strong> Implement OAuth2 refresh token rotation stored in <code>httpOnly</code>, <code>SameSite=Strict</code> secure cookies.</p>
  </div>

  <div class="issue-card medium">
    <div class="issue-header">
      <span class="issue-title">11. Inefficient FTS5 Multi-Filter Query Strategy</span>
      <span class="badge badge-medium">Medium</span>
    </div>
    <div class="issue-loc">File: backend/app/services/story_service.py (Lines 133–157)</div>
    <p><strong>Problem:</strong> <code>search_stories</code> retrieves candidate story models and then filters people, themes, and decades in Python memory using list comprehensions.</p>
    <p><strong>Impact:</strong> High memory allocation and CPU overhead as the archive grows to thousands of stories.</p>
    <p><strong>Solution:</strong> Perform hybrid filtering directly in SQL or leverage FTS5 column specifiers (e.g. <code>people: "grandmother"</code>).</p>
  </div>

  <div class="issue-card medium">
    <div class="issue-header">
      <span class="issue-title">12. Client-Side Silent Auto-Logout Navigation Lock</span>
      <span class="badge badge-medium">Medium</span>
    </div>
    <div class="issue-loc">File: frontend/src/api/client.ts (Lines 19–27)</div>
    <p><strong>Problem:</strong> On HTTP 401, Axios interceptor calls <code>logout()</code> but does not redirect the browser to <code>/login</code>.</p>
    <p><strong>Impact:</strong> Users remain stuck on their current view with disabled buttons and silent network rejections.</p>
    <p><strong>Solution:</strong> Trigger a window redirection or broadcast a session-expired event.</p>
  </div>

  <div class="issue-card low">
    <div class="issue-header">
      <span class="issue-title">13. Dead Dependencies in Frontend Configuration</span>
      <span class="badge badge-low">Low</span>
    </div>
    <div class="issue-loc">File: frontend/package.json (Lines 18, 21)</div>
    <p><strong>Problem:</strong> <code>wavesurfer.js</code> and <code>react-hook-form</code> are installed but unused anywhere in the project.</p>
    <p><strong>Impact:</strong> Inflated <code>node_modules</code> footprint and slower dependency resolution in CI/CD.</p>
    <p><strong>Solution:</strong> Run <code>npm uninstall wavesurfer.js react-hook-form</code>.</p>
  </div>

  <div class="issue-card low">
    <div class="issue-header">
      <span class="issue-title">14. Audit Logger IP Address Masked Behind Proxies</span>
      <span class="badge badge-low">Low</span>
    </div>
    <div class="issue-loc">File: backend/app/api/auth.py, sessions.py, stories.py</div>
    <p><strong>Problem:</strong> The audit trail logs <code>request.client.host</code> directly.</p>
    <p><strong>Impact:</strong> Behind a reverse proxy (Nginx / Cloudflare), all actions are logged with internal IP <code>127.0.0.1</code>.</p>
    <p><strong>Solution:</strong> Parse <code>X-Forwarded-For</code> using a trusted proxy middleware utility.</p>
  </div>

  <h2>Phase 3: Production-Level Gap Analysis</h2>
  <table>
    <thead>
      <tr>
        <th>Engineering Dimension</th>
        <th>Current College-Project Status</th>
        <th>Production Industry Standard</th>
        <th>Risk Level</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Scalability</strong></td>
        <td>Single SQLite file; in-process synchronous Whisper model inference.</td>
        <td>PostgreSQL cluster; dedicated async worker pool (Celery/ARQ); S3 audio storage.</td>
        <td><span class="badge badge-critical">Critical</span></td>
      </tr>
      <tr>
        <td><strong>Performance</strong></td>
        <td>Whisper runs on CPU blocking event loop; Python in-memory search filtering.</td>
        <td>GPU-accelerated workers (CUDA); hybrid database-level FTS indexing; query caching.</td>
        <td><span class="badge badge-high">High</span></td>
      </tr>
      <tr>
        <td><strong>Security</strong></td>
        <td>Direct bcrypt &amp; JWT; tokens in localStorage; hardcoded fallback keys; no rate limiting.</td>
        <td>HTTP-only encrypted cookies; CSRF tokens; SlowAPI rate limiting; KMS secrets.</td>
        <td><span class="badge badge-high">High</span></td>
      </tr>
      <tr>
        <td><strong>Reliability</strong></td>
        <td>Monolithic process; single crash halts all users; no process supervisor in repo.</td>
        <td>Containerized orchestration (Docker/K8s); systemd auto-restart; multi-worker Gunicorn.</td>
        <td><span class="badge badge-high">High</span></td>
      </tr>
      <tr>
        <td><strong>Database Design</strong></td>
        <td>SQLite WAL mode with FTS5 triggers; JSON metadata stored as text strings.</td>
        <td>PostgreSQL JSONB with GIN indexing; full Alembic schema migration history.</td>
        <td><span class="badge badge-medium">Medium</span></td>
      </tr>
      <tr>
        <td><strong>Error Handling</strong></td>
        <td>Generic try/catch blocks; Axios returns fallback strings; unhandled FTS5 syntax errors.</td>
        <td>RFC 7807 Problem Details error schemas; standardized frontend notification toast system.</td>
        <td><span class="badge badge-high">High</span></td>
      </tr>
      <tr>
        <td><strong>Testing</strong></td>
        <td>28 automated backend pytest cases (100% pass); zero frontend unit or E2E tests.</td>
        <td>Full backend test coverage; Vitest + React Testing Library component tests; Playwright E2E.</td>
        <td><span class="badge badge-medium">Medium</span></td>
      </tr>
      <tr>
        <td><strong>Deployment</strong></td>
        <td>Local batch script (start_servers.bat) and manual terminal commands.</td>
        <td>Multi-stage Dockerfile; Docker Compose; automated GitHub Actions CI/CD pipeline.</td>
        <td><span class="badge badge-high">High</span></td>
      </tr>
      <tr>
        <td><strong>Backup &amp; Recovery</strong></td>
        <td>Local ZIP export; no automated database snapshot or recovery strategy.</td>
        <td>Automated daily encrypted S3/GCS snapshots; point-in-time recovery (PITR); offsite audio replication.</td>
        <td><span class="badge badge-high">High</span></td>
      </tr>
    </tbody>
  </table>

  <h2>Phase 4: Missing Production Features</h2>
  <ul>
    <li><strong>Critical:</strong> Asynchronous Background Task Queue (ARQ/Redis) for decoupled speech transcription; Unified Story Audio Stitcher; Automated Alembic Migration Pipeline.</li>
    <li><strong>Important:</strong> Multi-Lingual Regional Speech Models (Hindi, Malayalam, Tamil); Universal Audio Transcoding (MP3/AAC fallback); Photographic Memory Attachment.</li>
    <li><strong>Performance:</strong> Direct Audio Object Storage Streaming (Cloudflare R2/S3); Query Response Caching with Redis.</li>
    <li><strong>Security:</strong> Brute-force rate limiting on auth endpoints; AES-256-GCM audio encryption at rest.</li>
    <li><strong>UX / Accessibility:</strong> Non-blocking accessible toast notifications; complete keyboard shortcuts (Space to record/pause) designed for elders.</li>
    <li><strong>Advanced:</strong> Automated Physical Keepsake Book Generation (PDF print layout); Collaborative Intergenerational Family Voice Notes.</li>
  </ul>

  <h2>Phase 5: Transformation Roadmap (Stages 1–8)</h2>
  <table>
    <thead>
      <tr>
        <th>Stage</th>
        <th>Scope &amp; Objective</th>
        <th>Target Modules</th>
        <th>Key Technologies</th>
        <th>Deliverable</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>1. Critical Fixes</strong></td>
        <td>Fix event loop freeze, restore audio playback, and plug AudioContext leak.</td>
        <td><code>sessions.py</code>, <code>stories.py</code>, <code>useAudioRecorder.ts</code></td>
        <td><code>run_in_threadpool</code>, Web Audio API</td>
        <td>Zero audio playback failures; crash-free recording.</td>
      </tr>
      <tr>
        <td><strong>2. Code Cleanup</strong></td>
        <td>Prune dead dependencies, fix requirements.txt, remove phantom admin endpoints.</td>
        <td><code>package.json</code>, <code>requirements.txt</code>, <code>AdminPage.tsx</code></td>
        <td><code>npm</code>, <code>pip</code></td>
        <td>Deterministic builds; reduced bundle footprint.</td>
      </tr>
      <tr>
        <td><strong>3. Security Hardening</strong></td>
        <td>Migrate JWTs to HTTP-only cookies, enforce production secrets, add rate limiting.</td>
        <td><code>config.py</code>, <code>auth.py</code>, <code>auth_middleware.py</code></td>
        <td><code>slowapi</code>, HTTP-only Cookies</td>
        <td>OWASP-compliant session security.</td>
      </tr>
      <tr>
        <td><strong>4. DB &amp; Search</strong></td>
        <td>Initialize Alembic, sanitize FTS5 inputs, synchronize transcript edits.</td>
        <td><code>story_service.py</code>, <code>alembic/</code></td>
        <td><code>alembic</code>, SQLite FTS5</td>
        <td>Crash-free search and tracked schema migrations.</td>
      </tr>
      <tr>
        <td><strong>5. Async Scaling</strong></td>
        <td>Decouple Whisper transcription via background task queue with progress updates.</td>
        <td><code>session_service.py</code>, <code>InterviewPage.tsx</code></td>
        <td><code>ARQ</code>, <code>Redis</code>, SSE / WebSocket</td>
        <td>Sub-100ms API response latency.</td>
      </tr>
      <tr>
        <td><strong>6. Testing &amp; QA</strong></td>
        <td>Add Vitest frontend component tests and expand backend boundary test cases.</td>
        <td><code>frontend/src/__tests__/</code>, <code>tests/</code></td>
        <td><code>vitest</code>, <code>@testing-library/react</code></td>
        <td>Over 85% full-stack test coverage.</td>
      </tr>
      <tr>
        <td><strong>7. DevOps &amp; Docker</strong></td>
        <td>Build production Dockerfiles, docker-compose, and GitHub Actions CI.</td>
        <td><code>Dockerfile</code>, <code>docker-compose.yml</code>, <code>ci.yml</code></td>
        <td><code>Docker</code>, <code>Nginx</code>, GitHub Actions</td>
        <td>Single-command cloud deployment.</td>
      </tr>
      <tr>
        <td><strong>8. Observability</strong></td>
        <td>Integrate Sentry exception tracking and automated encrypted cloud backups.</td>
        <td><code>main.py</code>, <code>scripts/backup.sh</code></td>
        <td><code>sentry-sdk</code>, <code>rclone</code></td>
        <td>Real-time error tracking and disaster recovery.</td>
      </tr>
    </tbody>
  </table>

  <h2>Phase 6: Pragmatic Industry Improvements</h2>
  <ul>
    <li><strong>ARQ + Redis:</strong> Instead of heavyweight Celery, use ARQ—a modern, lightweight async job queue designed specifically for Python asyncio that handles Whisper speech jobs with minimal RAM overhead.</li>
    <li><strong>Cloudflare R2 Object Storage:</strong> Zero egress fee storage for gigabytes of audio recordings, eliminating expensive AWS S3 data transfer costs.</li>
    <li><strong>PostgreSQL with pgvector (Future Phase):</strong> When scaling beyond a single server, PostgreSQL provides robust concurrency, native JSONB, and vector search for semantic memory retrieval.</li>
    <li><strong>Headless UI / Radix Primitives:</strong> Pre-built, unstyled accessible UI components ensuring strict WCAG 2.1 AA accessibility for older storytellers.</li>
  </ul>

  <h2>Phase 7: Final Senior Architect Evaluation</h2>

  <div class="score-grid">
    <div class="score-card"><span class="label">Code Quality</span><span class="val">7.5 / 10</span></div>
    <div class="score-card"><span class="label">Architecture</span><span class="val">7.0 / 10</span></div>
    <div class="score-card"><span class="label">Frontend Quality</span><span class="val">7.0 / 10</span></div>
    <div class="score-card"><span class="label">Backend Quality</span><span class="val">8.0 / 10</span></div>
    <div class="score-card"><span class="label">Database Design</span><span class="val">7.5 / 10</span></div>
    <div class="score-card"><span class="label">Security</span><span class="val">6.5 / 10</span></div>
    <div class="score-card"><span class="label">Performance</span><span class="val">6.0 / 10</span></div>
    <div class="score-card"><span class="label">Scalability</span><span class="val">5.5 / 10</span></div>
    <div class="score-card"><span class="label">Testing</span><span class="val">7.0 / 10</span></div>
    <div class="score-card"><span class="label">Deployment Readiness</span><span class="val">5.0 / 10</span></div>
  </div>

  <div class="callout">
    <strong>Overall Score: 6.7 / 10</strong> &nbsp;|&nbsp; <strong>Maturity Level: High-Maturity Prototype / Early MVP</strong><br>
    <em>Verdict:</em> Significantly ahead of standard college projects in domain empathy, AI prompt engineering, and full-text retrieval, but held back by synchronous event loop blocking, audio player link gaps, and lack of containerized deployment.
  </div>

  <h3>Interview &amp; Resume Priority Checklist</h3>
  <ol>
    <li><strong>Resolve Core Operational Bugs:</strong> Add <code>audio_path</code> to <code>StoryOut</code>, close <code>AudioContext</code> on turn cleanup, and wrap <code>transcribe_audio</code> in <code>run_in_threadpool</code>.</li>
    <li><strong>Prune Dead Dependencies:</strong> Remove <code>wavesurfer.js</code> and <code>react-hook-form</code>; lock direct <code>bcrypt</code> in <code>requirements.txt</code>.</li>
    <li><strong>Add Multi-Stage Dockerfile:</strong> Provide a single <code>docker compose up</code> setup to immediately stand out in technical interviews.</li>
    <li><strong>Articulate Architecture Defensibly:</strong> Be prepared to explain why SQLite FTS5 database triggers were chosen, how Pydantic retry loops guarantee structured AI outputs, and how decline gating ensures ethical conversational boundaries.</li>
  </ol>

</body>
</html>
"""

with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"[+] Written HTML to {HTML_PATH}")

# Render to PDF via headless Chrome
cmd = [
    CHROME_PATH,
    "--headless=new",
    "--disable-gpu",
    "--no-pdf-header-footer",
    f"--print-to-pdf={PDF_PATH}",
    HTML_PATH,
]

print(f"[*] Rendering PDF via Chrome: {' '.join(cmd)}")
res = subprocess.run(cmd, capture_output=True, text=True)
if res.returncode == 0:
    print(f"[+] Successfully generated PDF: {PDF_PATH}")
    file_size = os.path.getsize(PDF_PATH)
    print(f"[+] PDF File Size: {file_size:,} bytes")
else:
    print(f"[-] Chrome failed with exit code {res.returncode}: {res.stderr}")
    sys.exit(1)
