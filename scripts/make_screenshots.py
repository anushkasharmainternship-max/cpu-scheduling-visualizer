"""Render recorded terminal sessions (output/sessions/*.txt) into PNG
screenshots in docs/screenshots/. Each shot = a slice of a session,
chosen by the text it starts at, so they stay correct when re-recorded.

Usage: python scripts/make_screenshots.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "output", "sessions")
DST = os.path.join(ROOT, "docs", "screenshots")
FONT_PATHS = ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
              "C:/Windows/Fonts/consola.ttf", "/System/Library/Fonts/Menlo.ttc"]

# (output file, session, start marker, number of lines, title)
SHOTS = [
    ("01_main_menu.png", "01_cpu_manual", "======", 18, "Main menu"),
    ("02_cpu_invalid_input.png", "01_cpu_manual", "--- CPU scheduling - input", 33,
     "CPU scheduling: manual entry, invalid values re-asked"),
    ("03_cpu_results.png", "01_cpu_manual", " CPU SCHEDULING - SRTF", 16, "CPU scheduling: Gantt chart and metrics"),
    ("04_cpu_comparison.png", "01_cpu_manual", " CPU SCHEDULING - COMPARISON", 16, "CPU scheduling: comparison"),
    ("05_page_replacement.png", "02_memory", "LRU with 3 frames", 24, "Memory: LRU page replacement trace"),
    ("06_allocation.png", "02_memory", "First Fit", 26, "Memory: First / Best / Worst Fit"),
    ("07_bankers_safety.png", "03_deadlock", " DEADLOCK - BANKER'S ALGORITHM", 30, "Deadlock: Banker's safety + detection"),
    ("08_resource_request.png", "03_deadlock", "Process number", 9, "Deadlock: resource requests"),
    ("09_disk.png", "04_disk", "--- Disk scheduling - input", 42, "Disk scheduling: invalid input, then results"),
    ("10_integrated_run.png", "05_integrated", "--- Main menu ---", 50, "Integrated run on server dataset"),
    ("11_bash_snapshot.png", "05_integrated", "System snapshot taken", 32, "Bash integration: live system snapshot"),
    ("12_activity_log.png", "05_integrated", "Last ", 21, "Activity log"),
]


def font(size):
    for p in FONT_PATHS:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def render(lines, title, path):
    f, tf = font(15), font(14)
    lh, pad, bar = 20, 18, 34
    width = max(820, min(1400, pad * 2 + 9 * max(len(ln) for ln in lines)))
    height = bar + pad * 2 + lh * len(lines)
    img = Image.new("RGB", (width, height), (30, 32, 36))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, bar], fill=(52, 55, 61))
    for i, c in enumerate([(237, 106, 94), (245, 191, 79), (98, 197, 84)]):
        d.ellipse([14 + i * 20, 11, 26 + i * 20, 23], fill=c)
    d.text((90, 9), f"python main.py  -  {title}", font=tf, fill=(200, 200, 200))
    y = bar + pad
    for ln in lines:
        color = (230, 230, 230)
        s = ln.strip()
        if s.startswith("!"):
            color = (255, 120, 110)
        elif s.startswith(("===", "---", " CPU", " MEMORY", " DEADLOCK", " STORAGE")) or s.startswith("["):
            color = (120, 190, 255)
        elif "Result:" in s or s.startswith(("- ", "Request by", "Avg WT", "Faults =")):
            color = (150, 225, 140)
        d.text((pad, y), ln, font=f, fill=color)
        y += lh
    img.save(path)


def main():
    os.makedirs(DST, exist_ok=True)
    for out, session, marker, n, title in SHOTS:
        with open(os.path.join(SRC, session + ".txt"), encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        start = next((i for i, ln in enumerate(lines) if marker in ln), None)
        if start is None:
            print(f"skip {out}: marker '{marker}' not found")
            continue
        # long prompt lines (several prompts on one line) are split for readability
        chunk = [ln.replace("Choose: ", "Choose: ") for ln in lines[start:start + n]]
        render(chunk, title, os.path.join(DST, out))
        print("wrote", os.path.relpath(os.path.join(DST, out), ROOT))


if __name__ == "__main__":
    main()
