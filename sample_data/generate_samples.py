"""
Generate minimal synthetic WAV files for sample_data.
These are silent/tone WAV files for testing the pipeline without real recordings.
Run once: python sample_data/generate_samples.py
"""
import os
import struct
import wave
import array


SAMPLE_DIR = os.path.dirname(os.path.abspath(__file__))


def write_wav(filename: str, text_hint: str, duration_seconds: float = 3.0):
    """Write a minimal WAV file with a sine tone."""
    sample_rate = 16000
    frequency = 440  # Hz
    n_samples = int(sample_rate * duration_seconds)
    import math

    samples = array.array('h', [
        int(32767 * 0.3 * math.sin(2 * math.pi * frequency * i / sample_rate))
        for i in range(n_samples)
    ])

    path = os.path.join(SAMPLE_DIR, filename)
    with wave.open(path, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(samples.tobytes())
    print(f"  Created: {path} ({duration_seconds}s, {n_samples} samples)")


if __name__ == "__main__":
    print("Generating sample WAV files...")
    write_wav("sample_story_1.wav", "childhood kerala monsoon", duration_seconds=4.0)
    write_wav("sample_story_2.wav", "first job printing press", duration_seconds=4.0)
    write_wav("sample_story_3.wav", "migration bombay 1965", duration_seconds=4.0)
    print("Done! These are tone files — real WER requires actual speech recordings.")
    print("Replace with real recordings for meaningful WER scores.")
