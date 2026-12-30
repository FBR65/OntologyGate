#!/usr/bin/env python3
"""Prueft, ob jeder Test T... genau einer Stufe zugeordnet ist.

Aufruf: python3 check_stage_tests.py <SPEC.md>

Liest die Stufentabelle (| ST<n> | Inhalt | Beweis | Abhaengig von |) und die
Testtabelle (| T<n> | ... |) aus demselben Dokument, loest Bereiche wie
"T9 bis T25" auf und meldet:
  - Tests, die in keiner Stufe stehen,
  - Tests, die in mehr als einer Stufe stehen.
Exitcode 0 nur, wenn beide Listen leer sind.
"""

import re
import sys
from collections import Counter


def expand(cell: str):
    out = []
    for part in cell.split(','):
        part = part.strip()
        m = re.match(r'T(\d+)\s*bis\s*T(\d+)', part)
        if m:
            out += [f'T{i}' for i in range(int(m.group(1)), int(m.group(2)) + 1)]
        elif re.match(r'^T\d+$', part):
            out.append(part)
    return out


def main(path: str) -> int:
    text = open(path, encoding='utf-8').read()
    stage_tests = []
    for line in text.splitlines():
        m = re.match(r'\|\s*(ST\d+)\s*\|[^|]*\|([^|]*)\|', line)
        if m:
            stage_tests += expand(m.group(2))
    defined = set(re.findall(r'^\| (T\d+) \|', text, re.M))
    counts = Counter(stage_tests)
    missing = sorted(defined - set(stage_tests), key=lambda x: int(x[1:]))
    duplicated = sorted([t for t, n in counts.items() if n > 1], key=lambda x: int(x[1:]))
    print(f'Tests im Dokument: {len(defined)}; zugeordnet: {len(stage_tests)}; eindeutig: {len(counts)}')
    if missing:
        print('in keiner Stufe:', ', '.join(missing))
    if duplicated:
        print('in mehr als einer Stufe:', ', '.join(duplicated))
    if not missing and not duplicated and defined:
        print('OK: jeder Test ist genau einer Stufe zugeordnet')
        return 0
    return 1


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
