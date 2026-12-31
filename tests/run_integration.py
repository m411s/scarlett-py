"""Run each GTK check in a fresh interpreter with isolated XDG preferences."""
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CASES = sorted((ROOT / 'tests/integration').glob('test*.py'))


def run_case(case):
    if case not in CASES:
        raise ValueError('Unknown test')
    os.chdir(ROOT / 'src')
    sys.path.insert(0, str(ROOT / 'src'))
    if case.name != 'testindicator.py':
        import scarlett_py
        original = scarlett_py.alsa

        def read_only(card, *args):
            if args != ('contents',):
                raise PermissionError('Only ALSA reads are allowed during tests')
            return original(card, *args)

        scarlett_py.alsa = read_only
    runpy.run_path(str(case))


if __name__ == '__main__':
    if len(sys.argv) == 2:
        with tempfile.TemporaryDirectory() as folder:
            os.environ['XDG_CONFIG_HOME'] = folder
            run_case(Path(sys.argv[1]))
    else:
        for case in CASES:
            print(case.name, flush=True)
            subprocess.run([sys.executable, __file__, str(case)], check=True, timeout=30)
