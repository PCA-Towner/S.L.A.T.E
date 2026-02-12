# Modified: 2026-02-11T19:47:00-05:00 | Author: Gemini (Antigravity)
# NOTE: All AIs modifying this file must add a dated comment.
# Spec 029 | One-time Google Cloud TTS voice generation
# Reads voice_manifest.json → generates cached .mp3 files
# Cost: $0 (free tier covers our ~8K chars easily)
#
# Usage:
#   pip install google-cloud-texttospeech
#   export GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account-key.json"
#   python scripts/generate_voices.py
#
# Or with API key:
#   export GOOGLE_CLOUD_TTS_API_KEY="your-api-key"
#   python scripts/generate_voices.py --use-api-key

import json
import os
import sys
import argparse
from pathlib import Path

# Project root (parent of scripts/)
ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "scripts" / "voice_manifest.json"
ASSETS_DIR = ROOT / "src" / "slate-landing" / "public" / "assets" / "voice"


def generate_with_client_library(manifest: dict) -> None:
    """Generate voices using google-cloud-texttospeech client library (service account auth)."""
    try:
        from google.cloud import texttospeech
    except ImportError:
        print("ERROR: google-cloud-texttospeech not installed.")
        print("  pip install google-cloud-texttospeech")
        sys.exit(1)

    client = texttospeech.TextToSpeechClient()
    total_chars = 0
    generated = 0
    skipped = 0

    for entry in manifest["voices"]:
        output_path = ASSETS_DIR / Path(entry["output"]).name
        
        # Skip if already generated (cache-forever strategy)
        if output_path.exists():
            print(f"  SKIP (cached): {entry['id']}")
            skipped += 1
            continue

        text = entry["text"]
        voice_name = entry["voice"]
        total_chars += len(text)

        # Parse voice name for language code (e.g., "en-US-Neural2-D" → "en-US")
        parts = voice_name.split("-")
        language_code = f"{parts[0]}-{parts[1]}"

        synthesis_input = texttospeech.SynthesisInput(text=text)
        voice_params = texttospeech.VoiceSelectionParams(
            language_code=language_code,
            name=voice_name,
        )
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3,
            speaking_rate=1.0,
            pitch=0.0,
        )

        print(f"  GEN: {entry['id']} ({voice_name}) — \"{text[:50]}...\"")
        response = client.synthesize_speech(
            input=synthesis_input, voice=voice_params, audio_config=audio_config
        )

        output_path.write_bytes(response.audio_content)
        generated += 1

    print(f"\nDone: {generated} generated, {skipped} cached, {total_chars} total chars used")


def generate_with_api_key(manifest: dict, api_key: str) -> None:
    """Generate voices using REST API with API key (no service account needed)."""
    try:
        import requests
    except ImportError:
        print("ERROR: requests not installed. pip install requests")
        sys.exit(1)

    url = f"https://texttospeech.googleapis.com/v1/text:synthesize?key={api_key}"
    total_chars = 0
    generated = 0
    skipped = 0

    for entry in manifest["voices"]:
        output_path = ASSETS_DIR / Path(entry["output"]).name

        if output_path.exists():
            print(f"  SKIP (cached): {entry['id']}")
            skipped += 1
            continue

        text = entry["text"]
        voice_name = entry["voice"]
        total_chars += len(text)

        parts = voice_name.split("-")
        language_code = f"{parts[0]}-{parts[1]}"

        payload = {
            "input": {"text": text},
            "voice": {
                "languageCode": language_code,
                "name": voice_name,
            },
            "audioConfig": {
                "audioEncoding": "MP3",
                "speakingRate": 1.0,
                "pitch": 0.0,
            },
        }

        print(f"  GEN: {entry['id']} ({voice_name}) — \"{text[:50]}...\"")
        resp = requests.post(url, json=payload)

        if resp.status_code != 200:
            print(f"  ERROR: {resp.status_code} — {resp.text[:200]}")
            continue

        import base64
        audio_bytes = base64.b64decode(resp.json()["audioContent"])
        output_path.write_bytes(audio_bytes)
        generated += 1

    print(f"\nDone: {generated} generated, {skipped} cached, {total_chars} total chars used")


def main():
    parser = argparse.ArgumentParser(description="Generate SLATE onboarding voice audio via Google Cloud TTS")
    parser.add_argument("--use-api-key", action="store_true", help="Use API key instead of service account")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be generated without calling API")
    args = parser.parse_args()

    # Load manifest
    if not MANIFEST_PATH.exists():
        print(f"ERROR: Manifest not found at {MANIFEST_PATH}")
        sys.exit(1)

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    # Ensure output directory exists
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    total_entries = len(manifest["voices"])
    total_chars = sum(len(v["text"]) for v in manifest["voices"])
    print(f"SLATE Voice Generator — Spec 029")
    print(f"  Manifest: {total_entries} entries, {total_chars} total chars")
    print(f"  Output: {ASSETS_DIR}")
    print(f"  Free tier: 1,000,000 chars/month (using {total_chars}, {total_chars/10000:.1f}% of limit)")
    print()

    if args.dry_run:
        for entry in manifest["voices"]:
            output_path = ASSETS_DIR / Path(entry["output"]).name
            status = "CACHED" if output_path.exists() else "PENDING"
            print(f"  [{status}] {entry['id']}: {entry['speaker']} ({entry['voice']}) — \"{entry['text'][:60]}\"")
        return

    if args.use_api_key:
        api_key = os.environ.get("GOOGLE_CLOUD_TTS_API_KEY", "")
        if not api_key:
            print("ERROR: Set GOOGLE_CLOUD_TTS_API_KEY environment variable")
            sys.exit(1)
        generate_with_api_key(manifest, api_key)
    else:
        generate_with_client_library(manifest)

    # Update manifest total chars
    manifest["meta"]["total_chars"] = total_chars
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=4, ensure_ascii=False)


if __name__ == "__main__":
    main()
