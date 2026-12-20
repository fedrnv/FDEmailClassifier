# Release rollback and Actions artifact cleanup

## Actions artifacts

`cleanup.yml` is an inactive template pending FDEC-050 hosted command-graph
qualification. Its intended installed path is `.github/workflows/cleanup.yml`.
Once the workflow is admitted, an authorized Actions operator can open the
**Clean up old Actions artifacts** workflow on the approved default branch and
select **Run workflow**. The workflow token grants `actions: write`. The job
runs one inline Node script from the Ubuntu 24.04 runner image and uses the
GitHub REST Actions artifact endpoints. It requires no checkout.

The run captures one UTC cutoff and validates the full paginated inventory
before issuing deletes. Creation timestamps strictly before the cutoff are
eligible. The cutoff itself and newer timestamps are retained. GitHub's
successful delete response is HTTP 204. A delete that returns HTTP 404 counts
as already absent. Any listing failure or invalid inventory prevents all
deletes. Other deletion failures stop further requests. Deletions that already
succeeded remain effective. Review the run result and reconcile the cause
before authorizing another run. A new run recomputes the inventory and cutoff.
This workflow only addresses Actions artifacts. Release tags, published
packages, model bytes, and FDUpdate releases follow their own retention and
access policies.

Run the exact inline command against synthetic REST responses with
`node --test docs/release/rollback/cleanup.test.cjs`. The fixture uses no
credentials or network. [GitHub Actions artifacts REST API](https://docs.github.com/en/rest/actions/artifacts)
and [GitHub REST pagination](https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api)
define the API boundary.

## Roll back a published release

1. **Identify and contain.** Obtain explicit authorization for the affected
   product, component, channel and installations. Record the incident, current
   installed version and digest per affected target, failing release identity
   and known-good exact version and digest. An authorized FDUpdate fleet
   operator can pause the affected rollout using the supported control for that
   target. Confirm the paused wave before continuing. For direct GitHub
   downloads, document the affected version in the approved incident channel
   and direct authorized operators to the exact known-good release tag and
   asset. Preserve immutable tags and released bytes.
2. **Verify the recovery candidate.** Resolve the exact OS, architecture,
   ABI, component and channel. For GitHub, retrieve the named asset from its
   immutable release and verify its trusted signature and approved checksum
   before installation. For FDUpdate, check the exact signed manifest and asset
   in the authorized inventory. Confirm both the release and the rollback or
   recovery protection that applies to it. A missing, unavailable,
   cleanup-pending or tombstoned candidate requires a separately authorized
   recovery decision. Check that the selected package and any separately
   released model work with the installed configuration, host, API and data
   format. Verify redistributed bytes against the corresponding license
   approval. Stop on unverifiable signatures, revocation, expired authorization,
   inconsistent inventory or incompatible data. Preserve recovery copies and
   incident evidence.
3. **Use the applicable recovery mechanism.**
   - With a verified, strictly older local previous slot in FDUpdater managed
     mode, run the privileged FDUpdater `rollback` action under the owning
     installation's approved procedure. It selects the previous verified slot.
     For application-managed installations whose host implements
     `ApplicationSelfUpdateHost`, use the host's explicit rollback action
     backed by `rollback_application_update` and `rollback_and_restart`. The
     host owns the prepared state, atomic replacement and restart. A statically
     linked classifier requires recovery of the complete owning application.
   - If the exact older release must come from FDUpdate, use the authorized
     release and fleet operators' established signed rollout path only when
     that installation supports it. Obtain a signed rollback authorization
     for the exact installed version, exact older destination version,
     product/component target, artifact SHA-256 and sequence. Keep the client
     checks for trust, compatibility, channel, expiry, replay, exact
     `from_version` and artifact integrity enabled. A previously signed
     manifest alone is insufficient to authorize a downgrade. Escalate if the
     required release, keys, scoped operation or authorization is unavailable.
   - For an installation managed through direct GitHub downloads, use the
     installation owner's approved replacement procedure with the verified
     exact prior asset. Back up state and confirm recovery compatibility
     before applying it. A GitHub release or tag change does not restore an
     installed copy.
4. **Verify before expanding recovery.** Start with one authorized installation
   per affected target. Confirm service startup, the expected version and
   digest, and a synthetic classification smoke check through the restored
   application. For an FDUpdate-managed assignment, verify that the reported
   outcome references the authorized assignment and target. Record the action,
   actor, exact versions and digests, health and audit references. Stop
   expansion and keep the affected rollout paused if health or identity
   verification fails. Resume or replace the rollout only after the
   authorized operator accepts the recovered state and separately approves
   the next release action.

FDUpdate references pinned to the reviewed revision
[`08eb433`](https://github.com/fedrnv/FDUpdate/tree/08eb43300c7052902f57b722586ba7e564009e9f)
cover [operator scopes](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/docs/server-operator-api.md),
[rollout and exact rollback authorization](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/docs/server-rollouts.md),
[retention and protection](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/docs/release-retention.md),
[client security and trust](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/docs/security-and-trust.md),
[local previous-slot rollback](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/docs/software-integration.md)
and [application-managed rollback](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/docs/application-managed-updates.md).
