"""
LSB (Least Significant Bit) Steganography Module

Embeds secret JSON payloads into the least significant bits of image pixels.
The image looks identical to the human eye, but contains a verifiable digital footprint.
"""

import json
import hashlib
import numpy as np
from PIL import Image


# Marker bytes that signal the start/end of our hidden payload
START_MARKER = "<<WM>>"
END_MARKER = "<</WM>>"


def _text_to_bits(text: str) -> list[int]:
    """Convert a string to a list of bits."""
    bits = []
    for char in text.encode("utf-8"):
        for i in range(7, -1, -1):
            bits.append((char >> i) & 1)
    return bits


def _bits_to_text(bits: list[int]) -> str:
    """Convert a list of bits back to a string."""
    chars = []
    for i in range(0, len(bits), 8):
        byte = 0
        for bit in bits[i : i + 8]:
            byte = (byte << 1) | bit
        chars.append(byte)
    return bytes(chars).decode("utf-8", errors="ignore")


def generate_event_key(event_name: str, event_year: int) -> str:
    """Generate a SHA-256 key from event name + year. Changes every season."""
    raw = f"{event_name}:{event_year}"
    return hashlib.sha256(raw.encode()).hexdigest()


def build_payload(ticket_data: dict, event_key: str) -> str:
    """
    Build the hidden payload string.
    Includes ticket data + a hash that ties it to the current event key.
    """
    content = json.dumps(ticket_data, sort_keys=True)
    verification_hash = hashlib.sha256((content + event_key).encode()).hexdigest()

    payload = {
        "ticket": ticket_data,
        "hash": verification_hash,
    }
    return START_MARKER + json.dumps(payload) + END_MARKER


def embed_payload(image: Image.Image, payload: str) -> Image.Image:
    """
    Embed a payload string into an image using LSB steganography.
    Modifies only the least significant bit of each color channel.
    """
    img = image.copy().convert("RGB")
    pixels = np.array(img)
    flat = pixels.flatten()

    bits = _text_to_bits(payload)

    if len(bits) > len(flat):
        raise ValueError(
            f"Payload too large for image. Need {len(bits)} bits, "
            f"image has {len(flat)} channels."
        )

    for i, bit in enumerate(bits):
        flat[i] = (flat[i] & 0xFE) | bit

    pixels = flat.reshape(pixels.shape)
    return Image.fromarray(pixels.astype(np.uint8))


def extract_payload(image: Image.Image) -> dict | None:
    """
    Extract a hidden payload from an image.
    Returns the parsed payload dict, or None if no valid payload found.
    """
    img = image.convert("RGB")
    pixels = np.array(img)
    flat = pixels.flatten()

    bits = [int(val & 1) for val in flat]
    text = _bits_to_text(bits)

    start = text.find(START_MARKER)
    end = text.find(END_MARKER)

    if start == -1 or end == -1:
        return None

    json_str = text[start + len(START_MARKER) : end]
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        return None


def verify_image(image: Image.Image, event_key: str) -> tuple[bool, str, dict | None]:
    """
    Verify that an image contains a valid watermark for the given event key.

    Returns: (is_valid, message, payload_data)
    """
    payload = extract_payload(image)

    if payload is None:
        return False, "NO WATERMARK DETECTED - image is not authentic.", None

    ticket_data = payload.get("ticket", {})
    stored_hash = payload.get("hash", "")

    content = json.dumps(ticket_data, sort_keys=True)
    expected_hash = hashlib.sha256((content + event_key).encode()).hexdigest()

    if stored_hash != expected_hash:
        return (
            False,
            "INVALID - watermark found but does NOT match current event key. "
            "Possible reuse from a previous event.",
            payload,
        )

    return True, "VALID - watermark verified for current event.", payload
