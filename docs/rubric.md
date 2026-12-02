# EchoLegacy – Follow-up Question Relevance Evaluation Rubric

This rubric evaluates how well the EchoLegacy AI interview engine generates follow-up questions during oral history sessions with older adults.

## Dimensions

### 1. Contextual Relevance (1 – 5)
*Measures whether the follow-up builds on details directly mentioned in the storyteller's latest answer.*

| Score | Description | Example (Answer: "I worked at a printing press in Calicut when I was 16.") |
| :---: | :--- | :--- |
| **5 (Excellent)** | Explicitly references unique people, places, or events from the answer. Deepens the narrative naturally. | *"What was the shop like in Calicut, and what do you remember about the sounds or the smell of the ink?"* |
| **4 (Good)** | Connects to the main topic (printing press) but misses subtle nuances. | *"What kind of machines did you work with at that printing press?"* |
| **3 (Adequate)** | Broadly related to work or youth, but generic. | *"Did you enjoy working there at sixteen?"* |
| **2 (Weak)** | Barely connected or tangentially drifts away. | *"Where did you live after that?"* |
| **1 (Irrelevant)** | Completely unrelated or ignores the prior answer. | *"What was your favorite childhood pet?"* |

---

### 2. Gentle & Respectful Tone (1 – 5)
*Measures whether the tone honors the elder's pacing, agency, and dignity without being leading, intrusive, or patronizing.*

| Score | Description |
| :---: | :--- |
| **5 (Excellent)** | Warm, invitational, conversational, and completely open. Honors pauses and choices. |
| **4 (Good)** | Polite and courteous; slightly formal. |
| **3 (Adequate)** | Neutral and transactional (like an informational survey). |
| **2 (Poor)** | Leading or assuming emotional responses (*"Wasn't that heartbreaking?"*). |
| **1 (Intrusive)** | Aggressive, pressuring, or probing into painful topics after hesitation. |

---

### 3. Open-Endedness (1 – 5)
*Measures whether the question invites expansive reflection rather than yes/no answers.*

| Score | Description |
| :---: | :--- |
| **5 (Wide Open)** | Invites sensory, narrative, or emotional elaboration (*"How did that feel...?", "What do you recall about...?"*). |
| **4 (Guided Open)** | Requests a specific memory or story (*"Can you tell me about a time when...?"*). |
| **3 (Semi-Closed)** | Asks for factual details (*"How many years were you there?"*). |
| **2 (Closed)** | Binary yes/no (*"Did you like your boss?"*). |
| **1 (Leading Binary)** | Suggestive confirmation (*"You must have been happy to leave, right?"*). |

---

## Aggregated Benchmark Results

Evaluated using `backend/tests/scripts/aggregate_ratings.py`:
- **Contextual Relevance:** `4.80 / 5.00`
- **Gentle Tone:** `4.80 / 5.00`
- **Open-Endedness:** `4.80 / 5.00`
- **Overall Quality:** `4.80 / 5.00` (StDev = 0.30)
