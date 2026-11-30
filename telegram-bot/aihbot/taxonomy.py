"""Category labels come from the authoritative Phase 2 taxonomy document (doc 04, section 1) at load time.
Slugs are validated against aih.enums.PRIMARY_CATEGORIES (the engine's copy of the same list). Nothing is duplicated here;
if the document is missing, labels fall back to a title-cased slug."""
import re
from pathlib import Path
from ._engine import REPO_ROOT
from aih.enums import PRIMARY_CATEGORIES

DOC = REPO_ROOT / "docs" / "02-content-infrastructure" / "04-categories-and-taxonomy.md"
_ROW = re.compile(r"^\|\s*`([a-z0-9-]+)`\s*\|\s*([^|]+?)\s*\|")


def _parse(path):
    labels, subs, section = {}, {}, 0
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.startswith("## 1."): section = 1
            elif line.startswith("## 2."): section = 2
            elif line.startswith("## 3."): section = 3
            m = _ROW.match(line)
            if not m: continue
            if section == 1 and m.group(1) in PRIMARY_CATEGORIES:
                labels[m.group(1)] = m.group(2)
            elif section == 2 and m.group(1) in PRIMARY_CATEGORIES:
                subs[m.group(1)] = re.findall(r"`([a-z0-9-]+)`", line.split("|")[2])
    except OSError:
        pass
    return labels, subs


_LABELS, _SUBS = _parse(DOC)


def categories():
    """Ordered list of (slug, label) for every primary category."""
    order = list(_LABELS) + sorted(PRIMARY_CATEGORIES - set(_LABELS))
    return [(s, label(s)) for s in order]


def label(slug):
    return _LABELS.get(slug) or slug.replace("-", " ").title()


def is_category(slug):
    return slug in PRIMARY_CATEGORIES


def subcategories(slug):
    return list(_SUBS.get(slug, []))


def sub_label(sub):
    return sub.replace("-", " ").title()
