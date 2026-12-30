import re
import os
import subprocess
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent  # CA-Satvik-Bhan/
ROOT = BASE.parent  # CA27/
OUT = TOOLS / "build"
PYQ_APP = "https://sauravanandb2w.github.io/upsc-mains-pyq/"


def _p(path: Path) -> str:
    return str(path)


USER_OVERLAY_SEC = """<!--USER-OVERLAY-SEC--><section id="user-additions" class="user-additions">
  <h2>My additions</h2>
  <p class="uo-hint">Sign in via the toolbar to sync personal blocks across devices.</p>
  <div id="user-additions-list"></div>
</section>
<!--/USER-OVERLAY-SEC-->

"""


def inject_user_overlay(
    html: str,
    folder: str,
    *,
    static_href: str = "../static",
    class_slug: str | None = None,
) -> str:
    """Inject overlay assets/section. static_href is path from notes.html to CA-Satvik-Bhan/static."""
    slug = class_slug if class_slug is not None else folder
    static = static_href.rstrip("/")
    if re.search(r"<body\b[^>]*\sdata-class-slug=", html):
        html = re.sub(
            r"(<body\b[^>]*\s)data-class-slug=\"[^\"]*\"",
            r'\1data-class-slug="%s"' % slug,
            html,
            count=1,
        )
    elif re.search(r"<body\b", html):
        html = re.sub(
            r"<body(\b[^>]*)>",
            r'<body\1 data-class-slug="%s">' % slug,
            html,
            count=1,
        )
    css_href = "%s/user-overlay.css" % static
    if "user-overlay.css" not in html:
        html = html.replace("</head>", '  <link rel="stylesheet" href="%s">\n</head>' % css_href, 1)
    if 'id="user-additions"' not in html:
        html = html.replace("<!--ANCH-SEC-->", USER_OVERLAY_SEC + "<!--ANCH-SEC-->", 1)
    annot = (
        '  <script src="%s/page-annotation-utils.js" defer></script>\n'
        '  <script src="%s/page-annotations-toolbar.js" defer></script>\n'
        '  <script src="%s/anchored-notes.js" defer></script>\n'
        % (static, static, static)
    )
    if "page-annotation-utils.js" not in html:
        html = html.replace("</body>", annot + "</body>", 1)
    boot_href = "%s/user-overlay-boot.js" % static
    js_href = "%s/user-overlay.js" % static
    overlay_scripts = (
        '  <script src="%s" defer></script>\n  <script type="module" src="%s"></script>'
        % (boot_href, js_href)
    )
    if "user-overlay.js" not in html:
        html = html.replace("</body>", overlay_scripts + "\n</body>", 1)
    elif "user-overlay-boot.js" not in html:
        html = html.replace(
            '  <script type="module" src="%s"></script>' % js_href,
            overlay_scripts,
            1,
        )
    return html


def notes_html_script_tail(static_href: str = "../static") -> str:
    static = static_href.rstrip("/")
    return (
        '\n  <script src="%s/page-annotation-utils.js" defer></script>\n'
        '  <script src="%s/page-annotations-toolbar.js" defer></script>\n'
        '  <script src="%s/anchored-notes.js" defer></script>\n'
        '  <script src="%s/user-overlay-boot.js" defer></script>\n'
        '  <script type="module" src="%s/user-overlay.js"></script>\n'
        "</body>\n</html>\n"
        % (static, static, static, static, static)
    )


def _expand_deep(body: str) -> str:
    def repl(m):
        p = OUT / m.group(1).strip()
        return p.read_text(encoding="utf-8") if p.is_file() else m.group(0)

    return re.sub(r"<!--DEEP:([^>]+)-->", repl, body)


