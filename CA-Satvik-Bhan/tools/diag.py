import html

STY = {
    "b": ("#e6f1fb", "#1d5b8b", "#0c447c"),  # blue
    "r": ("#fdf3f3", "#8b3a3a", "#6b2a2a"),  # red
    "g": ("#eef4f0", "#2f6b4f", "#1f4d37"),  # green
    "a": ("#fff7e6", "#c28a1a", "#6b4f15"),  # amber
    "w": ("#ffffff", "#57606a", "#1f2328"),  # white
    "d": ("#1d5b8b", "#1d5b8b", "#ffffff"),  # dark blue
}
STROKE = 2.0
DEFAULT_ARROW = "#1f2328"

_seq = 0


class D:
    def __init__(s, w, h):
        global _seq
        _seq += 1
        s.w, s.h, s.o = w, h, []
        s._uid = f"d{_seq}"
        s._mcols = []

    def box(s, x, y, w, h, text, k="b", size=12, bold=False):
        f, st, tc = STY[k]
        s.o.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{f}" stroke="{st}" stroke-width="1.5"/>'
        )
        lines = text.split("\n")
        lh = size + 3
        y0 = y + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.35
        for i, t in enumerate(lines):
            s.o.append(
                f'<text x="{x + w / 2}" y="{y0 + i * lh}" text-anchor="middle" font-size="{size}" fill="{tc}" font-weight="{"bold" if bold else "normal"}">{html.escape(t)}</text>'
            )

    def txt(s, x, y, text, size=11, anchor="middle", k="w", bold=False, italic=False):
        tc = STY[k][2]
        s.o.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{tc}" font-weight="{"bold" if bold else "normal"}" font-style="{"italic" if italic else "normal"}">{html.escape(text)}</text>'
        )

    def _marker_id(s, color):
        if color not in s._mcols:
            s._mcols.append(color)
        return f"{s._uid}m{s._mcols.index(color)}"

    def line(s, x1, y1, x2, y2, arrow=True, color=DEFAULT_ARROW, dash=False):
        d = ' stroke-dasharray="5,4"' if dash else ""
        m = ""
        if arrow:
            m = f' marker-end="url(#{s._marker_id(color)})"'
        s.o.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
            f'stroke-width="{STROKE}" stroke-linecap="round"{d}{m}/>'
        )

    def harrow(s, x1, x2, y, color=DEFAULT_ARROW, dash=False):
        s.line(x1, y, x2, y, arrow=True, color=color, dash=dash)

    def varrow(s, x, y1, y2, color=DEFAULT_ARROW, dash=False):
        s.line(x, y1, x, y2, arrow=True, color=color, dash=dash)

    def _defs(s):
        if not s._mcols:
            return ""
        parts = []
        for i, c in enumerate(s._mcols):
            mid = f"{s._uid}m{i}"
            parts.append(
                f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" '
                f'markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto">'
                f'<path d="M0 0L10 5L0 10z" fill="{c}"/></marker>'
            )
        return "<defs>" + "".join(parts) + "</defs>"

    def svg(s, cap):
        return (
            f'<figure class="lecture-diagram"><svg viewBox="0 0 {s.w} {s.h}" width="100%" '
            f'xmlns="http://www.w3.org/2000/svg" font-family="Arial, sans-serif" role="img">'
            f"{s._defs()}"
            + "".join(s.o)
            + f'</svg><figcaption>{html.escape(cap)}</figcaption></figure>'
        )