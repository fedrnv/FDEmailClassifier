#!/usr/bin/env python3
"""Synthetic recovery tests for interrupted and uncertain launches."""
import unittest
import stage_lifecycle as stage


class StageLifecycleTests(unittest.TestCase):
    def test_start_requires_no_prior_or_concurrent_work(self):
        self.assertEqual(stage.start_decision(stage.ABSENT, False, False, False, False), 'write-intent-and-launch')
        for args in (
            (stage.RUNNING, False, False, False, False),
            (stage.ABSENT, True, False, False, False),
            (stage.ABSENT, False, True, False, False),
            (stage.ABSENT, False, False, True, False),
            (stage.ABSENT, False, False, False, True),
            (stage.ABSENT, None, False, False, False),
        ):
            self.assertEqual(stage.start_decision(*args), 'refuse')

    def test_crash_reconciliation_never_relaunches(self):
        decide = stage.finish_decision
        self.assertEqual(decide(stage.RUNNING, True, False, False, False, True, stage.CGROUP_POPULATED), 'wait')
        self.assertEqual(decide(stage.ABSENT, True, False, False, False, True, stage.CGROUP_ABSENT), 'retain-uncertainty')
        self.assertEqual(decide(stage.FAILED, True, False, False, True, True, stage.CGROUP_EMPTY), 'retain-failure')
        self.assertEqual(decide(stage.SUCCEEDED, True, False, False, True, True, stage.CGROUP_EMPTY), 'write-proof')
        self.assertEqual(decide(stage.SUCCEEDED, True, True, True, True, True, stage.CGROUP_EMPTY), 'stop-unit')
        self.assertEqual(decide(stage.ABSENT, True, True, True, True, True, stage.CGROUP_ABSENT), 'clear-intent')

    def test_bad_evidence_or_live_cgroup_never_succeeds(self):
        decide = stage.finish_decision
        self.assertEqual(decide(stage.SUCCEEDED, False, False, False, True, True, stage.CGROUP_EMPTY), 'refuse')
        self.assertEqual(decide(stage.SUCCEEDED, True, True, False, True, True, stage.CGROUP_EMPTY), 'refuse')
        self.assertEqual(decide(stage.SUCCEEDED, True, False, False, True, False, stage.CGROUP_EMPTY), 'refuse')
        self.assertEqual(decide(stage.SUCCEEDED, True, False, False, False, True, stage.CGROUP_EMPTY), 'retain-failure')
        self.assertEqual(decide(stage.SUCCEEDED, True, True, True, True, True, stage.CGROUP_POPULATED), 'retain-failure')
        self.assertEqual(decide(stage.SUCCEEDED, True, True, True, True, True, stage.CGROUP_UNKNOWN), 'refuse')
        self.assertEqual(decide(stage.SUCCEEDED, True, True, True, True, True, None), 'refuse')


if __name__ == '__main__':
    unittest.main()
