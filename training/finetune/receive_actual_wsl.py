"""Verify a private MLX return on the explicitly approved original workstation.

Run with Python isolated mode.  The producer checkout is authenticated before
any of its Python code is imported; no owner approval is created by this CLI.
"""

import argparse
import importlib
import importlib.util
import json
from pathlib import Path
import sys


CURRENT_DIR = Path(__file__).resolve().parent
CURRENT_ROOT = CURRENT_DIR.parents[1]


def load_current(name, filename):
    spec = importlib.util.spec_from_file_location(name, CURRENT_DIR / filename)
    if spec is None or spec.loader is None:
        raise RuntimeError('receiver_code_unavailable')
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def replace_project_imports(producer):
    """Discard current-project imports before importing authenticated producer code."""
    for name, module in list(sys.modules.items()):
        if name == '__main__':
            continue
        filename = getattr(module, '__file__', None)
        if not filename:
            continue
        try:
            if Path(filename).resolve().is_relative_to(CURRENT_ROOT):
                del sys.modules[name]
        except (OSError, ValueError):
            raise RuntimeError('receiver_import_origin_invalid') from None
    retained = []
    for entry in sys.path:
        try:
            if Path(entry or '.').resolve().is_relative_to(CURRENT_ROOT):
                continue
        except (OSError, ValueError):
            raise RuntimeError('receiver_import_origin_invalid') from None
        retained.append(entry)
    # The return verifier imports the baseline before mlx_evaluate has added
    # its normal search paths.  Keep every project import in the authenticated
    # producer tree, including this early baseline/evaluation dependency.
    sys.path[:] = [str(producer / area) for area in
                   ('training/finetune', 'training/baseline', 'training/eval')] + retained
    importlib.invalidate_caches()


def run(args):
    if not sys.flags.isolated:
        raise RuntimeError('receiver_isolated_python_required')
    if not args.opt_in:
        raise RuntimeError('explicit_opt_in_required')
    # Trusted current code checks the signed bundle, exact clean source and
    # external owner confirmation before importing a byte of producer code.
    sys.path.insert(0, str(CURRENT_DIR))
    import mlx_handoff as trusted_handoff
    from cpu_return_receiver import AuthorizedReceiver
    if sys.platform == 'win32':
        from native_windows_receiver import NativeWindowsReceiver as Receiver
    else:
        Receiver = AuthorizedReceiver
    from ingest_dataset import reject_links

    producer = reject_links(args.producer_root).resolve()
    authorization = trusted_handoff.Handoff(args.handoff_dir, root=producer)
    approved = Receiver(authorization, args.received_dir, args.receiver_owner_file)
    approved.require_runtime()

    # Reimport producer modules from its verified tree.  In particular,
    # train.implementation_hash() must describe the recorded producer tree,
    # not this newer receiver checkout.
    replace_project_imports(producer)
    import mlx_handoff as producer_handoff
    producer_authorization = producer_handoff.Handoff(args.handoff_dir, root=producer)
    receiver_module = load_current('cpu_return_receiver', 'cpu_return_receiver.py')
    if sys.platform == 'win32':
        load_current('windows_job', 'windows_job.py')
        native_module = load_current('native_windows_receiver', 'native_windows_receiver.py')
        receiver_type = native_module.NativeWindowsReceiver
    else:
        receiver_type = receiver_module.AuthorizedReceiver
    receiver = receiver_type(producer_authorization, args.received_dir, args.receiver_owner_file)
    receiver.require_runtime()
    current_return = load_current('_fdec_current_mlx_return', 'mlx_return_training.py')
    return current_return.verify_actual(args.received_dir, authorization=producer_authorization,
                                        args=args, receiver=receiver)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--opt-in', action='store_true')
    for name in ('producer-root', 'handoff-dir', 'received-dir', 'receiver-owner-file', 'export-dir',
                 'llama-cpp-dir', 'config', 'inventory', 'consent', 'split-dir', 'training-annotations',
                 'training-prompt', 'annotations', 'model-dir'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--source-run', action='append', required=True)
    args = parser.parse_args(argv)
    try:
        result = run(args)
    except Exception as error:
        # Never relay dependency exceptions, paths, email content or credentials.
        static = {'receiver_isolated_python_required', 'explicit_opt_in_required',
                  'receiver_requires_owner_selected_wsl2', 'receiver_host_identity_unavailable',
                  'receiver_requires_owner_selected_windows',
                  'receiver_owner_confirmation_must_be_outside_git', 'receiver_owner_confirmation_unavailable',
                  'receiver_owner_confirmation_not_bound', 'receiver_owner_confirmation_time_invalid',
                  'receiver_owner_confirmation_changed', 'receiver_cpu_runtime_unverified',
                  'receiver_origin_not_supported', 'receiver_context_changed', 'actual_training_return_incomplete'}
        code = str(error)
        print(code if code in static else 'actual_return_rejected', file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
