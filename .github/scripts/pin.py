"""Point every README image at one exact commit on jsDelivr.

GitHub's own image host fails on and off (503), so the images are served by jsDelivr instead.
A commit cannot name itself, so publishing takes two commits: assets first, then this, then push both.
  python3 .github/scripts/pin.py [commit]     (default: HEAD)
"""
import os, re, subprocess, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sha = subprocess.check_output(["git", "rev-parse", sys.argv[1] if len(sys.argv) > 1 else "HEAD"], cwd=ROOT, text=True).strip()
rd = os.path.join(ROOT, "README.md"); s = open(rd).read()
s, n = re.subn(r'src="(?:https://cdn\.jsdelivr\.net/gh/labrat-0/labrat-0@[0-9a-f]+/)?assets/([^"?]+)(?:\?v=[^"]*)?"',
               lambda m: f'src="https://cdn.jsdelivr.net/gh/labrat-0/labrat-0@{sha}/assets/{m.group(1)}"', s)
open(rd, "w").write(s)
print(n, "images pinned to", sha[:7])
