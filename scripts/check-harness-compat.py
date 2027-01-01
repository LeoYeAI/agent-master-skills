#!/usr/bin/env python3
"""Classify every skill by which agent harness it can actually run in.

Why this exists: the README has called this collection "harness-agnostic" since
day one, and nothing ever checked that claim. The existing gates cover format
and safety (frontmatter, malware, secrets, references, line endings, syntax,
...). None reads a SKILL.md for a *harness-specific* dependency: a Claude Code
tool name (`AskUserQuestion`, `TodoWrite`), a `$ARGUMENTS` slash placeholder, a
`copilot-instructions` file, an OpenClaw `sessions_spawn` call. A skill whose
instructions say "call AskUserQuestion" simply fails in a runtime that has no
such tool, and v0.22.21 shipped 584 of those with no label on them.

Three tiers, widest to narrowest:
  universal      no harness-specific signal and no bundled code: plain markdown
  host-tools     no harness-specific signal, but ships scripts (.py/.sh/...):
                 needs a host that can execute files, otherwise portable
  harness-bound  instructions name one or more harness-specific tools, paths or
                 frontmatter fields (claude-code, cursor, copilot, openclaw,
                 gemini)

Signals are split so install-path hints do not inflate the bound tier. A skill
that says `cp -r ... ~/.claude/skills/` is telling the reader where files go,
not requiring Claude Code; 511 skills do that and only 345 carry a real
Claude-only instruction. Install hints are reported separately.

Static text heuristics only. They under-report by design: a skill that says
"run the script" without naming a tool is invisible to this scan. The tier is a
lower bound on incompatibility, not a guarantee of portability.

Modes:
  (default)      print the summary lines the daily run logs
  --report PATH  write the markdown report (default HARNESS_COMPAT.md)
  --check        fail if HARNESS_COMPAT.md is stale vs a fresh scan
  --write-readme rewrite the <!-- harness-tiers:start --> block in README.md and
                 README.zh-CN.md, so the numbers the README quotes cannot drift
                 from the scan that produces them
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS = REPO_ROOT / 'skills'
REPORT_FILE = REPO_ROOT / 'HARNESS_COMPAT.md'
README_BLOCK = re.compile(
    r'(<!-- harness-tiers:start -->).*?(<!-- harness-tiers:end -->)', re.S)
README_FILES = ['README.md', 'README.zh-CN.md']

# Executable payload shipped inside the skill directory. Same extension set
# check-secrets.py scans; a skill carrying any of these needs exec + a shell.
SCRIPT_EXT = {'.py', '.sh', '.bash', '.js', '.mjs', '.cjs', '.ts', '.rb', '.go',
              '.php', '.ps1'}

# Harness-specific signals that mean the skill cannot run elsewhere as written.
STRONG: list[tuple[str, list[str]]] = [
    ('claude-code', [
        r'\b(AskUserQuestion|WebFetch|TodoWrite|ExitPlanMode|NotebookEdit|'
        r'MultiEdit|SlashCommand)\b',            # tool names only Claude has
        r'\$ARGUMENTS\b',                         # slash-command placeholder
        r'^allowed-tools\s*:',                    # Claude frontmatter field
        r'\bclaude\s+(?:-p|--print)\b',           # claude CLI invocation
        r'\b(?:Task|Skill)\s+tool\b',             # named Claude tool
        r'CLAUDE\.md',
        r'\.claude/(?:settings|agents|commands|hooks)\b',
    ]),
    ('cursor', [
        r'\.cursor/rules\b',
        r'\.mdc\b',
    ]),
    ('copilot', [
        r'copilot-instructions',
    ]),
    ('openclaw', [
        r'\bsessions_spawn\b',
        r'\bmessage\(action=',
        r'openclaw\s+(?:gateway|cron|status)\b',
    ]),
    ('gemini', [
        r'GEMINI\.md',
    ]),
]

# Install-path hints: where a harness keeps skills. Informational, not binding.
HINTS = [r'~/\.claude|\.claude/skills', r'~/\.agents/skills|\.agents/skills',
         r'~/\.openclaw|\.openclaw/', r'\.cursor/skills', r'\.github/skills',
         r'~/\.gemini/']

COMPILED = [(label, [re.compile(rx, re.M) for rx in rxs])
            for label, rxs in STRONG]
COMPILED_HINTS = [re.compile(rx) for rx in HINTS]


def read_skill(skill_dir: Path) -> str:
    for name in ('SKILL.md', 'skill.md'):
        f = skill_dir / name
        if f.is_file():
            return f.read_text(encoding='utf-8', errors='ignore')
    return ''


def ships_code(skill_dir: Path) -> bool:
    return any(p.is_file() and p.suffix.lower() in SCRIPT_EXT
               for p in skill_dir.rglob('*'))


def analyze(skill_dir: Path):
    text = read_skill(skill_dir)
    harnesses = [label for label, rxs in COMPILED
                 if any(rx.search(text) for rx in rxs)]
    hint = any(rx.search(text) for rx in COMPILED_HINTS)
    code = ships_code(skill_dir)
    if harnesses:
        tier = 'harness-bound'
    elif code:
        tier = 'host-tools'
    else:
        tier = 'universal'
    return tier, harnesses, code, hint


def scan():
    rows = []
    for d in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
        tier, harnesses, code, hint = analyze(d)
        rows.append((d.name, tier, harnesses, code, hint))
    per_harness: dict[str, int] = {}
    for _, _, harnesses, _, _ in rows:
        for h in harnesses:
            per_harness[h] = per_harness.get(h, 0) + 1
    return rows, per_harness


def counts(rows) -> dict[str, int]:
    c = {'universal': 0, 'host-tools': 0, 'harness-bound': 0}
    for row in rows:
        c[row[1]] += 1
    return c


def summary(rows, per_harness) -> list[str]:
    c = counts(rows)
    lines = [
        f'scanned {len(rows)} skills',
        f'compatibility tiers: universal {c["universal"]}, '
        f'host-tools {c["host-tools"]}, harness-bound {c["harness-bound"]}',
    ]
    for label, _ in STRONG:
        lines.append(f'  bound to {label}: {per_harness.get(label, 0)}')
    return lines


def render(rows, per_harness) -> str:
    c = counts(rows)
    total = len(rows)
    pct = lambda n: f'{n * 100 // max(total, 1)}%'
    hints = sum(1 for r in rows if r[4])
    out = [
        '# Harness Compatibility Audit',
        '',
        'Generated by `scripts/check-harness-compat.py` from the `skills/` tree '
        '— do not edit by hand.',
        '',
        'Static text heuristics. The tier is a lower bound on incompatibility, '
        'not a guarantee of portability: a skill that says "run the script" '
        'without naming a tool is invisible to this scan.',
        '',
        f'{total} skills scanned.',
        '',
        '| Tier | Skills | Share | Meaning |',
        '|---|---|---|---|',
        f'| `universal` | {c["universal"]} | {pct(c["universal"])} | '
        'no harness-specific signal, no bundled code — plain markdown |',
        f'| `host-tools` | {c["host-tools"]} | {pct(c["host-tools"])} | '
        'no harness-specific signal, ships scripts — needs a host that can run them |',
        f'| `harness-bound` | {c["harness-bound"]} | {pct(c["harness-bound"])} | '
        'instructions name a harness-specific tool, path or field |',
        '',
        '## Harness-specific signals',
        '',
        '| Harness | Skills bound |',
        '|---|---|',
    ]
    for label, _ in STRONG:
        out.append(f'| {label} | {per_harness.get(label, 0)} |')
    out += [
        '',
        f'{hints} skills mention a harness install path (`.claude/skills/`, '
        '`~/.openclaw/`, ...) without depending on it. Reported separately: an '
        'install hint is not a requirement.',
        '',
        '## Skills by tier',
        '',
    ]
    for tier in ('harness-bound', 'host-tools', 'universal'):
        slugs = [name for name, t, _, _, _ in rows if t == tier]
        out.append(f'### `{tier}` ({len(slugs)})')
        out.append('')
        out.append(', '.join(f'`{s}`' for s in slugs) if slugs else '_(none)_')
        out.append('')
    return '\n'.join(out) + '\n'


def readme_block(rows, per_harness) -> str:
    c = counts(rows)
    total = len(rows)
    pct = lambda n: f'{n * 100 // max(total, 1)}%'
    return '\n'.join([
        '<!-- harness-tiers:start -->',
        f'| Tier | Skills | Share | Meaning |',
        '|---|---|---|---|',
        f'| `universal` | {c["universal"]} | {pct(c["universal"])} | '
        'no harness-specific signal, no bundled code |',
        f'| `host-tools` | {c["host-tools"]} | {pct(c["host-tools"])} | '
        'ships scripts — needs a host that can execute files |',
        f'| `harness-bound` | {c["harness-bound"]} | {pct(c["harness-bound"])} | '
        'names a harness-specific tool, path or field |',
        '',
        f'Of {total} skills scanned, `harness-bound` breaks down as: '
        + ', '.join(f'{label} {per_harness.get(label, 0)}' for label, _ in STRONG)
        + '.',
        '<!-- harness-tiers:end -->',
    ])


def update_readmes(rows, per_harness) -> None:
    block = readme_block(rows, per_harness)
    for name in README_FILES:
        path = REPO_ROOT / name
        if not path.is_file():
            continue
        text = path.read_text(encoding='utf-8')
        if not README_BLOCK.search(text):
            print(f'{name}: no harness-tiers block; skipped')
            continue
        path.write_text(README_BLOCK.sub(lambda m: block, text, count=1),
                        encoding='utf-8')
        print(f'{name}: harness-tiers block updated')


def check_readmes(rows, per_harness) -> list[str]:
    block = readme_block(rows, per_harness)
    stale = []
    for name in README_FILES:
        path = REPO_ROOT / name
        if not path.is_file():
            continue
        text = path.read_text(encoding='utf-8')
        m = README_BLOCK.search(text)
        if not m:
            stale.append(f'{name}: missing harness-tiers block')
        elif m.group(0) != block:
            stale.append(f'{name}: harness-tiers block is stale')
    return stale


def main() -> int:
    check_only = '--check' in sys.argv
    write_readme = '--write-readme' in sys.argv
    report_path = None
    if '--report' in sys.argv:
        i = sys.argv.index('--report')
        report_path = Path(sys.argv[i + 1]) if i + 1 < len(sys.argv) else REPORT_FILE

    rows, per_harness = scan()
    for line in summary(rows, per_harness):
        print(line)

    if write_readme:
        update_readmes(rows, per_harness)

    if check_only:
        ok = True
        current = (REPORT_FILE.read_text(encoding='utf-8')
                   if REPORT_FILE.is_file() else '')
        if current == render(rows, per_harness):
            print('HARNESS_COMPAT.md is up to date')
        else:
            print('HARNESS_COMPAT.md is stale; run '
                  'scripts/check-harness-compat.py --report')
            ok = False
        for problem in check_readmes(rows, per_harness):
            print(problem)
            ok = False
        return 0 if ok else 1

    if report_path is not None:
        report_path.write_text(render(rows, per_harness), encoding='utf-8')
        print(f'wrote {report_path}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
