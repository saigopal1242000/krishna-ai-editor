"""Basic local PCM audio metrics; no speech or music recognition."""
import math

def pcm_levels(samples):
    if not samples or len(samples) > 1000000:
        raise ValueError("Expected bounded nonempty PCM sample block")
    peak = total = 0.0
    clipped = 0
    for value in samples:
        if type(value) not in (int, float) or not -1 <= value <= 1 or not math.isfinite(value):
            raise ValueError("Expected normalized finite PCM samples")
        peak = max(peak, abs(value))
        total += value * value
        clipped += abs(value) >= 0.999
    rms = math.sqrt(total / len(samples))
    return {"peak_dbfs": 20 * math.log10(peak) if peak else None,
            "rms_dbfs": 20 * math.log10(rms) if rms else None,
            "near_full_scale_fraction": clipped / len(samples),
            "sample_count": len(samples)}
