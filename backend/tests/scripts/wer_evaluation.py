"""
WER (Word Error Rate) Evaluation Script
Runs faster-whisper on /sample_data audio files and compares to expected transcripts.
Prints a table of WER per file and overall average.
"""
import os
import sys
import json

# Allow running from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

try:
    from jiwer import wer as compute_wer, Compose, ToLowerCase, RemovePunctuation, Strip
    JIWER_OK = True
except ImportError:
    JIWER_OK = False
    print("[WARN] jiwer not installed — install with: pip install jiwer")

SAMPLE_DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "sample_data")

transforms = None
if JIWER_OK:
    transforms = Compose([ToLowerCase(), RemovePunctuation(), Strip()])


def evaluate():
    sample_dir = os.path.abspath(SAMPLE_DATA_DIR)
    if not os.path.exists(sample_dir):
        print(f"[ERROR] sample_data directory not found: {sample_dir}")
        return

    manifest_path = os.path.join(sample_dir, "manifest.json")
    if not os.path.exists(manifest_path):
        print("[ERROR] manifest.json not found in sample_data/")
        return

    with open(manifest_path) as f:
        manifest = json.load(f)

    print("\n" + "=" * 70)
    print(f"{'File':<35} {'WER':>8} {'Ref Words':>12} {'Hyp Words':>12}")
    print("=" * 70)

    total_wer = 0
    count = 0
    results = []

    for entry in manifest:
        audio_file = os.path.join(sample_dir, entry["audio"])
        reference = entry["transcript"]

        if not os.path.exists(audio_file):
            print(f"{entry['audio']:<35} {'[MISSING]':>8}")
            continue

        try:
            # Try real transcription
            from app.services.transcription_service import transcribe_audio
            os.environ.setdefault("WHISPER_MODEL_SIZE", "base")
            os.environ.setdefault("WHISPER_DEVICE", "cpu")
            os.environ.setdefault("WHISPER_COMPUTE_TYPE", "int8")
            result = transcribe_audio(audio_file)
            hypothesis = result["text"]
        except Exception as e:
            print(f"{entry['audio']:<35} [TRANSCRIPTION ERROR: {e}]")
            continue

        if JIWER_OK:
            error_rate = compute_wer(
                transforms(reference),
                transforms(hypothesis),
            )
            ref_words = len(reference.split())
            hyp_words = len(hypothesis.split())
            print(f"{entry['audio']:<35} {error_rate:>7.1%} {ref_words:>12} {hyp_words:>12}")
            total_wer += error_rate
            count += 1
            results.append({"file": entry["audio"], "wer": error_rate})
        else:
            print(f"{entry['audio']:<35} [jiwer not available]")

    if count > 0:
        avg_wer = total_wer / count
        print("=" * 70)
        print(f"{'AVERAGE WER':<35} {avg_wer:>7.1%}")
        print("=" * 70)
        return {"results": results, "average_wer": avg_wer}
    return {}


if __name__ == "__main__":
    evaluate()
