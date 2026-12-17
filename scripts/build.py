#!/usr/bin/env python3
"""Build a browser tool using Python's standard library; no network required."""
from familiar import gallery
from html import escape
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def metadata(root=ROOT):
    tool = json.loads((root / "tool.json").read_text(encoding="utf-8"))
    required = {"id", "title", "description", "category", "tags", "icon", "url", "source", "hosting", "access", "data_info"}
    if not isinstance(tool, dict) or set(tool) != required:
        raise ValueError("tool.json has missing or unknown fields")
    for key in required - {"tags", "data_info"}:
        if not isinstance(tool[key], str) or not tool[key].strip():
            raise ValueError(f"tool.json: {key} must be a nonempty string")
    if not SLUG.fullmatch(tool["id"]) or tool["url"] != f'/{tool["id"]}/' or tool["hosting"] != "project":
        raise ValueError("Use a lowercase tool ID, matching /id/ URL and project hosting")
    if not isinstance(tool["tags"], list) or not all(isinstance(t, str) and t.strip() for t in tool["tags"]):
        raise ValueError("tags must be an array of nonempty strings")
    if tool["access"] != "browser":
        raise ValueError("This starter produces an immediately usable browser tool; use access: browser")
    info = tool["data_info"]
    if (not isinstance(info, dict) or info.get("mode") not in ("snapshot", "live", "local", "reference", "mixed")
            or not isinstance(info.get("detail"), str) or not info["detail"].strip()):
        raise ValueError("Describe the tool's inputs for its homepage card in data_info")
    guide = (root / "README.md").read_text(encoding="utf-8")
    begin, end = "<!-- coolcode:guide -->", "<!-- /coolcode:guide -->"
    if guide.count(begin) != 1 or guide.count(end) != 1 or not guide.partition(begin)[2].partition(end)[0].strip() or guide.index(begin) > guide.index(end):
        raise ValueError("Include a practical README note between the coolcode:guide markers")
    source = urlsplit(tool["source"])
    if source.scheme != "https" or not source.hostname or source.username is not None or any(c.isspace() for c in tool["source"]) or "\\" in tool["source"]:
        raise ValueError("source must be an HTTPS URL without credentials or whitespace")
    return tool


def build(root=ROOT):
    tool = metadata(root)
    output = root / "dist"
    if output.is_symlink():
        raise ValueError("dist must not be a symlink")
    web = root / "web"
    if web.is_symlink() or any(p.is_symlink() for p in web.rglob("*")):
        raise ValueError("web/ must not contain symlinks")
    with tempfile.TemporaryDirectory(prefix="coolcode-tool-") as temporary:
        stage = Path(temporary) / "site"
        shutil.copytree(web, stage)
        from edition import expand
        expand(root / "data", stage)
        index = stage / "index.html"
        page = index.read_text(encoding="utf-8")
        for token, key in {"TITLE": "title", "DESCRIPTION": "description", "TOOL_ID": "id", "SOURCE_URL": "source"}.items():
            placeholder = "{{" + token + "}}"
            if placeholder not in page:
                raise ValueError(f"Missing template placeholder: {placeholder}")
            page = page.replace(placeholder, escape(tool[key], quote=True))
        if re.search(r"\{\{[A-Z_]+\}\}", page):
            raise ValueError("Unresolved template placeholder in web/index.html")
        rows=json.loads((stage/'data/CA.json').read_text())
        from reconcile import check_prior, verify_counts
        status=json.loads((stage/'data/status.json').read_text())
        check_prior(rows,status)
        verify_counts(rows,status['reconciliation'])
        counts=Counter(r['year'] for r in rows if r.get('year'))
        bars=''.join(f'<a href="./trends/?period={escape(y)}" aria-label="{escape(y)}, {n} disposal records">'
                     f'<b>{n}</b><i style="height:{55*n/max(counts.values()):.1f}px"></i><span>{escape(y[:4])}</span></a>'
                     for y,n in sorted(counts.items()))
        preview=f"""<section class="panel preview"><div><h2><a href="./trends/">Public land over time →</a></h2>
        <p>Choose a fiscal year to inspect Nova Scotia disposal records. Compare contract prices, find $1 entries or
        <a href="./trends/?series=sales">track federal listings by observation date</a>.</p></div>
        <div><strong>Nova Scotia records by fiscal start year</strong><div class="mini">{bars}</div></div></section>"""
        page=page.replace('<!-- trend preview -->',preview)
        page = page.replace("<!-- familiar -->",gallery(stage,tool))
        index.write_text(page, encoding="utf-8")
        trends=stage/'trends/index.html'
        years=''.join(f'<tr><td><a href="?period={escape(y)}">{escape(y)}</a></td><td>{n}</td></tr>' for y,n in sorted(counts.items()))
        table=f"""<details class="panel"><summary>All Nova Scotia disposal counts by fiscal year</summary>
        <p>These totals include every provincial file in this edition, regardless of the chart filters.</p>
        <table><thead><tr><th>Fiscal year</th><th>Disposal records</th></tr></thead><tbody>{years}</tbody></table>
        <p><a href="https://data.novascotia.ca/d/2kw3-tjdw">Nova Scotia real property disposals</a></p></details>"""
        trends.write_text(trends.read_text().replace('<!-- fiscal table -->',table))
        urls=['https://coolcode.ca/surplus-crown/'+path for path in ('','trends/','familiar/')]
        (stage/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+
            ''.join('<url><loc>'+url+'</loc></url>' for url in urls)+'</urlset>')
        (stage / ".nojekyll").touch()
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(stage, output)
    print(f'Built dist/ for {tool["id"]}')


if __name__ == "__main__":
    try:
        build()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Build failed: {exc}")