def build_notes(n, folder, prev, short, bodyfile, F, static_rel, static_name):
    os.makedirs(BASE / folder, exist_ok=True)
    body = _expand_deep((OUT / bodyfile).read_text(encoding="utf-8"))
    for k, v in F.items():
        body = body.replace("<!--FIG:%s-->" % k, v)
    assert "<!--FIG" not in body, re.findall(r"<!--FIG:\w+-->", body)
    c = [0]

    def rn(m):
        c[0] += 1
        return "<figcaption>Fig. %d -" % c[0]

    body = re.sub(r"<figcaption>Fig\. \d+ -", rn, body)
    prev_notes = BASE / prev / "notes.html"
    t = prev_notes.read_text(encoding="utf-8")
    head = t[: t.find('<div class="wrap content-target"')]
    head = re.sub(
        r"<title>.*?</title>",
        "<title>Satvik Bhan CA — Class %d: %s</title>" % (n, short),
        head,
        flags=re.S,
    )
    sec = t[t.index("<!--ANCH-SEC-->") : t.index("<!--/ANCH-SEC-->") + len("<!--/ANCH-SEC-->")]
    if "\n<script>\n(function() {\n  var mode" in t:
        tail = notes_html_script_tail("../static")
    else:
        tail = t[t.index("page-annotation-utils.js") :]
        if "</html>" not in tail:
            tail = notes_html_script_tail("../static")
    pn = re.search(r"class(\d+)", prev).group(1)
    footer = (
        '\n<footer>Notes compiled from the lecture transcript (auto-generated captions). Previous: <a href="../%s/notes.html">Class %s</a>. Static: <a href="%s">%s</a>. <a href="one-pager.html">One-pager</a> · <a href="../index.html">Series index</a> · <a href="%s" target="_blank" rel="noopener">Mains PYQ</a></footer>\n'
        % (prev, pn, static_rel, static_name, PYQ_APP)
    )
    out_path = BASE / folder / "notes.html"
    html = (
        head
        + '<div class="wrap content-target" id="content-root">\n'
        + body
        + "\n"
        + sec
        + footer
        + "\n</div>\n"
        + tail
    )
    html = inject_user_overlay(html, folder)
    out_path.write_text(html, encoding="utf-8")
    t = out_path.read_text(encoding="utf-8")
    chk = {
        "figs": c[0],
        "sec": (t.count("<section"), t.count("</section>")),
        "div": (t.count("<div"), t.count("</div>")),
    }
    ids = set(re.findall(r'id="([^"]+)"', t))
    chk["missing"] = [a for a in re.findall(r'href="#([^"]+)"', t) if a not in ids]
    for name in (
        "page-annotation-utils.js",
        "page-annotations-toolbar.js",
        "anchored-notes.js",
    ):
        js_path = BASE / "static" / name
        if js_path.is_file():
            r = subprocess.run(["node", "--check", _p(js_path)], capture_output=True, text=True)
            if r.stderr:
                chk["js_" + name] = r.stderr[:200]
    print(chk)


def build_onepager(n, folder, prev, short, h1, topics, nxt, verify, static_rel):
    t = (BASE / prev / "one-pager.html").read_text(encoding="utf-8")
    head = t[: t.find('<div class="wrap">')]
    head = re.sub(
        r"<title>.*?</title>",
        "<title>Satvik Bhan CA — Class %d One-Pager: %s</title>" % (n, short),
        head,
        flags=re.S,
    )
    tp = "".join(
        '  <div class="topic">\n    <h2>%s</h2>\n    <ul>\n%s    </ul>\n%s  </div>\n\n'
        % (h, "".join("      <li>%s</li>\n" % x for x in items), extra)
        for h, items, extra in topics
    )
    body = (
        """<div class="wrap">

<header>
  <h1>Class %d — One-Pager: %s</h1>
  <div class="tag">UPSC GS-2 IR / Economy — Satvik Bhan CA, last-minute revision sheet</div>
  <div class="backlink">Full notes: <a href="notes.html">notes.html</a> &middot; Previous: <a href="../%s/one-pager.html">previous one-pager</a></div>
</header>

<div class="cols">

%s</div>

<footer>Class %d one-pager &middot; <a href="notes.html">full notes</a> &middot; <a href="%s">static</a> &middot; <a href="../index.html">series index</a></footer>
</div>
</body></html>
"""
        % (n, h1, prev, tp, n, static_rel)
    )
    (BASE / folder / "one-pager.html").write_text(head + body, encoding="utf-8")


def series_card(n, folder, title, sub):
    p = BASE / "index.html"
    t = p.read_text(encoding="utf-8")
    card = (
        """<div class="card"><span class="no">%d</span><div>
  <a href="%s/notes.html">%s</a>
  <a class="pill" href="%s/one-pager.html">1-pager</a>
  <div class="sub">%s</div>
</div></div>

<h2>Static reference</h2>"""
        % (n, folder, title, folder, sub)
    )
    assert t.count("<h2>Static reference</h2>") == 1
    p.write_text(t.replace("<h2>Static reference</h2>", card, 1), encoding="utf-8")


def master_card(n, folder, title, static_rel, topics, first_id, prev_last_id, date_label, old_meta, new_meta):
    p = ROOT / "index.html"
    t = p.read_text(encoding="utf-8")
    lis = "".join(
        '          <li><label><input type="checkbox" id="topic-%d"> %s</label></li>\n' % (first_id + i, x)
        for i, x in enumerate(topics)
    )
    mc = """
<div class="lecture-card" data-subject="ca">
      <span class="class-no" title="CA-Satvik-Bhan/%s/">%d</span>
      <span class="lecture-title">
        <a href="CA-Satvik-Bhan/%s/notes.html">%s</a> <a href="CA-Satvik-Bhan/%s/one-pager.html" class="onepager-link">1-pager</a> <a href="CA-Satvik-Bhan/%s" class="onepager-link">static</a>
        <ul class="card-topics">
%s        </ul>
        <span class="chips"><span class="tag tag-ca">Current Affairs</span><span class="tag tag-date">%s</span></span>
      </span>
    </div>
""" % (
        folder,
        n,
        folder,
        title,
        folder,
        static_rel,
        lis,
        date_label,
    )
    i = t.index('id="topic-%d"' % prev_last_id)
    j = t.index("</ul>", i)
    k = t.index("</div>", j) + 6
    t = t[:k] + "\n" + mc + t[k:]
    assert t.count(old_meta) == 1
    t = t.replace(old_meta, new_meta)
    p.write_text(t, encoding="utf-8")