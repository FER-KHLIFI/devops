#!/usr/bin/env python3
"""Generate the requirement <-> test <-> result matrix from JUnit reports (VAL-08).

Usage: traceability.py REQUIREMENTS.json OUTPUT.md JUNIT.xml [JUNIT.xml ...]
Exit code 1 if a requirement has a failing test or no executed test.
"""
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ORDER = {'ÉCHEC': 3, 'OK': 2, 'IGNORÉ': 1}


def read_results(paths):
    results = {}
    for path in paths:
        for case in ET.parse(path).getroot().iter('testcase'):
            name = case.get('name', '').split('[')[0]
            if case.find('failure') is not None or case.find('error') is not None:
                status = 'ÉCHEC'
            elif case.find('skipped') is not None:
                status = 'IGNORÉ'
            else:
                status = 'OK'
            if ORDER[status] > ORDER.get(results.get(name), 0):
                results[name] = status
    return results


def main(argv):
    if len(argv) < 4:
        print(__doc__, file=sys.stderr)
        return 2
    requirements = json.loads(Path(argv[1]).read_text(encoding='utf-8'))
    results = read_results(argv[3:])
    lines = ['# Matrice de traçabilité (générée automatiquement)', '',
             f"Build : {os.getenv('BUILD_NUMBER', 'local')} — commit : {os.getenv('GIT_COMMIT', 'local')}", '',
             '| Exigence | Priorité | Risque (P×I) | Critère d\'acceptation | Tests exécutés | Verdict |',
             '|---|---|---|---|---|---|']
    problems = []
    for req in requirements:
        found = sorted((n, s) for n, s in results.items() if any(n.startswith(p) for p in req['tests']))
        executed = [s for _, s in found if s != 'IGNORÉ']
        if any(s == 'ÉCHEC' for s in executed):
            verdict = 'NON CONFORME'
        elif not executed:
            verdict = 'NON TESTÉE'
        else:
            verdict = 'CONFORME'
        if verdict != 'CONFORME':
            problems.append(f"{req['id']} : {verdict}")
        tests = '<br>'.join(f'{n} : {s}' for n, s in found) or '—'
        lines.append(f"| {req['id']} {req['statement']} | {req['priority']} | {req['risk']} "
                     f"| {req['criterion']} | {tests} | **{verdict}** |")
    total = len(requirements)
    lines += ['', f'Bilan : {total - len(problems)}/{total} exigences conformes.']
    Path(argv[2]).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(lines[-1])
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
