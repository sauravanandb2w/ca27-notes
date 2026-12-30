import re, html
STY = {
 'b': ('#e6f1fb', '#1d5b8b', '#0c447c'),   # blue
 'r': ('#fdf3f3', '#8b3a3a', '#6b2a2a'),   # red
 'g': ('#eef4f0', '#2f6b4f', '#1f4d37'),   # green
 'a': ('#fff7e6', '#c28a1a', '#6b4f15'),   # amber
 'w': ('#ffffff', '#57606a', '#1f2328'),   # white
 'd': ('#1d5b8b', '#1d5b8b', '#ffffff'),   # dark blue
}
class D:
    def __init__(s, w, h):
        s.w, s.h, s.o = w, h, []
    def box(s, x, y, w, h, text, k='b', size=12, bold=False):
        f, st, tc = STY[k]
        s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{f}" stroke="{st}" stroke-width="1.5"/>')
        lines = text.split('\n')
        lh = size + 3
        y0 = y + h/2 - (len(lines)-1)*lh/2 + size*0.35
        for i, t in enumerate(lines):
            s.o.append(f'<text x="{x+w/2}" y="{y0+i*lh}" text-anchor="middle" font-size="{size}" fill="{tc}" font-weight="{"bold" if bold else "normal"}">{html.escape(t)}</text>')
    def txt(s, x, y, text, size=11, anchor='middle', k='w', bold=False, italic=False):
        tc = STY[k][2]
        s.o.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{tc}" font-weight="{"bold" if bold else "normal"}" font-style="{"italic" if italic else "normal"}">{html.escape(text)}</text>')
    def line(s, x1, y1, x2, y2, arrow=True, color='#57606a', dash=False):
        d = ' stroke-dasharray="5,4"' if dash else ''
        m = ' marker-end="url(#ar)"' if arrow else ''
        s.o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.6"{d}{m}/>')
    def svg(s, cap):
        defs = '<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#57606a"/></marker></defs>'
        return (f'<figure class="lecture-diagram"><svg viewBox="0 0 {s.w} {s.h}" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Arial, sans-serif" role="img">{defs}'
                + ''.join(s.o) + f'</svg><figcaption>{html.escape(cap)}</figcaption></figure>')