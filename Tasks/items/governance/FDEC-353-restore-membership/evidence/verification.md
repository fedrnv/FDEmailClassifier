# FDEC-353 verification

Windows PowerShell on f80e09d55ef276763613575e2e89739a3a44a0a6, FDTasks 5.15 SHA-256 284cb77b3a864bc8fe53b821c26b37cd242b1d59877aa6cedda7a65ca2aaa501.
The first repository check rejected the missing relationship prefix. The
identity-bound compatibility path now projects exactly one FDEC-352 membership.
A wrong SHA-256 supplied to Assert-PublishedRecoveryFile was rejected.
The original event and parser grammar are unchanged.

The full check initially exposed checkout CRLF differences in the FDEC-093
gate script and three exact publication inputs. Restored the published LF
bytes after checking the hashes. Assert-HostedBuildGraph passed locally.
The final scripts/validate_tasks/repository.ps1 -AsObject invocation passed
with 236 records, one FDEC-352 member and FDEC-352 still InProgress.
No disposable fixture was created. FDEC-352 retains the archive and cleanup
handoff. The host blocked external recursive deletion.
