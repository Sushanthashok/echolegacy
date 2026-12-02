"""
Idempotent multi-family sample data seeder for EchoLegacy.

Populates 3 complete families (Nair, Mehta, Rossi) with:
- Storytellers & family members (plus attaching existing suresh@gmail.com to all 3 for easy switching)
- Stories with real spoken TTS WebM audio playback and time-synced StorySegments
- Chronological timeline years + FamilyMilestone entries
- Multi-generation FamilyTreeNode entries
- Linked archival family photographs in story detail + Photos & Videos gallery
- Authentic family comments

Safe to run repeatedly on SQLite or PostgreSQL without duplicating records.
Usage (from S:\\echolegacy\\backend):
    python -m scripts.seed_sample_data
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
import wave
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

# Ensure `app` imports resolve when executed directly or as module
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings
from app.database import SessionLocal
from app.models.family import Family, FamilyMember, FamilyRole, MembershipStatus
from app.models.governance import (
    Comment,
    FamilyMilestone,
    FamilyTreeNode,
    Media,
    MediaType,
)
from app.models.story import (
    ModerationStatus,
    Story,
    StoryPermission,
    StorySegment,
    StoryStatus,
)
from app.models.user import User, UserRole
from app.services import auth_service, storage_service

SEED_PHOTOS_DIR = BACKEND_DIR / "seed_assets" / "photos"


# ── Audio Synthesis Helpers (Windows SAPI -> ffmpeg WebM Opus) ────────────────

def _render_tts_wavs_batch(jobs: list[dict], temp_dir: Path) -> bool:
    """Synthesize all transcript segments to WAV files in a single PowerShell SpeechSynthesizer pass."""
    if sys.platform != "win32":
        return False

    manifest_path = temp_dir / "tts_manifest.json"
    manifest_path.write_text(json.dumps(jobs), encoding="utf-8")

    ps_script = temp_dir / "synth.ps1"
    ps_script.write_text(
        """
