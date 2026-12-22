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


def energy_onsets(samples, sample_rate=16000):
    """Return candidate energy rises, not verified musical beats."""
    pcm_levels(samples)
    if type(sample_rate) is not int or not 8000 <= sample_rate <= 48000:
        raise ValueError("Unsupported sample rate")
    hop = sample_rate // 50
    energies = [sum(v*v for v in samples[i:i+hop])/hop
                for i in range(0, len(samples)-hop+1, hop)]
    candidates = []
    for i in range(5, len(energies)):
        baseline = sum(energies[i-5:i])/5
        if energies[i] > max(0.0001, baseline*3) and (
                not candidates or i*hop/sample_rate-candidates[-1] >= 0.15):
            candidates.append(i*hop/sample_rate)
    return candidates
