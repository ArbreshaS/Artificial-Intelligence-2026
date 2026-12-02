"""
Ndërton versionin statik të faqes (një skedar i vetëm HTML, pa server) nga
web/static/* dhe web/results.json  ->  docs/index.html

Ky skedar mund të hapet me dy klikime ose të publikohet me GitHub Pages (Settings → Pages → /docs).
Pjesët "live" fshihen; për to nevojitet serveri (python web/server.py).

    python web/build_static.py
"""
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):  # shkronjat shqipe dhe simbolet në konsolën e Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def main():
    with open(os.path.join(HERE, "static", "index.html"), encoding="utf-8") as fh:
        html = fh.read()
    with open(os.path.join(HERE, "static", "style.css"), encoding="utf-8") as fh:
        css = fh.read()
    with open(os.path.join(HERE, "static", "app.js"), encoding="utf-8") as fh:
        js = fh.read()
    with open(os.path.join(HERE, "results.json"), encoding="utf-8") as fh:
        results = json.load(fh)
    data = json.dumps(results, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace('<link rel="stylesheet" href="/static/style.css">', f"<style>\n{css}\n</style>")
    html = html.replace('<script src="/static/app.js"></script>',
                        f"<script>window.STATIC_RESULTS = {data};</script>\n<script>\n{js}\n</script>")
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    out = os.path.join(ROOT, "docs", "index.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"U krijua {out} ({os.path.getsize(out) // 1024} KB)")


if __name__ == "__main__":
    main()
