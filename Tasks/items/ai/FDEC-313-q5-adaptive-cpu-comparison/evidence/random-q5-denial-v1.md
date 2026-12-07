# FDEC-313 random Q5 denial control

This control exercises the public random Q5 technical fixture with synthetic
adapters against the FDEC-313 qualified technical test binary. It checks that
the specific unqualified technical tuples are refused and that the Rust test
observes no general native generation. Its fixture uses fallback tensor types;
this control does not establish Q5_K kernel execution, selected-model denial,
model quality, rights or production readiness. The technical binary contains
other explicitly qualified synthetic tuples; it is not an empty default build.

The first unit `fdec313-technical-denial-v1` ran the Rust test successfully,
but its original parser rejected native diagnostic lines interleaved before
the Rust harness success marker. The enclosing unit therefore failed and is
not a passing control. Its retained synthetic log SHA-256 is
`5065f3b56ac42e581a630fd3ca6150252a7b0f49f980b6d94f5a572ab08364fb`;
the failed unit's invocation ID was `ee7b9c1366f740fdbf77eba89934fccb`, with
`Result=exit-code`, `ExecMainCode=1`, `ExecMainStatus=1` and empty cgroup.
The original log and unit failure have not been deleted or overwritten.

Candidate `22ba2d1` changed the parser to validate the actual interleaved
format and the exact twelve cache-role markers. It used a separate unit and
new output files; this was a changed candidate, not an unchanged retry. The
archive, script and parser SHA-256 values were respectively
`543f3e72c85201028e35a81fd33e1c85f5c8161be7cf3fd62c238c8b6d5c1468`,
`3b69a3f0a948446e96e7f525c0100f3b5606e085361798c9d7099c124c3c0978`, and
`472e7670e5033234792aadf1a524551c84a07fb097c5a1e8e56019f38993da27`.
The independently reviewed script pins the actual test executable and source
checksum manifests before and after the test, and uses exclusive output paths.
The v2 unit completed successfully with `ExecMainCode=1`, `ExecMainStatus=0`
and empty cgroup. Its invocation ID was `4e94ae5a0dcf4baebe53fdd61bf099eb`;
the random-fixture log and summary SHA-256 values were respectively
`bf85daa16b7c459025ad0cdcb6310fef97253aea25c38a11fea36074d9622101` and
`4b0d6977113d6305c0a3bb0df421de7f9dd41b40ec88e15c5c0d921b75fd313b`.

Future stage admission must explicitly reconcile the retained v1 failure and
bind its recorded unit identity and log; the current preparation controller
correctly refuses an unrecognized failed FDEC-313 unit. The adaptive failure
controls, private build, matched selected-model cases and independent recount
remain outstanding.
