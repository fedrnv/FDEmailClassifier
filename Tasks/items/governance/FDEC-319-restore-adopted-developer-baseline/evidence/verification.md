# FDEC-319 verification

The published source is f66d8ff99b39fbc99960d0097137215d896bd9e5, tree 905dc8a18328c06c2a206af9a6ba28e398cace88.
The exclusive claim is e366b41cb1e7793cd1651a72a2193ab8767bdb77.
The FDTasks 5.13 developer policy SHA-256 is 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
The repository rules SHA-256 is d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.
Checks ran locally with Windows PowerShell 5.1.26100.33648 and git version 2.45.1.windows.1.

The accepted FDEC-317 source publication is 4afdd2c649a0d28acc567c8756c4a6837f3fb06a.

| Rule | Published Git blob | Canonical SHA-256 |
| --- | --- | --- |
| AGENTS.md | 542dbcace9af197d7ecfef35895852a5aed7a292 | e9100dd7b91516bbdbce8e92ccb0aede6cf4708116d4c93d204c3de92d6af2ad |
| DEVELOPMENT.md | ad32ceee52920b84b922bb1c0fe9f85dc86710d5 | fd3785b8935b68ca32605ea3500bf58b25ae74fe3e60813f388b56416edd91b0 |
| Tasks/AGENTS.md | ba57d8cf0b51c3ae9a7a74441ae2e8f1645f556d | 8271be3e5375638b08e36f2ded22be13352e309e3926d37f92157ad0330d7f91 |

| Criterion | Local command | Result |
| --- | --- | --- |
| AC-01 | powershell -NoProfile -File scripts/validate_tasks/admission.ps1 | PASS. The baseline at da213bbb331ca7dbd1ce0cd5a52d3f2417530ebc rejected AGENTS.md. The candidate reads the accepted native baseline. |
| AC-02 | powershell -NoProfile -File scripts/validate_tasks/check-adoption.ps1 | PASS. All five native task actions reject absent readiness. The manual FDEC-319 proof rejects as stale native readiness. The adopted rules reject changed, missing and redirected checkout entries. The fixture also covers a redirected Tasks directory, a reverted checkout, a changed HEAD blob behind exact checkout bytes, and exact adopted text outside the publication ancestry both before and after a local fixture commit. The historical 5.6 and FDEC-102 identities pass. |
| AC-01 and AC-02 | git diff --check and inspect the scoped source diff | PASS. The implementer reviewed the exact ancestry, Git mode and blob, canonical digest and redirection guards, the historical identity branch and the retained task readiness path. |

The focused checks removed their disposable worktrees. This is the
implementer's focused review. Independent objective review is coordinated
separately. Native 5.13 qualification remains separately governed. FDEC-087
remains Blocked under the restart conditions bound in claim readiness.
The first-closure request awaits allocation.
