"""Authenticate a private return on a separate host without accepting the model."""

import argparse
import json
from pathlib import Path
import sys

import mlx_handoff as handoff


def inspect_return(*, producer_root, handoff_dir, received_dir):
    # The handoff authenticates its own authority, exact producer checkout,
    # runtime profile and external owner transition before any return is read.
    authorization = handoff.Handoff(handoff_dir, root=Path(producer_root))
    _, manifest, names = handoff.verify_return_envelope(received_dir, handoff=authorization)
    return {
        'handoff_sha256': authorization.sha256,
        'return_manifest_sha256': handoff.digest(manifest),
        'authenticated_artifact_count': len(names),
        'return_envelope_authenticated': True,
        'training_return_complete': False,
        'model_runtime_verified': False,
        'public_weight_permission': False,
        'return_notice': None,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--producer-root', required=True)
    parser.add_argument('--handoff-dir', required=True)
    parser.add_argument('--received-dir', required=True)
    args = parser.parse_args(argv)
    try:
        result = inspect_return(producer_root=args.producer_root, handoff_dir=args.handoff_dir, received_dir=args.received_dir)
    except Exception as error:
        print(handoff.diagnostic(error), file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
