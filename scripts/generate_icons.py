"""Generate branded MediGuide AI app icons and splash screens for Android & iOS."""

import math
import struct
import zlib
from pathlib import Path


def _png_chunk(chunk_type, data):
    chunk = chunk_type + data
    return struct.pack(">I", len(data)) + chunk + struct.pack(">I", zlib.crc32(chunk) & 0xFFFFFFFF)


def encode_png(width, height, raw_rows, color_type=6):
    """Encode scanlines (already prefixed with filter byte 0) as PNG bytes."""
    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    idat = zlib.compress(raw_rows, level=6)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )


def _blend(bg, fg, alpha):
    inv = 1.0 - alpha
    return (
        int(bg[0] * inv + fg[0] * alpha + 0.5),
        int(bg[1] * inv + fg[1] * alpha + 0.5),
        int(bg[2] * inv + fg[2] * alpha + 0.5),
    )


def render_emblem_pixel(nx, ny, bg_color):
    """
    Evaluate RGB color for normalized coordinates nx, ny in [-1, 1] around center.
    Draws a soft ring and a crisp rounded medical cross in white.
    """
    r = math.hypot(nx, ny)
    col = bg_color

    # Subtle outer halo ring
    ring_dist = abs(r - 0.56)
    if ring_dist < 0.065:
        ring_alpha = max(0.0, min(1.0, (0.065 - ring_dist) / 0.02)) * 0.24
        col = _blend(col, (255, 255, 255), ring_alpha)

    # Rounded medical cross (two overlapping rounded rectangles)
    arm_len = 0.36
    arm_half = 0.115
    corner = 0.035

    def sd_box(px, py, bx, by):
        dx = abs(px) - bx + corner
        dy = abs(py) - by + corner
        return math.hypot(max(dx, 0.0), max(dy, 0.0)) + min(max(dx, dy), 0.0) - corner

    d_cross = min(sd_box(nx, ny, arm_half, arm_len), sd_box(nx, ny, arm_len, arm_half))
    if d_cross < 0.02:
        alpha = max(0.0, min(1.0, (0.015 - d_cross) / 0.025))
        col = _blend(col, (255, 255, 255), alpha)

    return col


def make_icon(size, mode="square"):
    """
    Generate icon PNG bytes.
    mode:
      - 'square': opaque RGB 1024x1024 (App Store compliant) or Android legacy square
      - 'round': circular icon with transparent corners (RGBA)
      - 'foreground': transparent background adaptive foreground (RGBA)
    """
    rgba = mode in ("round", "foreground")
    color_type = 6 if rgba else 2
    stride = 1 + size * (4 if rgba else 3)
    raw = bytearray(stride * size)
    half = (size - 1) / 2.0

    for y in range(size):
        row_off = y * stride
        raw[row_off] = 0
        ny = (y - half) / half if half else 0.0
        for x in range(size):
            nx = (x - half) / half if half else 0.0
            t = max(0.0, min(1.0, (nx + ny + 2.0) / 4.0))
            bg = (
                int(13 * (1 - t) + 15 * t),
                int(148 * (1 - t) + 118 * t),
                int(136 * (1 - t) + 110 * t),
            )

            scale = 1.45 if mode == "foreground" else 1.05
            if mode == "foreground":
                # Transparent outer area with crisp white cross + ring
                col = render_emblem_pixel(nx * scale, ny * scale, bg)
                # Compute alpha strictly from emblem shape
                r = math.hypot(nx * scale, ny * scale)
                ring_a = max(0.0, min(1.0, (0.065 - abs(r - 0.56)) / 0.02)) * 0.28
                dx1 = abs(nx * scale) - 0.115 + 0.035
                dy1 = abs(ny * scale) - 0.36 + 0.035
                d1 = math.hypot(max(dx1, 0.0), max(dy1, 0.0)) + min(max(dx1, dy1), 0.0) - 0.035
                dx2 = abs(nx * scale) - 0.36 + 0.035
                dy2 = abs(ny * scale) - 0.115 + 0.035
                d2 = math.hypot(max(dx2, 0.0), max(dy2, 0.0)) + min(max(dx2, dy2), 0.0) - 0.035
                cross_a = max(0.0, min(1.0, (0.015 - min(d1, d2)) / 0.025))
                alpha = int(max(ring_a, cross_a) * 255 + 0.5)
                px_off = row_off + 1 + x * 4
                raw[px_off:px_off + 4] = bytes((255, 255, 255, alpha))
                continue

            col = render_emblem_pixel(nx * scale, ny * scale, bg)
            if mode == "round":
                dist = math.hypot(nx, ny)
                circle_a = max(0.0, min(1.0, (0.96 - dist) / 0.04))
                px_off = row_off + 1 + x * 4
                raw[px_off:px_off + 4] = bytes((col[0], col[1], col[2], int(circle_a * 255 + 0.5)))
            else:
                px_off = row_off + 1 + x * 3
                raw[px_off:px_off + 3] = bytes(col)

    return encode_png(size, size, bytes(raw), color_type=color_type)


