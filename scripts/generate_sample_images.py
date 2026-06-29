#!/usr/bin/env python3
"""
Generates the synthetic placeholder photos in sample_input_images/.

The brief's Google Drive folder of real event photos could not be fetched
from this development sandbox (no network egress to Google Drive). These
placeholders stand in for a plausible 12-photo wedding shoot -- wide
establishing shots, detail shots, an emotional peak, energetic candids,
and one deliberately low-quality "reject" image -- so the pipeline has
something real to run against end-to-end. Re-run this only if you want to
regenerate them; the committed files in sample_input_images/ are already
the output of this script.
"""

import os

from PIL import Image, ImageDraw

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "sample_input_images")

SPECS = [
    ("img_01_entrance.jpg",       (235, 225, 210), "WIDE SHOT - Venue Entrance"),
    ("img_02_decor_detail.jpg",   (210, 180, 140), "DETAIL - Floral Decor"),
    ("img_03_couple_walk.jpg",    (200, 150, 120), "MEDIUM - Couple Walking In"),
    ("img_04_ceremony_wide.jpg",  (180, 160, 150), "WIDE - Ceremony"),
    ("img_05_vows_closeup.jpg",   (190, 140, 110), "CLOSEUP - Vows, Emotional"),
    ("img_06_ring_exchange.jpg",  (220, 200, 160), "DETAIL - Ring Exchange"),
    ("img_07_first_kiss.jpg",     (230, 120, 100), "CLOSEUP - First Kiss, Joy"),
    ("img_08_crowd_cheer.jpg",    (140, 170, 200), "WIDE - Guests Cheering"),
    ("img_09_dance_floor.jpg",    (60, 40, 90),    "ACTION - Dance Floor, Energetic"),
    ("img_10_candid_laugh.jpg",   (240, 210, 170), "CANDID - Laughing Group"),
    ("img_11_blurry_reject.jpg",  (120, 120, 120), "BLURRY - Low Quality (reject candidate)"),
    ("img_12_group_photo.jpg",    (200, 190, 180), "WIDE - Full Group Photo"),
]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for fname, color, label in SPECS:
        img = Image.new("RGB", (640, 427), color)
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, 639, 426], outline=(30, 30, 30), width=4)
        draw.text((20, 190), label, fill=(20, 20, 20))
        draw.text((20, 380), fname, fill=(20, 20, 20))
        img.save(os.path.join(OUT_DIR, fname), quality=85)
    print(f"Wrote {len(SPECS)} placeholder images to {OUT_DIR}")


if __name__ == "__main__":
    main()