param([string]$ManifestPath)
Add-Type -AssemblyName System.Speech
$jobs = Get-Content -Raw -Encoding UTF8 -Path $ManifestPath | ConvertFrom-Json
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$installed = @($synth.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name })
foreach ($job in $jobs) {
    if ($job.voice -and ($installed -contains $job.voice)) {
        $synth.SelectVoice($job.voice)
    }
    $synth.Rate = [int]$job.rate
    $synth.Volume = 100
    $synth.SetOutputToWaveFile($job.wav_path)
    $synth.Speak($job.text)
    $synth.SetOutputToNull()
}
$synth.Dispose()
""".strip(),
        encoding="utf-8",
    )

    try:
        res = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ps_script),
                "-ManifestPath",
                str(manifest_path),
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        return res.returncode == 0
    except Exception as exc:
        print(f"[seed] Windows TTS unavailable ({exc}); falling back to chime WAV.")
        return False


def _make_silence_wav(path: Path, sample_rate: int, channels: int, sampwidth: int, duration_sec: float = 0.35) -> None:
    frames = int(sample_rate * duration_sec)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00" * (frames * channels * sampwidth))


def _make_fallback_tone_wav(path: Path, duration_sec: float = 2.8) -> None:
    import math
    import struct

    sr = 22050
    n_frames = int(sr * duration_sec)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        samples = bytearray()
        for i in range(n_frames):
            t = i / sr
            env = min(1.0, t / 0.1) * max(0.0, 1.0 - t / duration_sec)
            val = int(4200 * env * (math.sin(2 * math.pi * 440 * t) + 0.5 * math.sin(2 * math.pi * 660 * t)))
            samples.extend(struct.pack("<h", max(-32767, min(32767, val))))
        wf.writeframes(bytes(samples))


def _build_story_audio_map(story_specs: list[dict]) -> dict[str, tuple[bytes, list[dict], float]]:
    """
    Generate spoken .webm (Opus) audio bytes and millisecond-exact StorySegment timings
    for each story spec in `story_specs`.
    Returns: { story_id: (webm_bytes, timed_segments, total_duration_sec) }
    """
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg is required to transcode spoken audio into WebM.")

    results: dict[str, tuple[bytes, list[dict], float]] = {}

    with tempfile.TemporaryDirectory(prefix="echolegacy_seed_tts_") as tmp:
        tmp_dir = Path(tmp)
        jobs: list[dict] = []
        story_wavs: dict[str, list[tuple[int, str, Path]]] = {}

        for spec in story_specs:
            sid = spec["id"]
            voice = spec.get("voice", "Microsoft Zira Desktop")
            rate = spec.get("rate", -1)
            story_wavs[sid] = []
            for idx, seg_text in enumerate(spec["segments"]):
                wav_path = tmp_dir / f"{sid}_seg_{idx}.wav"
                jobs.append({
                    "wav_path": str(wav_path),
                    "text": seg_text,
                    "voice": voice,
                    "rate": rate,
                })
                story_wavs[sid].append((idx, seg_text, wav_path))

        tts_ok = _render_tts_wavs_batch(jobs, tmp_dir)

        for spec in story_specs:
            sid = spec["id"]
            seg_entries = story_wavs[sid]
            timed_segments: list[dict] = []
            cursor = 0.0
            concat_parts: list[Path] = []
            pause_sec = 0.35

            sr, ch, sw = 22050, 1, 2
            for pos, (idx, seg_text, wav_path) in enumerate(seg_entries):
                if not tts_ok or not wav_path.exists() or wav_path.stat().st_size < 100:
                    _make_fallback_tone_wav(wav_path, max(2.2, len(seg_text.split()) * 0.35))

                with wave.open(str(wav_path), "rb") as wf:
                    sr = wf.getframerate()
                    ch = wf.getnchannels()
                    sw = wf.getsampwidth()
                    dur = wf.getnframes() / float(sr)

                start_sec = round(cursor, 2)
                end_sec = round(cursor + dur, 2)
                timed_segments.append({
                    "index": idx,
                    "start_sec": start_sec,
                    "end_sec": end_sec,
                    "text": seg_text,
                })
                concat_parts.append(wav_path)
                cursor += dur

                if pos < len(seg_entries) - 1:
                    pause_path = tmp_dir / f"{sid}_pause_{pos}.wav"
                    _make_silence_wav(pause_path, sr, ch, sw, pause_sec)
                    concat_parts.append(pause_path)
                    cursor += pause_sec

            # Concatenate normalized WAV frames cleanly in Python
            combined_wav = tmp_dir / f"{sid}_combined.wav"
            with wave.open(str(combined_wav), "wb") as out_wf:
                out_wf.setnchannels(ch)
                out_wf.setsampwidth(sw)
                out_wf.setframerate(sr)
                for part in concat_parts:
                    with wave.open(str(part), "rb") as in_wf:
                        out_wf.writeframes(in_wf.readframes(in_wf.getnframes()))

            out_webm = tmp_dir / f"{sid}_master.webm"
            ff = subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-i",
                    str(combined_wav),
                    "-c:a",
                    "libopus",
                    "-b:a",
                    "48k",
                    str(out_webm),
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if ff.returncode != 0 or not out_webm.exists():
                raise RuntimeError(f"ffmpeg failed for {sid}: {ff.stderr}")

            results[sid] = (out_webm.read_bytes(), timed_segments, round(cursor, 2))

    return results


# ── Seed Dataset Definitions ──────────────────────────────────────────────────

STORY_SPECS: list[dict] = [
    # Family 1: Nair Family (upgrade existing 4 stories lacking audio + preserve story 5)
    {
        "id": "55eea6d2-ab7a-4936-abce-09cb36c3c27b",
        "family_id": "fam_nair_01",
        "storyteller_email": "parvati@echolegacy.demo",
        "title": "Monsoon Memories",
        "summary": "Childhood monsoon evenings in Kerala sitting on the wooden veranda with Grandmother, learning traditional rice pudding while rain scented the earth.",
        "timeline_year": "1952",
        "timeline_confidence": "exact",
        "life_stage": "childhood",
        "keywords": ["monsoon", "veranda", "rice pudding", "Kerala", "grandmother"],
        "themes": ["Childhood", "Family & Heritage", "Nature & Land"],
        "people": [{"name": "Grandmother", "relationship": "Maternal Grandmother"}],
        "places": ["Kerala Village", "Ancestral Veranda"],
        "voice": "Microsoft Hazel Desktop",
        "rate": -1,
        "photo": ("nair_monsoon.jpg", "Monsoon Veranda in Kerala", "The shaded wooden veranda where Grandmother told monsoon stories beside the brass lamp."),
        "segments": [
            "I grew up in a small village in Kerala.",
            "The monsoon rains were my favourite time of year.",
            "My grandmother would tell us stories about the old days, sitting on the veranda while the rain came down.",
            "She taught me how to cook rice pudding the traditional way.",
            "The smell of wet earth after the first rains — I can still feel it.",
        ],
    },
    {
        "id": "4e3eb11f-5d12-45ec-a94c-acb520e8e77c",
        "family_id": "fam_nair_01",
        "storyteller_email": "parvati@echolegacy.demo",
        "title": "The Printing Press",
        "summary": "At sixteen in Calicut, learning discipline, craft, and pride while typesetting newspapers and wedding invitations under Mr. Menon.",
        "timeline_year": "1960",
        "timeline_confidence": "exact",
        "life_stage": "work",
        "keywords": ["printing press", "Calicut", "ink", "Mr. Menon", "craftsmanship"],
        "themes": ["Work & Calling", "Family & Heritage"],
        "people": [{"name": "Mr. Menon", "relationship": "Printing Press Owner"}],
        "places": ["Calicut"],
        "voice": "Microsoft Hazel Desktop",
        "rate": -1,
        "photo": ("nair_press.jpg", "Calicut Letterpress Workshop (1960s)", "Cast-iron press rollers and wooden type trays where our family's first steady wage began."),
        "segments": [
            "My first job was at a small printing press in Calicut.",
            "I was sixteen years old.",
            "The owner, Mr. Menon, was very strict but fair.",
            "I learned more about hard work in that press than in all my years of school.",
            "We printed newspapers and wedding invitations.",
            "The smell of ink in the morning — that is what I remember most.",
        ],
    },
    {
        "id": "1c892008-49fb-4845-b5cf-b694a256e1e6",
        "family_id": "fam_nair_01",
        "storyteller_email": "parvati@echolegacy.demo",
        "title": "New City, Old Roots",
        "summary": "Moving from Kerala to bustling Bombay in 1965, easing homesickness by cooking Onam feasts and building a warm Malayali community.",
        "timeline_year": "1965",
        "timeline_confidence": "exact",
        "life_stage": "migration",
        "keywords": ["Bombay", "Onam", "migration", "community", "Malayali"],
        "themes": ["Migration & Identity", "Traditions & Culture", "Community"],
        "people": [{"name": "Malayali community", "relationship": "Neighbours & Friends"}],
        "places": ["Bombay (Mumbai)", "Kerala"],
        "voice": "Microsoft Hazel Desktop",
        "rate": -1,
        "photo": ("nair_onam.jpg", "Bombay Onam Sadya Table (1965)", "Banana-leaf Onam feast shared with fellow Kerala families in our very first Mumbai apartment."),
        "segments": [
            "When I moved to Bombay in 1965, everything was different.",
            "The city never slept.",
            "I was homesick for the first few months.",
            "But I found a community of people from Kerala and that helped.",
            "We would celebrate Onam together and cook traditional food to remind us of home.",
            "Bombay taught me that you can carry your roots wherever you go.",
        ],
    },
    {
        "id": "7a4acb58-b862-41b4-843a-9ec57cff1d1e",
        "family_id": "fam_nair_01",
        "storyteller_email": "parvati@echolegacy.demo",
        "title": "A Life Well Remembered",
        "summary": "Reflections on evening prayers beneath the courtyard lantern, hand-stitched school satchels, and keeping elders' patience alive for the next generation.",
        "timeline_year": "1978",
        "timeline_confidence": "approximate",
        "life_stage": "family",
        "keywords": ["brass lamp", "courtyard", "children", "values", "patience"],
        "themes": ["Family & Heritage", "Traditions & Culture"],
        "people": [{"name": "Arjun Nair", "relationship": "Son"}],
        "places": ["Mumbai Courtyard", "Palakkad"],
        "voice": "Microsoft Hazel Desktop",
        "rate": -1,
        "photo": None,
        "segments": [
            "By the late nineteen seventies, our Mumbai flat was full of schoolbooks and laughter.",
            "Every twilight we lit the small brass lamp before dinner, just as my mother had done.",
            "Even when money was tight, no cousin or neighbour ever left our table hungry.",
            "Arjun used to ask why I saved every handwritten letter inside an old biscuit tin.",
            "Today, hearing those letters read aloud reminds me that patience and kindness outlive everything else.",
        ],
    },

    # Family 2: Mehta Family (Ahmedabad & Chicago)
    {
        "id": "mehta-story-01",
        "family_id": "fam_mehta_02",
        "storyteller_email": "kamla@echolegacy.demo",
        "title": "Courtyard Kites of Uttarayan",
        "summary": "Golden January afternoons on old Ahmedabad sandstone terraces, tangled cotton manjha spools, and steaming pots of winter undhiyu shared across neighbouring roofs.",
        "timeline_year": "1958",
        "timeline_confidence": "exact",
        "life_stage": "childhood",
        "keywords": ["Uttarayan", "kites", "Ahmedabad", "rooftop", "undhiyu"],
        "themes": ["Childhood", "Traditions & Culture", "Community"],
        "people": [
            {"name": "Harish Mehta", "relationship": "Father"},
            {"name": "Shanta Mehta", "relationship": "Mother"},
        ],
        "places": ["Old Ahmedabad Pol", "Gujarat"],
        "voice": "Microsoft Zira Desktop",
        "rate": -1,
        "photo": ("mehta_kites.jpg", "Uttarayan Kites Over Old Ahmedabad (1958)", "Diamond paper kites and wooden string spools along our sandstone terrace at sunset."),
        "segments": [
            "Every January fourteenth in old Ahmedabad, the sky vanished behind thousands of bright paper kites.",
            "My brothers and I climbed onto the sandstone rooftop before seven in the morning with wooden spools of cotton string.",
            "From the courtyard below, Mother sent up brass flasks of ginger chai and warm clay bowls of spiced undhiyu.",
            "Whenever a rival kite drifted loose, children raced down the narrow pol alleys cheering as though we had won a championship.",
            "Those sunny rooftops taught us how close neighbours could be when everyone shared the same breeze.",
        ],
    },
    {
        "id": "mehta-story-02",
        "family_id": "fam_mehta_02",
        "storyteller_email": "kamla@echolegacy.demo",
        "title": "Two Suitcases to O'Hare",
        "summary": "Arriving in freezing Chicago in November 1974 with two strapped leather suitcases, a round brass masala box, and unshakeable hope for a new life.",
        "timeline_year": "1974",
        "timeline_confidence": "exact",
        "life_stage": "migration",
        "keywords": ["Chicago", "O'Hare", "suitcases", "masala box", "winter"],
        "themes": ["Migration & Identity", "Family & Heritage"],
        "people": [{"name": "Vikram Mehta", "relationship": "Husband"}],
        "places": ["Ahmedabad", "Chicago"],
        "voice": "Microsoft Zira Desktop",
        "rate": -1,
        "photo": ("mehta_suitcases.jpg", "First Chicago Winter (1974)", "Two strapped suitcases, Mother's engraved masala box, and our brass diya beside a frosted window."),
        "segments": [
            "When Vikram and I landed at O'Hare in November nineteen seventy four, snow was falling for the first time in our lives.",
            "Everything we owned fit inside two brown leather suitcases tied tight with cotton luggage straps.",
            "Wrapped between woollen sweaters sat Mother's round brass spice box and a tiny diya for Diwali.",
            "Our first studio apartment near Devon Avenue had radiators that clanked all night like an old steam train.",
            "Yet the moment turmeric and cumin warmed the stove, three thousand miles of ocean somehow felt much shorter.",
        ],
    },
    {
        "id": "mehta-story-03",
        "family_id": "fam_mehta_02",
        "storyteller_email": "kamla@echolegacy.demo",
        "title": "Sundays at the Textile Shop",
        "summary": "Building the family silk and handloom boutique on Devon Avenue, balancing clothbound ledgers with Vikram while teaching Rohan arithmetic at the wooden counter.",
        "timeline_year": "1982",
        "timeline_confidence": "exact",
        "life_stage": "work",
        "keywords": ["textile shop", "Devon Avenue", "silk saris", "ledger", "family business"],
        "themes": ["Work & Calling", "Family & Heritage", "Community"],
        "people": [
            {"name": "Rohan Mehta", "relationship": "Son"},
            {"name": "Meera Mehta", "relationship": "Daughter"},
        ],
        "places": ["Devon Avenue, Chicago"],
        "voice": "Microsoft Zira Desktop",
        "rate": -1,
        "photo": ("mehta_textiles.jpg", "Mehta Silks & Handloom Store (1982)", "Shelves of emerald and saffron silk saris beside the clothbound ledger book on Devon Avenue."),
        "segments": [
            "By nineteen eighty two, we saved enough from overtime shifts to rent a bright corner storefront on Devon Avenue.",
            "Before opening each Sunday, we steamed stacks of Banarasi silk saris until the whole shop smelled of cedar and cotton.",
            "Young Rohan sat behind the oak counter checking yardage columns inside our thick clothbound ledger.",
            "Brides and grandmothers travelled from three states just to compare border patterns over cups of cardamom tea.",
            "That little storefront put both our children through university and became a living room for the entire neighbourhood.",
        ],
    },

    # Family 3: Rossi Family (Florence & Boston)
    {
        "id": "rossi-story-01",
        "family_id": "fam_rossi_03",
        "storyteller_email": "lucia@echolegacy.demo",
        "title": "Olive Harvest in the Arno Hills",
        "summary": "Crisp November mornings gathering olives into woven reed baskets in San Casciano, ending around the stone mill with warm grilled bread and peppery green oil.",
        "timeline_year": "1954",
        "timeline_confidence": "exact",
        "life_stage": "childhood",
        "keywords": ["olive harvest", "Tuscany", "San Casciano", "olive oil", "wicker baskets"],
        "themes": ["Childhood", "Nature & Land", "Traditions & Culture"],
        "people": [
            {"name": "Antonio Rossi", "relationship": "Father"},
            {"name": "Sofia Rossi", "relationship": "Mother"},
        ],
        "places": ["San Casciano, Florence", "Tuscany"],
        "voice": "Microsoft David Desktop",
        "rate": -1,
        "photo": ("rossi_olives.jpg", "Tuscan Olive Grove Harvest (1954)", "Woven baskets filled with early-November olives along the hills south of Florence."),
        "segments": [
            "Every November before dawn frost settled over the Arno valley, my father draped canvas sheets beneath the old olive trees.",
            "My sisters and I combed the silvery branches by hand until our wicker baskets brimmed with green and purple fruit.",
            "At dusk we hauled the sacks to the stone mill where wooden wheels groaned and filled the air with a sharp grassy scent.",
            "Mother toasted thick slices of farmhouse bread over oak embers and drizzled the very first bright green oil on top.",
            "Nothing in any restaurant since has ever matched the taste of that first harvest evening.",
        ],
    },
    {
        "id": "rossi-story-02",
        "family_id": "fam_rossi_03",
        "storyteller_email": "lucia@echolegacy.demo",
        "title": "Across the Atlantic by Steamer",
        "summary": "Sailing from Genoa to Boston Harbor in October 1963 with cedar-lined trunks, accordions on the lower deck, and lantern-lit fog welcoming our new home.",
        "timeline_year": "1963",
        "timeline_confidence": "exact",
        "life_stage": "migration",
        "keywords": ["steamer", "Boston Harbor", "Genoa", "trunks", "ocean liner"],
        "themes": ["Migration & Identity", "Family & Heritage"],
        "people": [{"name": "Lorenzo Rossi", "relationship": "Husband"}],
        "places": ["Genoa", "Boston Harbor"],
        "voice": "Microsoft Zira Desktop",
        "rate": -1,
        "photo": ("rossi_harbor.jpg", "Harbor Trunks at Boston Pier (1963)", "Steamer trunks strapped tight on the wooden pier as harbor lanterns glowed through morning mist."),
        "segments": [
            "In October nineteen sixty three, Lorenzo and I boarded the ocean liner in Genoa with two strapped wooden trunks.",
            "For eight rolling days across the Atlantic, families gathered on deck with accordions and tins of almond biscotti.",
            "At night I held onto a tiny linen pouch of olive leaves from our Tuscan hill so we would never forget where we started.",
            "When Boston Harbor emerged through silver autumn mist, the dock lanterns shone like constellations.",
            "Stepping down the gangplank was terrifying, yet every friendly wave from the pier told us we would belong.",
        ],
    },
    {
        "id": "rossi-story-03",
        "family_id": "fam_rossi_03",
        "storyteller_email": "lucia@echolegacy.demo",
        "title": "The Brick Oven on Hanover Street",
        "summary": "Firing the brick hearth at four every morning in Boston's North End, baking sesame-crusted loaves with Grandmother's forty-year sourdough starter.",
        "timeline_year": "1971",
        "timeline_confidence": "exact",
        "life_stage": "traditions",
        "keywords": ["bakery", "Hanover Street", "brick oven", "sourdough", "Boston"],
        "themes": ["Traditions & Culture", "Work & Calling", "Community"],
        "people": [
            {"name": "Marco Rossi", "relationship": "Son"},
            {"name": "Giulia Rossi", "relationship": "Daughter"},
        ],
        "places": ["Hanover Street, Boston"],
        "voice": "Microsoft Zira Desktop",
        "rate": -1,
        "photo": ("rossi_bakery.jpg", "Rossi Hearth Bakery, Hanover Street (1971)", "Golden sesame-crusted loaves resting beside the brick hearth oven before the morning rush."),
        "segments": [
            "By nineteen seventy one our little corner bakery on Hanover Street fired its brick hearth every morning at four o'clock sharp.",
            "We kept Grandmother Sofia's wild sourdough starter alive in a stoneware crock that had crossed the Atlantic with us.",
            "Marco stood on an overturned crate dusting sesame seeds across warm braids before they slid onto the long wooden peel.",
            "Dockworkers, nurses, and schoolteachers followed the crust aroma down the cobblestone alley before sunrise.",
            "Even today, whenever Marco breaks open a warm loaf at Sunday dinner, the brick oven still hums inside our kitchen.",
        ],
    },
]


def _get_or_create_user(
    db: Session,
    *,
    email: str,
    name: str,
    role: UserRole,
    password: str = "demo1234",
    primary_family_id: Optional[str] = None,
) -> User:
    u = db.query(User).filter(User.email == email.lower()).first()
    if u:
        if primary_family_id and not u.family_id:
            u.family_id = primary_family_id
        return u
    u = User(
        email=email.lower(),
        name=name,
        role=role,
        password_hash=auth_service.hash_password(password),
        family_id=primary_family_id,
        is_active=True,
    )
    db.add(u)
    db.flush()
    return u


def _ensure_family(
    db: Session,
    *,
    family_id: str,
    name: str,
    description: str,
    location: str,
    invite_code: str,
    created_by: str,
) -> Family:
    fam = db.query(Family).filter(Family.id == family_id).first()
    if fam:
        return fam
    fam = Family(
        id=family_id,
        name=name,
        description=description,
        location=location,
        invite_code=invite_code,
        created_by=created_by,
    )
    db.add(fam)
    db.flush()
    return fam


def _ensure_membership(
    db: Session,
    *,
    family_id: str,
    user_id: str,
    role: FamilyRole = FamilyRole.member,
    is_primary_owner: bool = False,
) -> None:
    existing = (
        db.query(FamilyMember)
        .filter(FamilyMember.family_id == family_id, FamilyMember.user_id == user_id)
        .first()
    )
    if existing:
        existing.status = MembershipStatus.active
        return
    db.add(
        FamilyMember(
            family_id=family_id,
            user_id=user_id,
            role=role,
            is_primary_owner=is_primary_owner,
            status=MembershipStatus.active,
        )
    )


def _seed_photo(
    db: Session,
    *,
    family_id: str,
    story_id: str,
    uploaded_by: str,
    photo_filename: str,
    title: str,
    caption: str,
) -> None:
    existing = (
        db.query(Media)
        .filter(Media.family_id == family_id, Media.story_id == story_id, Media.title == title)
        .first()
    )
    if existing and storage_service.exists(existing.file_path):
        return

    src_path = SEED_PHOTOS_DIR / photo_filename
    if not src_path.exists():
        print(f"[seed] Warning: seed photo missing: {src_path}")
        return

    data = src_path.read_bytes()
    settings = get_settings()
    media_id = existing.id if existing else str(uuid.uuid4())
    stored_ref = storage_service.save_bytes(
        key=f"media/family_{family_id}_{media_id}.jpg",
        data=data,
        content_type="image/jpeg",
        local_dir=settings.media_storage_path,
    )

    if existing:
        existing.file_path = stored_ref
        existing.file_size = len(data)
        existing.mime_type = "image/jpeg"
        existing.caption = caption
    else:
        db.add(
            Media(
                id=media_id,
                family_id=family_id,
                story_id=story_id,
                uploaded_by=uploaded_by,
                media_type=MediaType.photo,
                file_path=stored_ref,
                title=title,
                caption=caption,
                mime_type="image/jpeg",
                file_size=len(data),
            )
        )


def _seed_milestones(db: Session, family_id: str, created_by: str, milestones: list[tuple[int, str, str, str]]) -> None:
    for year, title, category, description in milestones:
        exists = (
            db.query(FamilyMilestone)
            .filter(FamilyMilestone.family_id == family_id, FamilyMilestone.year == year, FamilyMilestone.title == title)
            .first()
        )
        if not exists:
            db.add(
                FamilyMilestone(
                    family_id=family_id,
                    created_by=created_by,
                    year=year,
                    title=title,
                    category=category,
                    description=description,
                )
            )


def _seed_tree_nodes(db: Session, family_id: str, created_by: str, nodes: list[dict]) -> None:
    existing_count = db.query(FamilyTreeNode).filter(FamilyTreeNode.family_id == family_id).count()
    if existing_count > 0:
        return

    id_map: dict[str, str] = {}
    for node in nodes:
        nid = str(uuid.uuid4())
        id_map[node["key"]] = nid
        parent_id = id_map.get(node.get("parent_key", "")) if node.get("parent_key") else None
        db.add(
            FamilyTreeNode(
                id=nid,
                family_id=family_id,
                created_by=created_by,
                name=node["name"],
                relationship_label=node["relationship_label"],
                generation_level=node["generation_level"],
                birth_year=node.get("birth_year"),
                spouse_name=node.get("spouse_name"),
                parent_node_id=parent_id,
                bio=node.get("bio"),
            )
        )


def _seed_comment(db: Session, family_id: str, story_id: str, user_id: str, content: str) -> None:
    exists = (
        db.query(Comment)
        .filter(Comment.story_id == story_id, Comment.user_id == user_id, Comment.content == content)
        .first()
    )
    if not exists:
        db.add(Comment(family_id=family_id, story_id=story_id, user_id=user_id, content=content))


def run_seed() -> None:
    settings = get_settings()
    print("[seed] Generating spoken WebM audio and syncing sample families...")

    # Pre-render spoken WebM clips for all stories missing audio OR needing clean segments
    audio_map = _build_story_audio_map(STORY_SPECS)

    db = SessionLocal()
    try:
        # 1. Users & 3 Families
        parvati = _get_or_create_user(
            db,
            email="parvati@echolegacy.demo",
            name="Parvati Nair",
            role=UserRole.storyteller,
            primary_family_id="fam_nair_01",
        )
        arjun = _get_or_create_user(
            db,
            email="arjun@echolegacy.demo",
            name="Arjun Nair",
            role=UserRole.family_member,
            primary_family_id="fam_nair_01",
        )
        _get_or_create_user(
            db,
            email="admin@echolegacy.demo",
            name="Demo Admin",
            role=UserRole.admin,
            password=os.environ.get("SEED_ADMIN_PASSWORD", "admin1234"),
        )

        kamla = _get_or_create_user(
            db,
            email="kamla@echolegacy.demo",
            name="Kamla Mehta",
            role=UserRole.storyteller,
            primary_family_id="fam_mehta_02",
        )
        rohan = _get_or_create_user(
            db,
            email="rohan@echolegacy.demo",
            name="Rohan Mehta",
            role=UserRole.family_member,
            primary_family_id="fam_mehta_02",
        )

        lucia = _get_or_create_user(
            db,
            email="lucia@echolegacy.demo",
            name="Lucia Rossi",
            role=UserRole.storyteller,
            primary_family_id="fam_rossi_03",
        )
        marco = _get_or_create_user(
            db,
            email="marco@echolegacy.demo",
            name="Marco Rossi",
            role=UserRole.family_member,
            primary_family_id="fam_rossi_03",
        )

        _ensure_family(
            db,
            family_id="fam_nair_01",
            name="Nair Family",
            description="Oral histories, childhood monsoon memories, and traditions bridging Kerala and Mumbai.",
            location="Kerala & Mumbai",
            invite_code="NAIRFA-W7Z1",
            created_by=parvati.id,
        )
        _ensure_family(
            db,
            family_id="fam_mehta_02",
            name="Mehta Family",
            description="Stories of Ahmedabad courtyard kites, Chicago winters, and our family textile shop.",
            location="Ahmedabad & Chicago",
            invite_code="MEHTAF-4K8P",
            created_by=kamla.id,
        )
        _ensure_family(
            db,
            family_id="fam_rossi_03",
            name="Rossi Family",
            description="Tuscan olive harvests, Atlantic steamer crossings, and four generations around our Boston hearth.",
            location="Florence & Boston",
            invite_code="ROSSIF-9M2Q",
            created_by=lucia.id,
        )

        _ensure_membership(db, family_id="fam_nair_01", user_id=parvati.id, role=FamilyRole.admin, is_primary_owner=True)
        _ensure_membership(db, family_id="fam_nair_01", user_id=arjun.id, role=FamilyRole.member)

        _ensure_membership(db, family_id="fam_mehta_02", user_id=kamla.id, role=FamilyRole.admin, is_primary_owner=True)
        _ensure_membership(db, family_id="fam_mehta_02", user_id=rohan.id, role=FamilyRole.member)

        _ensure_membership(db, family_id="fam_rossi_03", user_id=lucia.id, role=FamilyRole.admin, is_primary_owner=True)
        _ensure_membership(db, family_id="fam_rossi_03", user_id=marco.id, role=FamilyRole.member)

        # If local developer account suresh@gmail.com exists, link it to all 3 families for one-click family switching
        suresh = db.query(User).filter(User.email == "suresh@gmail.com").first()
        if suresh:
            for fid in ("fam_nair_01", "fam_mehta_02", "fam_rossi_03"):
                _ensure_membership(db, family_id=fid, user_id=suresh.id, role=FamilyRole.member)

        db.commit()

        user_by_email = {
            "parvati@echolegacy.demo": parvati,
            "arjun@echolegacy.demo": arjun,
            "kamla@echolegacy.demo": kamla,
            "rohan@echolegacy.demo": rohan,
            "lucia@echolegacy.demo": lucia,
            "marco@echolegacy.demo": marco,
        }

        # 2. Seed / upgrade all stories with real audio + synced segments + photos
        for spec in STORY_SPECS:
            sid = spec["id"]
            storyteller = user_by_email[spec["storyteller_email"]]
            webm_bytes, timed_segments, total_dur = audio_map[sid]
            audio_ref = storage_service.save_bytes(
                key=f"audio/story_{sid}_master.webm",
                data=webm_bytes,
                content_type="audio/webm",
                local_dir=settings.audio_storage_path,
            )
            full_transcript = " ".join(seg["text"] for seg in timed_segments)

            story = db.query(Story).filter(Story.id == sid).first()
            if story:
                story.title = spec["title"]
                story.summary = spec["summary"]
                story.full_transcript = full_transcript
                story.keywords = json.dumps(spec["keywords"])
                story.themes = json.dumps(spec["themes"])
                story.people = json.dumps(spec["people"])
                story.places = json.dumps(spec["places"])
                story.timeline_year = spec["timeline_year"]
                story.timeline_confidence = spec["timeline_confidence"]
                story.life_stage = spec["life_stage"]
                story.audio_path = audio_ref
                story.duration_seconds = total_dur
                story.status = StoryStatus.published
                story.permission = StoryPermission.all_family
                story.moderation_status = ModerationStatus.active
                story.enrichment_reviewed = True
                db.query(StorySegment).filter(StorySegment.story_id == sid).delete()
            else:
                story = Story(
                    id=sid,
                    storyteller_id=storyteller.id,
                    family_id=spec["family_id"],
                    title=spec["title"],
                    summary=spec["summary"],
                    full_transcript=full_transcript,
                    keywords=json.dumps(spec["keywords"]),
                    themes=json.dumps(spec["themes"]),
                    people=json.dumps(spec["people"]),
                    places=json.dumps(spec["places"]),
                    timeline_year=spec["timeline_year"],
                    timeline_confidence=spec["timeline_confidence"],
                    life_stage=spec["life_stage"],
                    audio_path=audio_ref,
                    duration_seconds=total_dur,
                    status=StoryStatus.published,
                    permission=StoryPermission.all_family,
                    moderation_status=ModerationStatus.active,
                    enrichment_reviewed=True,
                )
                db.add(story)
            db.flush()

            for seg in timed_segments:
                db.add(
                    StorySegment(
                        story_id=sid,
                        segment_index=seg["index"],
                        start_sec=seg["start_sec"],
                        end_sec=seg["end_sec"],
                        text=seg["text"],
                    )
                )

            if spec.get("photo"):
                pfile, ptitle, pcaption = spec["photo"]
                _seed_photo(
                    db,
                    family_id=spec["family_id"],
                    story_id=sid,
                    uploaded_by=storyteller.id,
                    photo_filename=pfile,
                    title=ptitle,
                    caption=pcaption,
                )

        # Preserve existing recorded story "Evenings on the Grandparents' Steps" while aligning timeline year
        steps_story = db.query(Story).filter(Story.id == "fcd68a9b-c831-4130-ab47-5933a02a5dbe").first()
        if steps_story:
            steps_story.timeline_year = "1956 (Age 6 or 7)"
            steps_story.status = StoryStatus.published
            steps_story.permission = StoryPermission.all_family

        # 3. Timeline Milestones for all 3 families
        _seed_milestones(
            db,
            "fam_nair_01",
            parvati.id,
            [
                (1946, "Birth in Palakkad Homestead", "Birth", "Parvati was born in the ancestral courtyard home surrounded by jackfruit and coconut trees."),
                (1960, "First Job in Calicut", "Achievement", "Started typeset apprenticeship at Menon Printing Press at age sixteen."),
                (1965, "Moved to Bombay", "Migration", "Boarded the coastal train to Mumbai and hosted our family's first Onam dinner."),
                (1992, "Golden Family Gathering", "Milestone", "Three generations of the Nair family reunited in Kerala during monsoon season."),
            ],
        )
        _seed_milestones(
            db,
            "fam_mehta_02",
            kamla.id,
            [
                (1952, "Born in Old Ahmedabad Pol", "Birth", "Kamla was born in a carved sandstone courtyard near Manek Chowk."),
                (1971, "Marriage in Vadodara", "Marriage", "Kamla and Vikram married under marigolds and brass oil lamps."),
                (1974, "Arrived at Chicago O'Hare", "Migration", "Landed with two leather suitcases, a masala tin, and civil engineering admission papers."),
                (1982, "Opened Mehta Silks on Devon Ave", "Achievement", "Launched the family handloom boutique that anchored Sunday gatherings for twenty years."),
            ],
        )
        _seed_milestones(
            db,
            "fam_rossi_03",
            lucia.id,
            [
                (1948, "Born in San Casciano Farmhouse", "Birth", "Lucia grew up amidst terraced olive groves overlooking the Arno valley."),
                (1963, "Crossed the Atlantic to Boston", "Migration", "Sailed from Genoa aboard an ocean liner, arriving at Boston Harbor in autumn mist."),
                (1971, "Hanover Street Bakery Opens", "Achievement", "Fired our neighborhood brick bread oven in Boston's North End at four every morning."),
                (2001, "Grandchildren Visit Florence", "Tradition", "Three generations returned together to press fresh November oil in Tuscany."),
            ],
        )

        # 4. Family Trees for Mehta & Rossi (Nair already has 9 tree nodes)
        _seed_tree_nodes(
            db,
            "fam_mehta_02",
            kamla.id,
            [
                {"key": "harish", "name": "Harish Mehta", "relationship_label": "Grandfather", "generation_level": -2, "birth_year": "1924", "spouse_name": "Shanta Mehta", "bio": "Taught geometry and kite-making on the Ahmedabad terrace."},
                {"key": "shanta", "name": "Shanta Mehta", "relationship_label": "Grandmother", "generation_level": -2, "birth_year": "1928", "spouse_name": "Harish Mehta", "bio": "Sent her engraved brass spice box across the ocean to Chicago."},
                {"key": "kamla", "parent_key": "harish", "name": "Kamla Mehta", "relationship_label": "Mother / Storyteller", "generation_level": -1, "birth_year": "1952", "spouse_name": "Vikram Mehta", "bio": "Co-founder of Mehta Silks on Devon Avenue and family archivist."},
                {"key": "vikram", "parent_key": "harish", "name": "Vikram Mehta", "relationship_label": "Father", "generation_level": -1, "birth_year": "1949", "spouse_name": "Kamla Mehta", "bio": "Structural engineer who arrived in Chicago in snowy 1974."},
                {"key": "rohan", "parent_key": "kamla", "name": "Rohan Mehta", "relationship_label": "Son", "generation_level": 0, "birth_year": "1977", "bio": "Grew up counting silk bolts beside the oak counter."},
                {"key": "meera", "parent_key": "kamla", "name": "Meera Mehta", "relationship_label": "Daughter", "generation_level": 0, "birth_year": "1981", "bio": "Curates the family's festival photographs and audio letters."},
                {"key": "aarav", "parent_key": "rohan", "name": "Aarav Mehta", "relationship_label": "Grandson", "generation_level": 1, "birth_year": "2008", "bio": "Learning Gujarati recipes and interviewing Dadi for school projects."},
            ],
        )
        _seed_tree_nodes(
            db,
            "fam_rossi_03",
            lucia.id,
            [
                {"key": "antonio", "name": "Antonio Rossi", "relationship_label": "Grandfather", "generation_level": -2, "birth_year": "1919", "spouse_name": "Sofia Rossi", "bio": "Tended the family's centuries-old olive orchard in San Casciano."},
                {"key": "sofia", "name": "Sofia Rossi", "relationship_label": "Grandmother", "generation_level": -2, "birth_year": "1923", "spouse_name": "Antonio Rossi", "bio": "Creator of the family's wild sourdough starter."},
                {"key": "lucia", "parent_key": "antonio", "name": "Lucia Rossi", "relationship_label": "Nonna / Storyteller", "generation_level": -1, "birth_year": "1948", "spouse_name": "Lorenzo Rossi", "bio": "Keeper of the Tuscan harvest songs and Boston bakery ledger."},
                {"key": "lorenzo", "parent_key": "antonio", "name": "Lorenzo Rossi", "relationship_label": "Grandfather", "generation_level": -1, "birth_year": "1945", "spouse_name": "Lucia Rossi", "bio": "Master brick-oven baker in Boston's North End."},
                {"key": "marco", "parent_key": "lucia", "name": "Marco Rossi", "relationship_label": "Son", "generation_level": 0, "birth_year": "1968", "bio": "Still wakes at four to knead sesame loaves using Nonna Sofia's starter."},
                {"key": "giulia", "parent_key": "lucia", "name": "Giulia Rossi", "relationship_label": "Daughter", "generation_level": 0, "birth_year": "1972", "bio": "Preserved the ocean-liner trunks and Genoa boarding passes."},
                {"key": "clara", "parent_key": "marco", "name": "Clara Rossi", "relationship_label": "Granddaughter", "generation_level": 1, "birth_year": "2004", "bio": "Digitizing family audio cassettes and baking recipes."},
            ],
        )

        # 5. Family Comments
        _seed_comment(db, "fam_nair_01", "55eea6d2-ab7a-4936-abce-09cb36c3c27b", arjun.id, "Amma, I can still picture the brass lamp glowing on the teak veranda whenever it poured!")
        _seed_comment(db, "fam_nair_01", "1c892008-49fb-4845-b5cf-b694a256e1e6", arjun.id, "Nothing tastes better than your Onam payasam — saving this audio for the grandkids.")
        _seed_comment(db, "fam_mehta_02", "mehta-story-01", rohan.id, "Ba, Aarav listened to your Uttarayan recording twice today and wants to fly kites with you!")
        _seed_comment(db, "fam_mehta_02", "mehta-story-03", rohan.id, "I still remember balancing those yellow cloth ledger columns on Sundays at the Devon shop.")
        _seed_comment(db, "fam_rossi_03", "rossi-story-01", marco.id, "The olive grove photo looks just like the hill behind Uncle Paolo's house — thank you Mamma.")
        _seed_comment(db, "fam_rossi_03", "rossi-story-03", marco.id, "Sofia's sourdough crock is still bubbling right beside the hearth today!")

        db.commit()
        print("[seed] Done! 3 families, 11 total audio-enabled stories, 9 heritage photos, milestones, trees, and comments synced.")
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
