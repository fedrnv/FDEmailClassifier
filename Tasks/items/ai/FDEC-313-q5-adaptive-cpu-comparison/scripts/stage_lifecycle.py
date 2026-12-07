#!/usr/bin/env python3
"""Pure decisions for a single privately isolated diagnostic stage.

The caller must hold the stage lock and authenticate the unit, code manifest,
intent, artifact and proof. This module never starts or stops a process and
never treats a missing unit as proof that an uncertain launch did not occur.
"""

ABSENT = 'absent'
RUNNING = 'running'
SUCCEEDED = 'succeeded'
FAILED = 'failed'
CGROUP_ABSENT = 'absent'
CGROUP_EMPTY = 'empty'
CGROUP_POPULATED = 'populated'
CGROUP_UNKNOWN = 'unknown'


def start_decision(unit_state, intent_exists, artifact_exists, proof_exists, another_live):
    if any(type(value) is not bool for value in (intent_exists, artifact_exists, proof_exists, another_live)):
        return 'refuse'
    if unit_state != ABSENT or intent_exists or artifact_exists or proof_exists or another_live:
        return 'refuse'
    return 'write-intent-and-launch'


def finish_decision(unit_state, intent_valid, proof_exists, proof_valid,
                    artifact_valid, code_valid, cgroup_state):
    """Return the next reversible reconciliation step; never erase uncertainty."""
    if (any(type(value) is not bool for value in (intent_valid, proof_exists, proof_valid, artifact_valid, code_valid))
            or not intent_valid or unit_state not in (ABSENT, RUNNING, SUCCEEDED, FAILED)):
        return 'refuse'
    if not code_valid or cgroup_state not in (CGROUP_ABSENT, CGROUP_EMPTY, CGROUP_POPULATED):
        return 'refuse'
    if proof_exists and not proof_valid:
        return 'refuse'
    if unit_state == RUNNING:
        return 'wait'
    if unit_state == FAILED or cgroup_state == CGROUP_POPULATED:
        return 'retain-failure'
    if unit_state == ABSENT:
        if proof_exists and proof_valid and artifact_valid:
            return 'clear-intent'
        return 'retain-uncertainty'
    if not artifact_valid:
        return 'retain-failure'
    if not proof_exists:
        return 'write-proof'
    return 'stop-unit'
