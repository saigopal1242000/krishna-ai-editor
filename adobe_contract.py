"""Local timeline interchange validation; does not control Adobe applications."""
import math
from pathlib import Path

def validate_timeline(data):
    """Return normalized timeline data, rejecting unsupported operations."""
    if not isinstance(data, dict) or set(data) != {"version", "clips"} or type(data["version"]) is not int or data["version"] != 1:
        raise ValueError("Unsupported timeline schema")
    clips = data["clips"]
    if not isinstance(clips, list) or not 1 <= len(clips) <= 1000:
        raise ValueError("Invalid clip count")
    result = []
    for clip in clips:
        if not isinstance(clip, dict) or set(clip) != {"source", "start", "duration", "position"}:
            raise ValueError("Unsupported clip fields")
        source = clip["source"]
        if not isinstance(source, str) or not Path(source).is_absolute() or not Path(source).is_file():
            raise ValueError("Expected existing absolute local media path")
        values = []
        for key in ("start", "duration", "position"):
            value = clip[key]
            if type(value) not in (int, float) or not 0 <= value <= 86400 or not math.isfinite(value):
                raise ValueError("Invalid timeline time")
            values.append(float(value))
        start, duration, position = values
        if duration <= 0 or start + duration > 86400 or position + duration > 86400:
            raise ValueError("Invalid clip range")
        result.append({"source": source, "start": start, "duration": duration, "position": position})
    result.sort(key=lambda clip: clip["position"])
    end = 0.0
    for clip in result:
        if clip["position"] < end - 1e-9:
            raise ValueError("Overlapping clips are not supported")
        end = clip["position"] + clip["duration"]
    return {"version": 1, "clips": result}
