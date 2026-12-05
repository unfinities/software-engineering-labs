"""Reproduce Cppcheck and ESBMC reports without modifying application sources."""
import argparse
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

LAB = Path(__file__).resolve().parents[1]


def run(command, output):
    result = subprocess.run(list(map(str, command)), cwd=LAB, capture_output=True,
                            text=True, encoding='utf-8', errors='replace', timeout=180)
    text = result.stdout + result.stderr
    # Keep public records portable; only workspace prefixes are removed.
    text = text.replace(str(LAB.resolve()), '.').replace(LAB.as_posix(), '.')
    output.write_text(text, encoding='utf-8')
    return result, text


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--cppcheck', required=True)
    p.add_argument('--esbmc', required=True)
    args = p.parse_args()
    cpp = Path(args.cppcheck).resolve()
    esbmc = Path(args.esbmc).resolve()
    for mode in ['before', 'after']:
        defs = ['-DBROKEN'] if mode == 'before' else []
        for case in range(1, 4):
            result = subprocess.run([str(cpp), '--enable=warning,style,performance,portability',
                '--inconclusive', '--std=c++20', '--platform=win64', '--xml', '--xml-version=2',
                f'-DCASE={case}', *defs, 'analyze/injected/verify.c'], cwd=LAB,
                capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
            (LAB/f'analyze/CppCheck/case-{case}-{mode}.xml').write_text(result.stderr, 'utf-8')
            ET.fromstring(result.stderr)
            _, text = run([esbmc, 'analyze/injected/verify.c', f'-DCASE={case}',
                *defs, '--memory-leak-check', '--unwind', '10'],
                LAB/f'analyze/ESBMC/case-{case}-{mode}.txt')
            expected = 'VERIFICATION FAILED' if mode == 'before' else 'VERIFICATION SUCCESSFUL'
            if expected not in text:
                raise RuntimeError(f'Unexpected formal result case {case} {mode}')
    result = subprocess.run([str(cpp), '--enable=warning,style,performance,portability',
        '--inconclusive', '--std=c++20', '--platform=win64', '--xml', '--xml-version=2',
        '-Iproject/include', '--suppress=missingIncludeSystem', 'project/src'], cwd=LAB,
        capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
    (LAB/'analyze/CppCheck/project.xml').write_text(result.stderr, 'utf-8')
    ET.fromstring(result.stderr)
    print('Cppcheck production and before/after corpus scans complete; '
          'ESBMC 3 counterexamples and 3 repaired harness checks complete.')


if __name__ == '__main__':
    main()
