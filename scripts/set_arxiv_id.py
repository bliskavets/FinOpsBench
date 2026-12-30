"""Put the arXiv ID into every link: python scripts/set_arxiv_id.py 2601.01234 [../hf_dataset]"""
import re
import subprocess
import sys
from pathlib import Path

arxiv_id = sys.argv[1]
if not re.fullmatch(r"\d{4}\.\d{5}", arxiv_id):
    sys.exit("The arXiv ID must look like 2601.01234")
root = Path(__file__).resolve().parent.parent
files = [root / "README.md", root / "scripts/site_template.html", root / "scripts/build_site.py", *(Path(p) / "README.md" for p in sys.argv[2:])]
for path in files:
    text = path.read_text()
    path.write_text(text.replace("ARXIV_ID", arxiv_id))
    print(path, text.count("ARXIV_ID"))
subprocess.run([sys.executable, str(root / "scripts/build_site.py")], check=True)
