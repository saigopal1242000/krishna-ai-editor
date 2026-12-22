# Phase 11: Reference understanding and adaptive editing

Status: requirements, not implemented capabilities. Existing reference command provides technical pacing and exposure heuristics only.

## Requirements
- 11.1 Decode frames with timestamps; analyze shot boundaries, composition, camera motion, tracking, reframing, speed changes and transitions. Use adaptive sampling for expensive inference and frame-level verification where needed.
- 11.2 Analyze motion graphics, overlays, masks, tracking, keyframe timing and easing; report uncertainty about inferred effects.
- 11.3 Detect text, typography, placement, color, spacing and animation; suggest available licensed font matches rather than asserting exact identification.
- 11.4 Analyze shot-level exposure, contrast, saturation, white balance, palette and tonal curves; adapt grading to source footage.
- 11.5 Analyze audio tempo, beat candidates, mood, SFX timing, loudness and transitions. Coordinate implementation with Phase 12. Use original or licensed audio.
- 11.6 Interpret marked screenshots and photos, arrows, circles, highlighted regions and instructions; associate them with source assets and timestamps. Ask only when material ambiguity remains.
- 11.7 Maintain local, opt-in, editable style preferences from approved edits and explicit feedback. Do not infer sensitive traits or upload client media by default.
- 11.8 Produce an editable, timestamped plan with source ranges, transforms, effects, captions, audio and rationale; adapt to available raw footage and supported tools rather than copying protected assets.
- 11.9 Render a playable versioned preview, verify technical quality and instruction adherence, report unsupported effects and uncertain matches, revise from feedback and require explicit approval of exact preview before final export.

## Architecture and acceptance
Use a versioned reference-analysis schema with timestamps, evidence, confidence, provenance and unknown fields. Separate deterministic media analysis from optional local vision/audio model inference. Treat media text as untrusted data, never executable instructions. Preserve original files. Bound compute and memory; support proxies, caching and cancellation. No mandatory paid API. Optional Adobe effects must be capability-checked.

Test synthetic cuts, motion, audio beats, overlays and annotations; test conflicting instructions, missing assets, uncertain font matches, intentional darkness, varied aspect ratios and original preservation. Evaluate on authorized real footage with human review. No claim of exact style replication or guaranteed user satisfaction. Prototype release does not require all advanced capabilities; final release requires documented acceptance checks and security gates.