def make_splash(width, height):
    """Generate a fast teal splash PNG with centered emblem."""
    bg = (13, 148, 136)
    bg_row = b"\x00" + bytes(bg) * width
    emblem_radius = int(min(width, height) * 0.18)
    cx = width // 2
    cy = height // 2
    rows = []

    for y in range(height):
        dy = y - cy
        if abs(dy) > emblem_radius:
            rows.append(bg_row)
            continue

        row = bytearray(bg_row)
        ny = dy / emblem_radius
        for x in range(max(0, cx - emblem_radius), min(width, cx + emblem_radius + 1)):
            nx = (x - cx) / emblem_radius
            col = render_emblem_pixel(nx, ny, bg)
            off = 1 + x * 3
            row[off:off + 3] = bytes(col)
        rows.append(bytes(row))

    return encode_png(width, height, b"".join(rows), color_type=2)


def main():
    root = Path(__file__).resolve().parent.parent
    android_res = root / "android" / "app" / "src" / "main" / "res"
    ios_assets = root / "ios" / "App" / "App" / "Assets.xcassets"

    densities = {
        "mdpi": (48, 108),
        "hdpi": (72, 162),
        "xhdpi": (96, 216),
        "xxhdpi": (144, 324),
        "xxxhdpi": (192, 432),
    }

    for density, (icon_px, fg_px) in densities.items():
        d_dir = android_res / f"mipmap-{density}"
        d_dir.mkdir(parents=True, exist_ok=True)
        (d_dir / "ic_launcher.png").write_bytes(make_icon(icon_px, "square"))
        (d_dir / "ic_launcher_round.png").write_bytes(make_icon(icon_px, "round"))
        (d_dir / "ic_launcher_foreground.png").write_bytes(make_icon(fg_px, "foreground"))

    # Android splash screens
    splash_targets = [
        ("drawable", 480, 320),
        ("drawable-land-mdpi", 480, 320),
        ("drawable-land-hdpi", 800, 480),
        ("drawable-land-xhdpi", 1280, 720),
        ("drawable-land-xxhdpi", 1600, 960),
        ("drawable-land-xxxhdpi", 1920, 1280),
        ("drawable-port-mdpi", 320, 480),
        ("drawable-port-hdpi", 480, 800),
        ("drawable-port-xhdpi", 720, 1280),
        ("drawable-port-xxhdpi", 960, 1600),
        ("drawable-port-xxxhdpi", 1280, 1920),
    ]
    splash_cache = {}
    for folder, w, h in splash_targets:
        if (w, h) not in splash_cache:
            splash_cache[(w, h)] = make_splash(w, h)
        s_dir = android_res / folder
        s_dir.mkdir(parents=True, exist_ok=True)
        (s_dir / "splash.png").write_bytes(splash_cache[(w, h)])

    # iOS 1024x1024 AppIcon (no alpha channel)
    ios_icon_path = ios_assets / "AppIcon.appiconset" / "AppIcon-512@2x.png"
    ios_icon_path.write_bytes(make_icon(1024, "square"))

    # iOS Splash images
    ios_splash = make_splash(2732, 2732)
    ios_splash_dir = ios_assets / "Splash.imageset"
    for fname in ("splash-2732x2732.png", "splash-2732x2732-1.png", "splash-2732x2732-2.png"):
        (ios_splash_dir / fname).write_bytes(ios_splash)

    # Google Play Console store listing graphics
    store_dir = root / "store-assets"
    store_dir.mkdir(parents=True, exist_ok=True)
    (store_dir / "play-store-icon-512x512.png").write_bytes(make_icon(512, "square"))
    (store_dir / "feature-graphic-1024x500.png").write_bytes(make_splash(1024, 500))

    print("Generated branded MediGuide AI icons, splash screens, and Play Store graphics.")


if __name__ == "__main__":
    main()
