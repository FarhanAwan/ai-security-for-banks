"""Writes the project's README.md from 00-base.md and the lesson parts, in lesson order.

    py -X utf8 readme-parts/join.py          from the project folder; change the parts, never README.md itself
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent


def read(path):
    text = path.read_text(encoding='utf-8-sig').replace('\r\n', '\n')
    return re.sub(r'<!--.*?-->\n?', '', text, flags=re.S).strip()


base = read(HERE / '00-base.md')
parts = sorted(HERE.glob('lesson-*.md'))
problems = [f'{name}/ is in the table but not on the disk' for name in re.findall(r'`([\w/-]+?)/`', base.split('## The practice bank')[0]) if not (PROJECT / name).is_dir()]
problems += [f'{d.name}/ is on the disk but not in the table' for d in sorted(PROJECT.iterdir())
             if d.is_dir() and d.name not in ('readme-parts', '__pycache__', 'lesson-03', 'lesson-04') and not d.name.startswith('.') and f'`{d.name}/' not in base]
for p in parts:
    if not read(p).startswith('## Lesson %d' % int(p.stem[-2:])):
        problems.append(f'{p.name} does not start with "## Lesson {int(p.stem[-2:])}"')
(PROJECT / 'README.md').write_text(base + '\n\n' + '\n\n'.join(read(p) for p in parts) + '\n', encoding='utf-8', newline='\n')
print(f'README.md: {len(parts)} lessons')
for line in problems:
    print('CHECK:', line)
sys.exit(1 if problems else 0)
