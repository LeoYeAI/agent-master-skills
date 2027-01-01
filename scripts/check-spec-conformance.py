#!/usr/bin/env python3
"""Check every skill against the Agent Skills specification (agentskills.io).

The collection advertises itself as following the Agent Skills spec, and
check-frontmatter.py only proves a YAML block parses and carries a non-empty
name/description. It never checks the constraints the spec actually states:

  name         required, <= 64 chars, lowercase a-z, 0-9 and '-', no leading or
               trailing hyphen, no consecutive hyphens, MUST equal the parent
               directory name
  description  required, <= 1024 chars
  compatibility optional, <= 500 chars

Measured on v0.22.21: 827 skills ship a frontmatter name that differs from their
directory, 157 use a name that is not a lowercase-hyphen slug ("Founder OS"),
4 exceed 64 characters, 5 have a description over 1024 characters, and 165
distinct names are used by 477 directories (self-improvement alone is used 50
times). OpenClaw and ClawHub both key skills off the frontmatter name, so a
duplicated name is not a style nit: 49 of those 50 directories are shadowed.

Report-only. Renaming a skill changes its published slug and collapsing the
duplicate directories deletes shipped content -- both are Leo's call, not
something an unattended daily run should do. The run surfaces the counts so the
number is visible and can be worked down.

Modes:
  (default)   print the summary lines the daily run logs
  --list      also print up to 20 offenders per category
  --strict    exit 1 when any finding exists (not used by the daily run yet)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS = REPO_ROOT / 'skills'

FM = re.compile(r'^---\s*\n(.*?)\n---\s*(?:\n|$)', re.S)
SLUG = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
MAX_NAME = 64
MAX_DESC = 1024
MAX_COMPAT = 500


def read_frontmatter(skill_dir: Path):
    for name in ('SKILL.md', 'skill.md'):
        f = skill_dir / name
        if not f.is_file():
            continue
        text = f.read_text(encoding='utf-8', errors='ignore').replace('\r\n', '\n')
        m = FM.match(text)
        if not m:
            return None
        try:
            data = yaml.safe_load(m.group(1))
        except yaml.YAMLError:
            return None
        return data if isinstance(data, dict) else None
    return None


def main() -> int:
    categories: dict[str, list[str]] = {
        'name_not_slug': [], 'name_too_long': [], 'name_differs_from_dir': [],
        'name_duplicated': [], 'description_too_long': [],
        'compatibility_too_long': [],
    }
    seen_names: dict[str, list[str]] = {}
    checked = 0

    for d in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
        data = read_frontmatter(d)
        if data is None:
            continue
        checked += 1
        name = data.get('name')
        name = name.strip() if isinstance(name, str) else ''
        desc = data.get('description')
        desc = ' '.join(desc.split()) if isinstance(desc, str) else ''
        compat = data.get('compatibility')

        if name:
            seen_names.setdefault(name, []).append(d.name)
            if not SLUG.match(name):
                categories['name_not_slug'].append(f'{d.name}: {name!r}')
            if len(name) > MAX_NAME:
                categories['name_too_long'].append(f'{d.name}: {len(name)} chars')
            if name != d.name:
                categories['name_differs_from_dir'].append(f'{d.name}: name={name!r}')
        if len(desc) > MAX_DESC:
            categories['description_too_long'].append(f'{d.name}: {len(desc)} chars')
        if isinstance(compat, str) and len(' '.join(compat.split())) > MAX_COMPAT:
            categories['compatibility_too_long'].append(f'{d.name}: {len(compat)} chars')

    for name, dirs in sorted(seen_names.items()):
        if len(dirs) > 1:
            categories['name_duplicated'].append(
                f'{name!r} used by {len(dirs)} dirs: ' + ', '.join(dirs[:6]))

    total = sum(len(v) for v in categories.values())
    print(f'scanned {checked} skills')
    print(f'spec deviations: {total} across {len(categories)} categories '
          f'(report-only)')
    for key in ('name_differs_from_dir', 'name_duplicated', 'name_not_slug',
                'name_too_long', 'description_too_long',
                'compatibility_too_long'):
        print(f'  {key}: {len(categories[key])}')
    if '--list' in sys.argv:
        for key, items in categories.items():
            if not items:
                continue
            print(f'\n[{key}] {len(items)}')
            for item in items[:20]:
                print(f'  - {item}')
            if len(items) > 20:
                print(f'  ... and {len(items) - 20} more')
    if '--strict' in sys.argv and total:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
