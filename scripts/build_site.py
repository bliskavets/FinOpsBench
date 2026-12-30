"""Build docs/index.html from scripts/site_template.html and docs/data/*.json.

To add a model, edit docs/data/results.json and run: python scripts/build_site.py
"""
import datetime
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS, URL = ROOT / "docs", "https://bliskavets.github.io/FinOpsBench/"
AUTHORS = ["Barys Liskavets", "Maxim Ushakov", "Shuvendu Roy", "Alireza Sepas-Moghaddam", "Mark Klibanov", "Shane K. Luke", "Ali Etemad"]
results = json.loads((DOCS / "data/results.json").read_text())
examples = json.loads((DOCS / "data/examples.json").read_text())


def static_board() -> str:
    """Plain rows for search engines and readers without JavaScript; app.js replaces them."""
    rows = [("Ledger", r) for r in results["ledger"]] + [(f"Filings, {g['title'].lower()}", r) for g in results["filings"] for r in g["rows"]]
    cells = "".join(f"<tr><td>{html.escape(part)}</td><td>{html.escape(r['model'])}</td><td>{html.escape(r['org'])}</td><td>{r['score']:.1f}</td></tr>" for part, r in rows)
    return f"<thead><tr><th>Part</th><th>Model</th><th>Developer</th><th>Accuracy, %</th></tr></thead><tbody>{cells}</tbody>"


people = [{"@type": "Person", "name": a} for a in AUTHORS]
jsonld = {"@context": "https://schema.org", "@graph": [
    {"@type": "Dataset", "name": "FinOpsBench", "url": URL, "license": "https://opensource.org/license/mit", "creator": people, "inLanguage": "en",
     "isAccessibleForFree": True, "description": "Benchmark for LLM agents on financial analysis tasks with tool use: 5,979 synthetic Ledger tasks and 1,108 Filings tasks based on FinQA.",
     "keywords": ["LLM agents", "tool use", "financial analysis", "benchmark", "leaderboard", "text-to-SQL"],
     "sameAs": "https://huggingface.co/datasets/bliskavets/FinOpsBench",
     "distribution": [{"@type": "DataDownload", "encodingFormat": "application/vnd.apache.parquet", "contentUrl": "https://huggingface.co/datasets/bliskavets/FinOpsBench"}]},
    {"@type": "ScholarlyArticle", "headline": "FinOpsBench: A Benchmark for Evaluating Agentic LLMs on Financial Analysis Tasks with Tool Use",
     "author": people, "url": "https://arxiv.org/abs/ARXIV_ID", "datePublished": "2027", "image": URL + "assets/social.png"}]}
dump = lambda d: json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
page = (ROOT / "scripts/site_template.html").read_text()
for key, value in {"JSONLD": dump(jsonld), "BOARD": static_board(), "RESULTS": dump(results), "EXAMPLES": dump(examples)}.items():
    page = page.replace("{{" + key + "}}", value)
(DOCS / "index.html").write_text(page)
(DOCS / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  <url><loc>{URL}</loc><lastmod>{datetime.date.today()}</lastmod></url>\n</urlset>\n')
print("docs/index.html", len(page) // 1024, "KB")
