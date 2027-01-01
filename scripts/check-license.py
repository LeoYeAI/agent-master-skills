#!/usr/bin/env python3
"""Report skills that ship without a per-skill license statement.

Why this exists: the collection re-hosts third-party skills verbatim, and the
repo-level MIT LICENSE covers only what MyClaw authored. Whether a re-hosted
skill may be redistributed is a question about *that* skill's license, and
v0.22.21 answers it for only 724 of 3253 skills (22%): the other 2529 carry no
`license:` field, no LICENSE file and no statement in the body.

Nothing else in the pipeline looks at this. fetch-sources.sh enforces a license
allowlist on the *source repository* (MIT / Apache-2.0), which is the right
first filter but says nothing about an individual skill's terms -- and
anthropics/skills is excluded on exactly this ground while 2529 unlabeled skills
already sit inside the tree.

Report-only. Adding a license to someone else's skill means deciding what they
meant, which is Leo's call. The daily run should surface the number so it can be
worked down, and so a new import cannot quietly make the gap bigger.

Modes:
  (default)   print the summary lines the daily run logs
  --list      print up to 20 slugs per bucket
  --strict    exit 1 when any skill is unlabeled (not used by the daily run yet)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS = REPO_ROOT / 'skills'

FM = re.compile(r'^---\s*\n(.*?)\n---\s*(?:\n|$)', re.S)
# A license statement in the body counts. Deliberately narrow: the word
# "license" appears in plenty of prose that grants nothing.
BODY_LICENSE = re.compile(
    r'^\s*(?:#{1,6}\s*)?(?:license|licence|licensing)\s*:?\s*$'
    r'|\b(?:released|licensed|distributed)\s+under\s+the\s+'
    r'(?:MIT|Apache|BSD|GPL|MPL|ISC|CC[- ]BY)'
    r'|\bMIT\s+License\b',
    re.I | re.M)


def read_skill(skill_dir: Path) -> str:
    for name in ('SKILL.md', 'skill.md'):
        f = skill_dir / name
        if f.is_file():
            return f.read_text(encoding='utf-8', errors='ignore')
    return ''


def detect(skill_dir: Path) -> str:
    """Return 'field', 'file', 'body' or '' for the license evidence found."""
    text = read_skill(skill_dir)
    m = FM.match(text.replace('\r\n', '\n'))
    if m:
        try:
            data = yaml.safe_load(m.group(1))
        except yaml.YAMLError:
            data = None
        if isinstance(data, dict):
            lic = data.get('license') or data.get('licence')
            if isinstance(lic, str) and lic.strip():
                return 'field'
    for p in skill_dir.rglob('*'):
        if p.is_file() and p.name.lower() in ('license', 'license.txt',
                                              'licence', 'licence.txt'):
            return 'file'
    if BODY_LICENSE.search(text):
        return 'body'
    return ''


def main() -> int:
    buckets: dict[str, list[str]] = {'field': [], 'file': [], 'body': [],
                                     'none': []}
    for d in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
        found = detect(d) or 'none'
        buckets[found].append(d.name)

    total = sum(len(v) for v in buckets.values())
    labeled = total - len(buckets['none'])
    print(f'scanned {total} skills')
    print(f'license stated: {labeled} (field {len(buckets["field"])}, '
          f'file {len(buckets["file"])}, body {len(buckets["body"])})')
    print(f'unlabeled skills: {len(buckets["none"])}')
    if '--list' in sys.argv:
        for key in ('none',):
            for slug in buckets[key][:20]:
                print(f'  - {slug}')
            if len(buckets[key]) > 20:
                print(f'  ... and {len(buckets[key]) - 20} more')
    if '--strict' in sys.argv and buckets['none']:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
