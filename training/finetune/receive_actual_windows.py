"""Isolated native-Windows entry point for the authenticated CPU receiver."""

import importlib.util
from pathlib import Path
import sys


def main():
    if sys.platform != 'win32':
        print('receiver_requires_owner_selected_windows', file=sys.stderr)
        return 2
    spec = importlib.util.spec_from_file_location('_fdec_receiver_cli',
                                                  Path(__file__).resolve().with_name('receive_actual_wsl.py'))
    if spec is None or spec.loader is None:
        print('actual_return_rejected', file=sys.stderr)
        return 2
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.main()


if __name__ == '__main__':
    raise SystemExit(main())
