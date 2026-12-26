"""Optional local macOS OCR. Coordinates refer to the profile, never to the Tk window."""
import asyncio
from io import BytesIO
import json
from pathlib import Path
import subprocess

from . import dimensions
from .screen import fit

VISION = Path(__file__).resolve().parents[1] / ".tools/vision"


def _read(image, profile):
    width, height = dimensions(profile)
    if not VISION.is_file():
        raise RuntimeError("Compile e32/vision.swift first. See docs/AUTOMATION.md")
    data = BytesIO()
    fit(image, profile, air=True).save(data, format="PNG")
    out = subprocess.run([VISION], input=data.getvalue(), capture_output=True, check=True, timeout=10)
    lines = json.loads(out.stdout)
    for line in lines:
        for key in ("x", "width"):
            line[key] *= width
        for key in ("y", "height"):
            line[key] *= height
    return lines


async def read(image, profile):
    return await asyncio.to_thread(_read, image, profile)


def unique(lines, text, confidence=.9):
    matches = [line for line in lines if line["text"].strip() == text]
    if len(matches) != 1 or matches[0]["confidence"] < confidence:
        raise ValueError("Missing, ambiguous or low-confidence text")
    return matches[0]["x"], matches[0]["y"]
