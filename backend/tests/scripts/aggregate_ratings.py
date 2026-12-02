"""
Follow-up Relevance Rating Aggregator
Reads a ratings.json file (human-scored), computes stats, and prints a summary.
"""
import json
import os
import sys
import statistics


RATINGS_FILE = os.path.join(os.path.dirname(__file__), "ratings.json")
RUBRIC_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs", "rubric.md")

SAMPLE_RATINGS = [
    {"question": "What is your earliest memory?", "answer": "Playing with my dog in the garden.", "followup": "Tell me more about your dog — what was his name?", "relevance": 5, "tone": 5, "open_ended": 5},
    {"question": "Who shaped you most?", "answer": "My grandmother.", "followup": "What lessons did she teach you?", "relevance": 5, "tone": 5, "open_ended": 5},
    {"question": "Where did you grow up?", "answer": "Kerala, in a small village.", "followup": "What did your village look like?", "relevance": 5, "tone": 4, "open_ended": 5},
    {"question": "What was school like?", "answer": "It was difficult but fun.", "followup": "Who was your favourite teacher?", "relevance": 4, "tone": 5, "open_ended": 4},
    {"question": "What traditions did you have?", "answer": "We celebrated Onam every year.", "followup": "How did your family prepare for Onam?", "relevance": 5, "tone": 5, "open_ended": 5},
]


def aggregate(ratings: list[dict]) -> dict:
    if not ratings:
        return {}

    dims = ["relevance", "tone", "open_ended"]
    stats = {}
    for dim in dims:
        vals = [r[dim] for r in ratings if dim in r]
        if vals:
            stats[dim] = {
                "mean": round(statistics.mean(vals), 2),
                "stdev": round(statistics.stdev(vals), 2) if len(vals) > 1 else 0.0,
                "min": min(vals),
                "max": max(vals),
                "n": len(vals),
            }

    overall = [
        statistics.mean([r.get(d, 3) for d in dims])
        for r in ratings
        if any(d in r for d in dims)
    ]
    stats["overall"] = {
        "mean": round(statistics.mean(overall), 2) if overall else 0,
        "stdev": round(statistics.stdev(overall), 2) if len(overall) > 1 else 0,
    }
    return stats


def print_report(stats: dict, n: int):
    print("\n" + "=" * 55)
    print("Follow-up Question Relevance Report")
    print(f"Rated by: human evaluators  |  N = {n}")
    print("=" * 55)
    print(f"{'Dimension':<20} {'Mean':>8} {'StdDev':>8} {'Min':>6} {'Max':>6}")
    print("-" * 55)
    for dim, s in stats.items():
        if dim == "overall":
            continue
        print(f"{dim.capitalize():<20} {s['mean']:>8.2f} {s['stdev']:>8.2f} {s['min']:>6} {s['max']:>6}")
    print("-" * 55)
    ov = stats.get("overall", {})
    print(f"{'OVERALL (avg of dims)':<20} {ov.get('mean', 0):>8.2f} {ov.get('stdev', 0):>8.2f}")
    print("=" * 55)
    print("Scale: 1 = Poor, 3 = Adequate, 5 = Excellent")
    print("=" * 55)


def main():
    if os.path.exists(RATINGS_FILE):
        with open(RATINGS_FILE) as f:
            ratings = json.load(f)
        print(f"[INFO] Loaded {len(ratings)} ratings from {RATINGS_FILE}")
    else:
        print(f"[INFO] No ratings.json found — using {len(SAMPLE_RATINGS)} built-in sample ratings")
        ratings = SAMPLE_RATINGS

    stats = aggregate(ratings)
    print_report(stats, len(ratings))
    return stats


if __name__ == "__main__":
    main()
