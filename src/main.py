"""
NFL Watermark Lanyard System - Flask Web Application

Upload a photo, enter ticket info, and get a lanyard with a hidden
digital watermark embedded in the image. Security can verify any
lanyard image to check authenticity.
"""

import os
import io
import uuid
from flask import Flask, render_template, request, send_file, flash, redirect, url_for
from PIL import Image, ImageOps
from image_embedding import generate_event_key, build_payload, embed_payload, verify_image
from image_tools import generate_lanyard

app = Flask(__name__, template_folder="../templates", static_folder="../static")
app.secret_key = "nfl-watermark-class-project-2026"

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "..", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Current event configuration
CURRENT_EVENT = "Super Bowl LX"
CURRENT_YEAR = 2026
EVENT_KEY = generate_event_key(CURRENT_EVENT, CURRENT_YEAR)


@app.route("/")
def index():
    return render_template("index.html", event_name=CURRENT_EVENT, event_year=CURRENT_YEAR)


@app.route("/generate", methods=["POST"])
def generate():
    # Get form data
    name = request.form.get("name", "").strip()
    event_date = request.form.get("event_date", "").strip()
    seat_section = request.form.get("seat_section", "").strip()
    seat_row = request.form.get("seat_row", "").strip()
    seat_number = request.form.get("seat_number", "").strip()
    ticket_type = request.form.get("ticket_type", "GENERAL ADMISSION").strip()
    photo_file = request.files.get("photo")

    if not all([name, event_date, seat_section, seat_row, seat_number, photo_file]):
        flash("All fields are required.", "error")
        return redirect(url_for("index"))

    try:
        photo = Image.open(photo_file.stream)
        photo = ImageOps.exif_transpose(photo)  # Fix rotation from phone cameras
        photo = photo.convert("RGB")
    except Exception:
        flash("Invalid image file.", "error")
        return redirect(url_for("index"))

    # Build ticket data for the watermark
    ticket_id = str(uuid.uuid4())[:8]
    ticket_data = {
        "id": ticket_id,
        "name": name,
        "event": CURRENT_EVENT,
        "year": CURRENT_YEAR,
        "date": event_date,
        "section": seat_section,
        "row": seat_row,
        "seat": seat_number,
        "type": ticket_type,
    }

    # Generate the lanyard first with the original photo
    lanyard = generate_lanyard(
        photo=photo,
        name=name,
        event_name=CURRENT_EVENT,
        event_date=event_date,
        seat_section=seat_section,
        seat_row=seat_row,
        seat_number=seat_number,
        ticket_type=ticket_type,
    )

    # Embed watermark into the FINAL lanyard image (after all resizing is done)
    payload = build_payload(ticket_data, EVENT_KEY)
    lanyard = embed_payload(lanyard, payload)

    # Save and return
    buf = io.BytesIO()
    lanyard.save(buf, format="PNG")
    buf.seek(0)

    return send_file(
        buf,
        mimetype="image/png",
        as_attachment=True,
        download_name=f"lanyard_{name.replace(' ', '_')}_{ticket_id}.png",
    )


@app.route("/verify", methods=["GET", "POST"])
def verify():
    result = None
    if request.method == "POST":
        photo_file = request.files.get("photo")
        if not photo_file:
            flash("Please upload an image to verify.", "error")
            return redirect(url_for("verify"))

        try:
            photo = Image.open(photo_file.stream).convert("RGB")
        except Exception:
            flash("Invalid image file.", "error")
            return redirect(url_for("verify"))

        is_valid, message, payload = verify_image(photo, EVENT_KEY)
        result = {
            "is_valid": is_valid,
            "message": message,
            "payload": payload,
        }

    return render_template("verify.html", result=result, event_name=CURRENT_EVENT)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
