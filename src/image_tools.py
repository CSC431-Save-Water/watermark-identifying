"""
Lanyard Generator

Creates an NFL-style event lanyard/badge image with the attendee's
watermarked photo and ticket information.
"""

from PIL import Image, ImageDraw, ImageFont


# Lanyard dimensions (pixels)
LANYARD_WIDTH = 600
LANYARD_HEIGHT = 900
PHOTO_SIZE = 280

# Colors
NFL_BLUE = (1, 51, 105)
NFL_RED = (190, 10, 38)
WHITE = (255, 255, 255)
LIGHT_GRAY = (240, 240, 240)
DARK_GRAY = (60, 60, 60)


def _get_font(size: int) -> ImageFont.FreeTypeFont:
    """Try to load a clean font, fall back to default."""
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        try:
            return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size)
        except OSError:
            return ImageFont.load_default()


def generate_lanyard(
    photo: Image.Image,
    name: str,
    event_name: str,
    event_date: str,
    seat_section: str,
    seat_row: str,
    seat_number: str,
    ticket_type: str = "GENERAL ADMISSION",
) -> Image.Image:
    """
    Generate a lanyard badge image.

    Args:
        photo: The attendee's (watermarked) photo
        name: Attendee full name
        event_name: e.g. "Super Bowl LIX"
        event_date: e.g. "February 9, 2025"
        seat_section: Section number/name
        seat_row: Row identifier
        seat_number: Seat number
        ticket_type: e.g. "VIP", "GENERAL ADMISSION", "PRESS"

    Returns:
        PIL Image of the completed lanyard badge
    """
    lanyard = Image.new("RGB", (LANYARD_WIDTH, LANYARD_HEIGHT), WHITE)
    draw = ImageDraw.Draw(lanyard)

    # --- Top banner (NFL blue) ---
    draw.rectangle([(0, 0), (LANYARD_WIDTH, 120)], fill=NFL_BLUE)

    font_title = _get_font(28)
    font_subtitle = _get_font(18)
    font_label = _get_font(14)
    font_value = _get_font(20)
    font_name = _get_font(26)
    font_type = _get_font(22)

    # Event name in banner
    bbox = draw.textbbox((0, 0), event_name.upper(), font=font_title)
    tw = bbox[2] - bbox[0]
    draw.text(((LANYARD_WIDTH - tw) / 2, 25), event_name.upper(), fill=WHITE, font=font_title)

    # Event date in banner
    bbox = draw.textbbox((0, 0), event_date, font=font_subtitle)
    tw = bbox[2] - bbox[0]
    draw.text(((LANYARD_WIDTH - tw) / 2, 70), event_date, fill=LIGHT_GRAY, font=font_subtitle)

    # --- Photo area ---
    photo_resized = photo.copy()
    photo_resized = photo_resized.resize((PHOTO_SIZE, PHOTO_SIZE), Image.LANCZOS)

    photo_x = (LANYARD_WIDTH - PHOTO_SIZE) // 2
    photo_y = 150

    # Photo border
    border = 4
    draw.rectangle(
        [
            (photo_x - border, photo_y - border),
            (photo_x + PHOTO_SIZE + border, photo_y + PHOTO_SIZE + border),
        ],
        fill=NFL_BLUE,
    )
    lanyard.paste(photo_resized, (photo_x, photo_y))

    # --- Name ---
    y = photo_y + PHOTO_SIZE + 30
    bbox = draw.textbbox((0, 0), name.upper(), font=font_name)
    tw = bbox[2] - bbox[0]
    draw.text(((LANYARD_WIDTH - tw) / 2, y), name.upper(), fill=DARK_GRAY, font=font_name)

    # --- Ticket type badge ---
    y += 50
    badge_color = NFL_RED if ticket_type.upper() == "VIP" else NFL_BLUE
    bbox = draw.textbbox((0, 0), ticket_type.upper(), font=font_type)
    tw = bbox[2] - bbox[0]
    pad = 20
    bx = (LANYARD_WIDTH - tw) / 2
    draw.rectangle(
        [(bx - pad, y - 5), (bx + tw + pad, y + 35)],
        fill=badge_color,
    )
    draw.text((bx, y), ticket_type.upper(), fill=WHITE, font=font_type)

    # --- Seat info ---
    y += 70
    draw.line([(50, y), (LANYARD_WIDTH - 50, y)], fill=LIGHT_GRAY, width=2)
    y += 20

    info_items = [
        ("SECTION", seat_section),
        ("ROW", seat_row),
        ("SEAT", seat_number),
    ]

    col_width = (LANYARD_WIDTH - 100) // 3
    for i, (label, value) in enumerate(info_items):
        cx = 50 + col_width * i + col_width // 2

        bbox = draw.textbbox((0, 0), label, font=font_label)
        tw = bbox[2] - bbox[0]
        draw.text((cx - tw / 2, y), label, fill=NFL_BLUE, font=font_label)

        bbox = draw.textbbox((0, 0), value, font=font_value)
        tw = bbox[2] - bbox[0]
        draw.text((cx - tw / 2, y + 22), value, fill=DARK_GRAY, font=font_value)

    # --- Bottom banner ---
    y = LANYARD_HEIGHT - 80
    draw.line([(50, y), (LANYARD_WIDTH - 50, y)], fill=LIGHT_GRAY, width=2)

    security_text = "DIGITALLY SECURED - WATERMARK EMBEDDED"
    bbox = draw.textbbox((0, 0), security_text, font=font_label)
    tw = bbox[2] - bbox[0]
    draw.text(
        ((LANYARD_WIDTH - tw) / 2, y + 15),
        security_text,
        fill=NFL_RED,
        font=font_label,
    )

    footer = "Unauthorized duplication will be detected"
    bbox = draw.textbbox((0, 0), footer, font=font_label)
    tw = bbox[2] - bbox[0]
    draw.text(
        ((LANYARD_WIDTH - tw) / 2, y + 40),
        footer,
        fill=DARK_GRAY,
        font=font_label,
    )

    return lanyard
