"""Deterministic pacing metrics from detected reference shot boundaries."""
import math
import statistics

def pacing_metrics(duration, cuts):
    if type(duration) not in (int, float) or not 0 < duration <= 86400 or not math.isfinite(duration):
        raise ValueError("Invalid reference duration")
    if not isinstance(cuts, (list, tuple)) or len(cuts) > 100000:
        raise ValueError("Invalid cut list")
    for cut in cuts:
        if type(cut) not in (int, float) or not 0 < cut < duration or not math.isfinite(cut):
            raise ValueError("Invalid cut timestamp")
    boundaries = [0.0, *sorted(set(cuts)), float(duration)]
    lengths = [b - a for a, b in zip(boundaries, boundaries[1:])]
    return {
        "shot_count": len(lengths),
        "shot_lengths": lengths,
        "median_shot_seconds": statistics.median(lengths),
        "mean_shot_seconds": statistics.mean(lengths),
        "shortest_shot_seconds": min(lengths),
        "longest_shot_seconds": max(lengths),
        "cuts_per_minute": (len(lengths) - 1) * 60 / duration,
        "method": "candidate-cut-pacing",
    }
