"""Doc hygiene check: internal Markdown links, JSON validity, python compile, third-party imports. Standard library only.
Run from the repo root: python3 docs/10-final-audit-documentation/check_docs.py"""
import re, json, pathlib, subprocess, sys, ast
ROOT = pathlib.Path(__file__).resolve().parents[2]
files = subprocess.check_output(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, text=True).split("\n")
files = [f for f in files if f]
bad = []
n = 0
for f in files:
    if f.endswith(".md"):
        t = (ROOT / f).read_text(errors="replace")
        t = re.sub(r"```.*?```", "", t, flags=re.S)
        for m in re.finditer(r"\[[^\]]*\]\(([^)\s]+)\)", t):
            u = m.group(1).split("#")[0]
            if not u or re.match(r"[a-z]+:", u): continue
            n += 1
            if not (ROOT / f).parent.joinpath(u).resolve().exists(): bad.append((f, m.group(1)))
print("markdown links checked:", n, "broken:", len(bad))
for b in bad: print("  BROKEN", b)
jb = 0
for f in files:
    if f.endswith(".json"):
        try: json.loads((ROOT / f).read_text())
        except Exception as e: jb += 1; print("BAD JSON", f, e)
print("json files:", sum(f.endswith(".json") for f in files), "invalid:", jb)
std = set(sys.stdlib_module_names) if hasattr(sys, "stdlib_module_names") else set()
local = {"aih", "aihbot", "aihpub", "aihadmin", "helpers", "loader", "_engine", "_deps"}
third = set()
for f in files:
    if f.endswith(".py"):
        try: tree = ast.parse((ROOT / f).read_text())
        except SyntaxError as e: print("SYNTAX", f, e); continue
        for nd in ast.walk(tree):
            if isinstance(nd, ast.Import):
                for a in nd.names: third.add(a.name.split(".")[0])
            elif isinstance(nd, ast.ImportFrom) and nd.level == 0 and nd.module: third.add(nd.module.split(".")[0])
print("non-stdlib, non-local imports:", sorted(third - std - local) or "none")
