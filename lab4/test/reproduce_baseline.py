"""Reproduce both original failures in an isolated copy (never edit lab1-3)."""
import argparse
from pathlib import Path
import shutil
import subprocess

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
BASELINE = '4f5864ddc6bf0e83d8ec0aac153f4d2263f9d200'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--work', required=True, help='New empty directory outside tracked sources')
    p.add_argument('--sqlite', required=True)
    p.add_argument('--generator', default='MinGW Makefiles')
    args = p.parse_args()
    work = Path(args.work).resolve()
    work.mkdir(parents=True, exist_ok=False)
    source = work/'project'
    shutil.copytree(LAB/'project', source)
    for name in ['service.cpp', 'database.cpp']:
        original = subprocess.check_output(['git', '-c', 'safe.directory='+ROOT.as_posix(),
            'show', BASELINE+':lab3/code/src/'+name], cwd=ROOT)
        (source/'src'/name).write_bytes(original)
    subprocess.run(['cmake', '-S', str(source), '-B', str(work/'build'), '-G', args.generator,
        '-DBUILD_TESTING=ON', '-DSQLITE_SOURCE_DIR='+str(Path(args.sqlite).resolve())], check=True)
    subprocess.run(['cmake', '--build', str(work/'build'), '--config', 'Release',
        '--target', 'reliability_tests', '--parallel', '4'], check=True)
    result = subprocess.run(['ctest', '--test-dir', str(work/'build'), '-C', 'Release',
        '-R', 'reliability_regressions', '-V'], capture_output=True, text=True)
    (work/'baseline-result.txt').write_text(result.stdout+result.stderr, 'utf-8')
    expected = (
        'FAIL R1: invalid UTF-8 persisted instead of input rejection',
        'FAIL R2: failed constructor retained SQLite file handle',
    )
    if result.returncode == 0 or any(message not in result.stdout for message in expected):
        raise RuntimeError('Expected both original failures; inspect baseline-result.txt')
    print('Both original failures reproduced; evidence:', work/'baseline-result.txt')


if __name__ == '__main__':
    main()
