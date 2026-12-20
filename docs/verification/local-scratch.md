# Managed scratch for local verification

From Windows PowerShell, invoke the runner with a trusted, synchronous
verification executable and its arguments. The command keeps your working
directory and streams its normal output.

```powershell
& .\scripts\Invoke-LocalVerification.ps1 -Program cargo -ArgumentList @(
    'test', '--locked', '--offline', '-p', 'fdemailclassifier-server'
)
$LASTEXITCODE
```

The runner creates a unique scratch directory directly under the checkout's
ignored `local/` directory and assigns its subdirectories to
`CARGO_TARGET_DIR`, `TEMP` and `TMP`. It restores the previous environment and
removes the owned directory when the command exits, including on a nonzero
exit. With successful cleanup, `$LASTEXITCODE` is the child's exit code.

The checkout must already ignore `local/`. A local clone can use the
repository's existing `/local/` rule in its Git exclude file, identified by
`git rev-parse --git-path info/exclude`. A linked worktree uses its own
`local/` directory and the repository's shared exclude rules.

Commands should honor the scratch environment and wait for every process
that uses it to exit. The runner manages the directories it creates. An
explicit output path supplied to a child remains under the caller's control.
Reparse points in the scratch path are rejected, and cleanup stops at
unexpected reparse entries without traversing them. Cleanup also checks for
replacement of the owned directory. A denied or locked deletion reports the
exact scratch path. Windows path length limits still apply to the child and
its tools, so deeply nested checkouts can make some checks fail. Host
termination can interrupt the lifetime before cleanup runs. Handle any
retained directory under the applicable host and owner permissions.
