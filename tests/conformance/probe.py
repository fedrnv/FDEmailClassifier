# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path
import sys

import fdemailclassifier as fdec


def fixture(blocked):
    classifier = fdec.Classifier.__new__(fdec.Classifier)
    classifier._handle, _ = fdec._native._synthetic_selected_classifier(blocked)
    return classifier


def print_error(expected, operation):
    try:
        operation()
    except expected as error:
        print(type(error).__name__)
        return
    raise AssertionError("Python conformance operation unexpectedly succeeded")


def main():
    if not all(Path(module.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
               for module in (fdec, fdec._native)):
        raise RuntimeError("Python adapter must use the installed wheel")
    subject, body, missing_body, invalid_attempts, scenario = sys.argv[1:]
    if scenario == "cancel":
        with fixture(True) as blocked:
            request = blocked.submit(subject, body)
            request.cancel()
            print_error(fdec.CancelledError, request.result)
        return
    if scenario != "classify":
        raise ValueError("unknown scenario")
    with fixture(False) as live:
        print(json.dumps(live.classify(subject, body)))
        print_error(fdec.InvalidInputError,
                    lambda: live.submit(subject, body, attempts=int(invalid_attempts)))
        print(json.dumps(live.submit(subject, body).result()))
        print_error(fdec.InvalidInputError, lambda: live.submit(subject, missing_body))
        print(json.dumps(live.submit(subject, body).result()))


if __name__ == "__main__":
    main()
