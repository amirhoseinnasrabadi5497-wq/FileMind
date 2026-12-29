"""Generate crisp FileMind brand icon assets (SVG, PNG, and multi-resolution Windows ICO)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ICONS_DIR = ROOT / "assets" / "icons"

BRAND_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0D1628"/>
      <stop offset="100%" stop-color="#070B12"/>
    </linearGradient>
    <linearGradient id="accent" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#22D3EE"/>
      <stop offset="100%" stop-color="#2F81F7"/>
    </linearGradient>
  </defs>
  <rect x="12" y="12" width="232" height="232" rx="52" fill="url(#bg)" stroke="#2F81F7" stroke-opacity="0.35" stroke-width="4"/>
  <path d="M56 90c0-11 9-20 20-20h34l18 18h52c11 0 20 9 20 20v68c0 11-9 20-20 20H76c-11 0-20-9-20-20V90z"
        fill="#111C31" stroke="url(#accent)" stroke-width="8" stroke-linejoin="round"/>
  <path d="M128 112l34 20-34 20-34-20 34-20z" fill="url(#accent)" opacity="0.95"/>
  <path d="M94 148l34 20 34-20" fill="none" stroke="#22D3EE" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def render_brand_png(size: int = 512) -> Image.Image:
    # Supersampled 4x draw for razor-sharp anti-aliased edges
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer rounded square background
    pad = int(s * 0.047)
    radius = int(s * 0.203)
    draw.rounded_rectangle(
        [pad, pad, s - pad, s - pad],
        radius=radius,
        fill=(10, 17, 31, 255),
        outline=(47, 129, 247, 120),
        width=max(2, int(s * 0.016)),
    )

    # Inner folder silhouette with electric blue-cyan border
    fx0, fy0 = int(s * 0.21), int(s * 0.27)
    fx1, fy1 = int(s * 0.79), int(s * 0.77)
    tab_x1 = int(s * 0.45)
    tab_y1 = int(s * 0.34)
    folder_fill = (18, 29, 50, 255)
    blue = (47, 129, 247, 255)
    cyan = (34, 211, 238, 255)
    stroke_w = max(3, int(s * 0.032))

    # Draw folder tab + body
    draw.rounded_rectangle(
        [fx0, fy0, tab_x1 + int(s * 0.05), tab_y1 + int(s * 0.06)],
        radius=int(s * 0.04),
        fill=folder_fill,
        outline=cyan,
        width=stroke_w,
    )
    draw.rounded_rectangle(
        [fx0, tab_y1, fx1, fy1],
        radius=int(s * 0.06),
        fill=folder_fill,
        outline=blue,
        width=stroke_w,
    )
    # Cover tab-body seam cleanly
    draw.rectangle(
        [fx0 + stroke_w, tab_y1 - 2, tab_x1 + int(s * 0.02), tab_y1 + stroke_w + 4],
        fill=folder_fill,
    )

    # Inner layered diamond / chevron emblem symbolizing structured local intelligence
    cx = s // 2
    cy_top = int(s * 0.435)
    dx = int(s * 0.145)
    dy = int(s * 0.075)
    draw.polygon(
        [(cx, cy_top), (cx + dx, cy_top + dy), (cx, cy_top + dy * 2), (cx - dx, cy_top + dy)],
        fill=cyan,
    )
    y_che = int(s * 0.59)
    y_mid = int(s * 0.665)
    draw.line(
        [(cx - dx, y_che), (cx, y_mid), (cx + dx, y_che)],
        fill=blue,
        width=max(3, int(s * 0.034)),
        joint="curve",
    )
    return img


def main() -> None:
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    svg_path = ICONS_DIR / "filemind.svg"
    png_path = ICONS_DIR / "filemind.png"
    ico_path = ICONS_DIR / "filemind.ico"

    svg_path.write_text(BRAND_SVG, encoding="utf-8")
    base = render_brand_png(1024)
    png_512 = base.resize((512, 512), Image.Resampling.LANCZOS)
    png_512.save(png_path, format="PNG")

    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    base.save(ico_path, format="ICO", sizes=ico_sizes)

    # Crisp UI indicator SVGs referenced by QSS (checkbox check, combo chevrons)
    (ICONS_DIR / "ui_check.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="none">'
        '<path d="M3.2 8.4L6.4 11.6L12.8 4.8" stroke="#FFFFFF" stroke-width="2.2" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>',
        encoding="utf-8",
    )
    (ICONS_DIR / "ui_chevron_down.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="none">'
        '<path d="M4 6l4 4 4-4" stroke="#9BA9BE" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>',
        encoding="utf-8",
    )
    (ICONS_DIR / "ui_chevron_up.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="none">'
        '<path d="M4 10l4-4 4 4" stroke="#9BA9BE" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>',
        encoding="utf-8",
    )
    print(f"Generated: {svg_path}, {png_path}, {ico_path}, and UI indicator SVGs")


if __name__ == "__main__":
    main()
