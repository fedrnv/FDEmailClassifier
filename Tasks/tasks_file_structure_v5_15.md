# FDTasks File Structure v5.15

Version: 5.15

## Authority and compatibility

This document is the normative cross-repository FDTasks lifecycle. The immutable
v3 envelope and append-only storage format remain valid historical input.
Accepted v4.3, v5.0, v5.1, v5.2, v5.3, v5.4, v5.5, v5.6, v5.7, v5.8, v5.9 v5.10 and v5.11 records also remain valid historical input. This successor
requires no in-place rewrite of accepted records or events. Nonterminal work may
be adopted unchanged when compliant or replaced through the append-only migration
procedure below.
This common lifecycle applies to human and AI development in every adopting
repository. It defines what is delivered, checked, published, reviewed and
cleaned up. Runtime orchestration specifies how a system realizes that contract.
Its scheduling, transitions, task decomposition, retries, model selection,
provider configuration and AI role bindings belong to the orchestrator's own
versioned policy. FDTasks does not designate a runtime or require an
orchestration document in a consuming repository.

## Distinct domain projection records from 5.10

The executable Task, Bug and Correction rules below govern accepted development
planning records and their actor-owned work. A repository may additionally
register a **domain projection record family** in a versioned, hash-bound local
storage successor. Such a family is generated from a separately approved product
authority; its files are not executable lifecycle items merely because one is
named `TASK.md` or stored below `Tasks/items/`. A domain projection has no task
claim, Epic membership, medium atomicity declaration, review gate, closure or
version request under this lifecycle. The product's own accepted domain events,
permissions and revisions govern its state.

The local successor MUST give the family a disjoint stable namespace and schema,
source-of-truth mapping, immutable byte and append-only rules, complete-scope
identity, validation and failure behavior. It MUST preserve accepted planning
records and unknown/historical files exactly. A matching name, Git author,
timestamp or body text cannot promote a planning record into a domain event or
vice versa. The local storage document and SHA-256 are bound into every existing
claim, dispatch, resume, execute and closure admission snapshot alongside the
common lifecycle and applicable root/path rules. A silent local storage-rule edit
invalidates admission and fails policy identity.

Registration alone does not permit authoring, import, provider writeback or
publication. The product must first accept a versioned protocol/record contract
and install a profile-specific validator/reader that checks complete authority,
scope, revisions, bytes and conflicts. Until then, existing tools reject the
unsupported family; they must not silently skip its files, classify them as
planning tasks, or advertise synchronization compatibility. A consumer adopts
this compatible successor through a local S001 Correction and revalidates queued
work; no accepted record or older rule document is rewritten.

## Repository rules and sufficiency from 5.9

Every adopting repository MUST track a root
[`REPOSITORY_RULES.md`](../REPOSITORY_RULES.md). Start with an empty file.
Maintain its contents locally in that repository. Record only rules specific
to it, such as product invariants, compatibility boundaries, trusted commands
and local verification requirements. Use root and path-level instructions to
point to the applicable sources. Share changes to common rules through a
versioned lifecycle successor.

Before selecting or beginning development, read the common lifecycle, the
root repository rules file even when empty, and applicable root and path
instructions. Bind the exact local rules bytes with the other rule sources
on claim, dispatch, resume and closure. A missing, unreadable or redirected
file blocks admission. A changed file invalidates the prior admission
snapshot and requires revalidation.

Keep auto-loaded agent instructions short enough for the default document
budget along each development path. Link longer rule sources from these entry
files. Each agent must open and read the linked common, repository and
applicable path rules in full before starting development, including when its
host supplies only a prefix. Partial context is insufficient for admission.
Use the existing admission snapshot for source identity.

Local rules may strengthen constraints
within common authority. Pause on an unresolved contradiction before work.

Apply the **principle of sufficiency**. Deliver the complete behavior and
acceptance criteria of the current task using the simplest reliable
implementation that meets its performance and resource requirements. Prefer
existing mechanisms when they meet the task boundary. Preserve correctness,
security and compatibility. Avoid unrequested features, speculative abstraction
and infrastructure, unrelated refactoring, and checks that do not verify the
accepted behavior or a directly affected boundary. When evidence establishes
a necessary additional outcome, use the existing scope change or separate
task process before implementing it.

Lifecycle changes are recorded in
[`LIFECYCLE_VERSION_HISTORY.md`](LIFECYCLE_VERSION_HISTORY.md).

## Trusted task-record chronology from 5.8

FDT-125 adds timestamp enforcement for canonical TASK.md/EPIC.md definitions
and their append-only events/evidence. This does not change record envelopes,
review authority, accepted content, server event ordering or version assignment.
The separate review and version-ledger schemas retain their existing contracts.
Accepted timestamp-free `fdtasks-item/v1` definitions identified by the existing
immutable legacy inventory retain their original envelope. Never invent creation
instants or use that exception for a new identity. Accepted Git bytes remain
protected; a standalone fixture cannot prove historical publication identity.

A record's `created_at` MUST be a real calendar instant in canonical UTC seconds
(`YYYY-MM-DDTHH:mm:ssZ`). Capture one trusted UTC clock per invocation. General
records MUST NOT exceed that instant by more than 120 seconds. Consuming repositories
may impose stricter checks; the existing no-future readiness condition remains.
A record cannot supply its own validator clock, tolerance or exemption. Explicit
clock injection belongs only to the trusted caller/operator or deterministic test
harness; repository/task/request fields never select the clock. Do not set a
clock from the newest record merely to make validation pass.

A definition MUST NOT precede its declared parent Epic. An event/evidence record
MUST NOT precede its own immutable definition. Before publication, a new event,
including a claim, membership or closure, MUST NOT precede the latest accepted
same-stream definition/event in the current published base. Equality is allowed
at second resolution. Future-clock tolerance does not permit reversed parent or
base chronology. Refresh the authoritative base and reconcile competing claims;
timestamps do not replace revision or ownership checks.

Task-file validation, all equivalent admission paths and local version publication
share this chronology check and one invocation clock. Admission of selected work
checks its task/dependency streams and parent definitions. Publication checks the
complete canonical catalog against the accepted local Git HEAD, after refreshing
main as already required. An actual unborn Git repository has no prior chain;
a standalone non-Git admission/allocator fixture cannot prove publication-chain
acceptance. Production publication still requires its clean actual Git checkout.
No new hosted test, polling, sleep, approval or per-command event is required.

Accepted definitions/events/evidence MUST NOT be edited, removed or backdated to
repair chronology. Their exact accepted bytes remain protected. A historical
future record is not made timely by an explanation: retain it, optionally append
a chronology note describing the mistake, and wait until trusted UTC reaches its
timestamp before admitting a successor. New successors must respect the accepted
base, even if the old timestamp was mistaken. Historical already accepted base
relationships are not reconstructed into a different order; no accepted record
is silently rewritten or discarded. Current 5.7 adoption records remain immutable.
A malformed or inconsistent accepted record requires an explicit append-only
recovery decision, not an automatic repair or blanket validation bypass.

Tests inject UTC and use isolated real Git publication fixtures. Cover valid skew,
excessive future dates, invalid calendar/clock, missing timestamps, reversed
parent/base chains, equal instants, unchanged accepted bytes and a delayed valid
successor. A passing clock check does not confer task/owner authority, independent
review, production permission or permission to retry a stopped tool operation.

## Work hierarchy

### Typed Epic identities from 5.3

New development Epics use `<PROJECT>-EPIC-D001`, `D002`, and successive
three-digit development numbers. The `D` category is explicit so a development
sequence cannot collide with a reserved special Epic. New special Epics use a
category letter and three-digit number: `<PROJECT>-EPIC-S001` is the permanent
repository task/development/process/orchestration rule Correction container;
`<PROJECT>-EPIC-S002` is the permanent isolated small bug, correction and
maintenance container. The prefix category is intentionally extensible; a new
category or special number requires a later normative successor before use.
Allocation is per project and category; take the first unused `D` number, never
reuse an identity, and validate the exact `PROJECT-EPIC-[DS][0-9]{3}` shape and
the category's defined semantics. A typed identifier does not by itself authorize
a new special category. `D000` is invalid; after `D999`, publish a successor
before extending the width.

Numeric development Epic identities accepted before 5.3, including
`<PROJECT>-EPIC-001` and `002`, remain valid immutable historical containers.
They may continue receiving necessary members and append-only events for their
accepted development objective, including correction findings and gate/review
work. After all members pass the historical lifecycle gate and independent
review, each may close once with its normal Epic closure event and version
request. Closure ends membership; do not reopen it. No new numeric Epic identity
may be created after adoption. The exception applies only to development Epic
identities listed in the consuming repository's accepted pre-5.3 inventory.

The reserved numeric `<PROJECT>-EPIC-990` and `999` remain valid, permanently
open historical containers. Their accepted members may finish under their
accepted parent and receive the normal first item-closure request, but 990/999
receive no new members, Epic closure event or Epic version request after adoption.
Do not rename an Epic, edit an accepted task's `epic_id`, duplicate a task, or
silently move membership to a typed Epic. All newly created development Epic
identities use D001 onward. New process Corrections go to S001, and new isolated
maintenance items go to S002. Bugs within an open development Epic, typed or
accepted numeric, stay with that Epic when needed for its accepted objective.

S001 and S002 remain Active permanently, are excluded from the one-active-
development-Epic allowance, and never receive a development integration gate,
independent Epic review mandate, Epic closure event or `epic_closed` version
request. Their member tasks retain focused verification and one item version
request on first verified closure. An explicit S002 task may request broader
testing or independent review for its bounded candidate.

Consuming repositories adopt 5.3 through an explicit local Correction: inventory
accepted numeric Epics, task parents, memberships and pending closure requests;
preserve their bytes and record the policy baseline; create immutable S001 and
S002 records if absent; change authoring templates, allocator and admission
validators together; publish the local adoption event and rule-source identity;
then route new process and isolated maintenance items to typed special Epics and
allocate all new development Epic identities in the D series. The inventoried
open numeric development Epics may continue necessary members/events and close
under their historical lifecycle. Revalidate queued work under the new rules.
If accepted nonterminal work needs splitting, publish and link all new records
before an append-only supersession event. Never reparent existing tasks or
synthesize membership solely to populate the new Epics. Pending closure of an
inventoried numeric development Epic remains valid through adoption when its
gate/review and first-closure identity are verified.
Rollback of an incomplete adoption removes only unaccepted candidate files;
an accepted adoption is changed by a later explicit successor, never by editing
history.

- A **development Epic** is a non-executable workstream containing a related
  series of tasks delivering one integrated outcome; this does not require a Git
  branch. Bugs belonging to development within an open typed or inventoried
  numeric development Epic are added to that Epic when necessary to finish its
  accepted objective.
- **`<PROJECT>-EPIC-S002`** is the reserved, permanently open maintenance container
  for isolated bugs and minor improvements outside a related development series.
- **`<PROJECT>-EPIC-S001`** is the reserved, permanently open process-improvement
  container for rule, task-lifecycle, development-process and orchestration-process
  defects or improvements. It is distinct from product maintenance in EPIC-S002.
- An executable **Task**, **Bug** or **Correction** is medium-sized: one
  independently verifiable outcome that an authorized executor can complete
  without inventing product, architecture or acceptance decisions.
- Every executable item has exactly one `epic_id` and `size: medium`.
- Oversized accepted items are superseded through append-only events and replaced
  by an ordered series of medium items. Accepted records are never rewritten.
- A ready item is the smallest independently implementable, reviewable and
  verifiable complete result. The medium label never justifies multiple
  independently acceptable outcomes. Default to exactly one cohesive packet.
  Two or three packets are allowed only when accepting or publishing them
  independently would leave unsafe or incomplete behavior; record one short
  inseparability reason in the existing TASK/readiness brief. Split independent
  outcomes before creation acceptance, publication and dispatch.
- At most one development Epic is active unless the owner explicitly authorizes
  another scheduling policy. EPIC-S001 and EPIC-S002 are excluded from this limit; their tasks may
  run while a development Epic is active, subject to task dependencies.

## Shared-Epic development and published task claims from 5.7

Several human or AI developers may work concurrently on different tasks of the
same development Epic. An Epic is not an exclusive developer assignment: there
is no one-developer/one-Epic restriction in either direction. Exclusive current
ownership applies to an executable task. One `epic_id` per task, per-executor
primary-task limits, dependency order and final Epic gate/review still apply.
The separate project active-Epic scheduling policy does not limit the number of
developers in an active Epic. A coordinating agent's continuing Epic objective
does not exclude other authorized contributors.

Use this ordered workflow for both human and AI development:

1. **Refresh before selection.** Fetch the authoritative GitHub branch and
   refresh the project/task projection from its accepted records. Reconcile
   local changes without discarding another actor's work. Read the selected
   task's current status, dependencies and complete applicable rules at that
   exact published base. Only a dependency-ready `Planned` task may receive a
   new development claim. Do not claim another actor's `In Progress` task.
2. **Publish the claim before implementation.** Append an existing
   `status-changed` event from `Planned` to `In Progress`, identifying the actual
   stable task owner and the exact published base/task revision. Commit the
   claim and immediately push it to the authoritative branch with normal
   fast-forward/expected-revision protection. Begin implementation only after
   successful publication is confirmed. A local event, commit, pending push or
   unknown publication outcome is not ownership. Repositories with another
   canonical label, such as `Running`, document that equivalent mapping at
   adoption; this rule does not rename their statuses or event schemas.
3. **Resolve a competing claim.** A rejected push never authorizes work. Fetch
   and reconstruct the current task first. If another actor already published
   its claim, preserve the rejected local attempt as evidence, abandon that
   claim and select another dependency-ready `Planned` task, including one in
   the same Epic. Never rebase, merge or replay the stale claim over the winner;
   never force-push, reset the winner's status or steal its ownership. If only
   unrelated remote changes occurred, construct a fresh claim bound to the new
   published base after revalidation. For an unknown push outcome, reconcile
   the exact event/commit identity before retrying or selecting other work.
4. **Publish every commit immediately.** Perform the selected focused checks
   and make coherent commits under the claimed task. Immediately push each
   commit after creating it; do not accumulate local commits until task or turn
   completion. Resolve a failed or uncertain publication before making another
   commit or starting another task. On an ordinary source push rejection,
   reconcile the remote and revalidate the task owner, scope and affected
   checks before republishing; the prohibition on replaying a lost claim still
   applies. This is a publication boundary, not a test rerun trigger when exact
   functional inputs are unchanged.
5. **Publish verified closure, then select again.** Satisfy the accepted ACs
   and selected verification before appending `Done` and closure evidence.
   Commit and immediately push that verified result. Refresh the project from
   the published records, then choose the next dependency-ready `Planned` task
   and immediately publish its own claim before implementation. Local Done is
   not published closure. Preserve mandatory Epic acceptance and independent
   review for the integrated tested candidate.

A developer may resume its own current published `In Progress` claim after
revalidating task, dependency and rule sources; resumption does not create a new
Planned claim. Existing accepted ownership remains valid on adoption. A status
whose owner is unresolved cannot be treated as free; reconcile or record an
authorized explicit ownership transition before execution. No automatic lease,
expiry, silent takeover, per-command event or additional approval is introduced.
Claim and closure publication are material concurrency handoffs within the
existing proportional-delivery envelope.

Normal fast-forward publication serializes competing writers only when losers
follow this refresh-and-reselect protocol. Distinct event filenames can otherwise
merge two invalid claims; append-only storage alone does not provide exclusivity.
These are development rules, not a claim that every product scheduler already
implements remote claim enforcement. Consuming repositories adopt 5.7 through a
separate S001 Correction with exact policy/source hashes, status mapping,
compatibility and focused validation of their actual supported entry points.

## Permanent process Epic S001 and rule corrections

Each project creates one immutable `<PROJECT>-EPIC-S001` record and adds members by
append-only events. EPIC-S001 remains open permanently, never receives a development
gate, independent Epic review, Epic closure event or `epic_closed` version request,
and never consumes the one-active-development-Epic allowance. Its medium items
receive ordinary focused verification and one item version request on first
verified closure. EPIC-S002 remains exclusively for product maintenance.

Route only defects and improvements in normative rules, task lifecycle,
development process or orchestration process to EPIC-S001. Every discovered
material normative rule defect or improvement is its own medium Correction,
even when discovered during another task. Never edit a normative rule silently
inside another task's implementation or evidence. A Correction identifies the
affected rule layer and document, current and proposed successor versions,
concrete defect evidence, expected reliability, performance or correctness
effect, migration and compatibility plan, focused validator or test, and the
lifecycle history entry. A rule change remains a proposal until the Correction
is accepted. Product defects continue to follow development-Epic or EPIC-S002
routing.

A normative policy change publishes a new immutable successor document and
increments the lifecycle version: a compatible extension uses a minor increment;
an incompatible change uses a major increment with the lower component reset.
Update `LIFECYCLE_VERSION_HISTORY.md` in the same candidate. The current-policy
identity binds the successor version, exact document content, governing
Correction and history entry. Validators reject an altered current normative
document unless a new successor version, separate Correction and history entry
are supplied. Historical documents and accepted records stay byte-stable.
Consuming repositories adopt a successor through their own explicit task,
readiness and compatibility procedure; publication here does not mutate them.

An EPIC-S001 item may interrupt the current development Epic only when evidence
demonstrates a blocking defect, a correctness or safety defect, or repeated
material execution cost. A speculative improvement enters the normal queue.
Before interruption, durably checkpoint the exact development Epic and task,
accepted state, evidence hashes, next action, resources and authority. Bound the
process Correction and its verification. After it settles, the interrupted
work remains in the objective and eligible for continuation on revalidated
readiness. Preserve the checkpoint until the task resumes or the owner
changes scope. The orchestrator owns interruption scheduling and transitions.

## Admission and rule-source closure

Every production entry point that may claim, dispatch, resume, execute or close
the same item uses the same admission decision. Admission resolves the root and
all applicable path-scoped `AGENTS.md` plus root and applicable
`DEVELOPMENT.md` files for the selected paths, and fails closed when any
required source is missing or unreadable. It records the source and policy
identity, task and dependency revisions, Epic status, and ready matrix. A
task, dependency, source or governing-rule change invalidates that readiness.
Queued work revalidates at dispatch and again after any dependency or source
change; a prior ready decision is never a permanent authorization. A missing
rule-source closure, stale revision or changed rule version blocks admission
until a fresh readiness decision is recorded. Tests must exercise actual
production entry points and every equivalent bypass path, including queued
resume and direct closure, against the same gate.

## Permanent maintenance Epic S002

Each project may create one `<PROJECT>-EPIC-S002` with a normal immutable EPIC.md
and append-only records. It remains open permanently and is never marked Done
merely because all its current tasks are Done. It is not a development milestone.
Do not generate an Epic closure event or `epic_closed` version request for it.

Route work as follows:

- A bug belonging to development within an open development Epic is added to that
  Epic and participates in its full-test and review closure cycle.
- If the related development Epic is already closed, create the bug in EPIC-S002
  and link the original Epic for traceability. Do not reopen the closed Epic
  because of that later bug.
- Isolated minor improvements, bugs without a clear development-Epic relationship,
  and bugs unrelated to an open development Epic belong to EPIC-S002.

All these items retain the ordinary medium-item contract, one `epic_id`,
acceptance criteria and immutable verification evidence. Do not move an ongoing
development series or detach existing open-Epic members into EPIC-S002 merely to
avoid its gates. Amend accepted classification only through append-only events.

Closing an ordinary EPIC-S002 item requires focused testing of its diff and direct
testing of any interface, data, compatibility or security boundary changed by the
candidate. Item closure requires no full project testing. The accepted objective
still requires its independent completion review. The author's normal inspection
does not satisfy that review.

EPIC-S002 has no automatically required full-gate or review task. To run full
testing or a separate broader review, create an explicit verification Task inside
EPIC-S002. One task may request both: run the full gate first, then independently
review the same frozen candidate. Define source scope, commands, acceptance
criteria and evidence in that task. It depends on the selected work, not every
historical or future task in EPIC-S002. No blanket risk rule automatically starts
full testing or review for maintenance items; if impact cannot be bounded, record
the uncertainty and create the explicit task before running those broader checks.

Review rounds use the existing Epic review path with `epic_id: <PROJECT>-EPIC-S002`
and the explicit verification task as `review_task_id`. An Accepted result closes
only that verification task, never EPIC-S002. Findings become maintenance
corrections or members of the relevant development Epic. Repeat requested broad
checks and review through the explicit verification task if its candidate changes;
an unrelated new EPIC-S002 item does not reopen previous verification tasks.

Ordinary maintenance and verification tasks create the normal one-time item
version requests on first verified closure. ITEM increments; EPIC does not.
The full-test and independent-review requirements below remain mandatory for
development Epics; the explicit EPIC-S002 exception takes precedence.

## Atomic task admission from 5.6

Author the smallest independently implementable, reviewable and verifiable
complete result. Do not conceal multiple independently acceptable outcomes
behind vague goal wording or a medium label. Split independently deliverable
product behavior, infrastructure, final acceptance, distinct contracts or
recovery ownership before creation acceptance, publication or dispatch. A shared
producer and its direct consumers plus necessary negative/compatibility checks
may remain one atomic result when they implement one contract.

Default to exactly ONE cohesive implementation packet. Allow at most two or
three only when independently accepting or publishing those packets would leave
unsafe or incomplete behavior. Record ONE short inseparability reason in the
existing TASK or accepted readiness; convenience, shared files, or a common Epic
alone are not reasons. Keep edits, tests and microsteps on the internal checklist.
Do not impose arbitrary LOC/file/day limits or create tiny tasks per edit/test.
Reuse the existing brief and AC matrix: size review adds no approval, task event,
provider call or automatic reviewer per step. Existing authorization and review
requirements remain unchanged.

The generic authoring and admission paths require an `atomicity` mapping in the
TASK front matter (or, for legacy future dispatch, current accepted readiness):

- `outcomes`: exactly one nonempty description of the complete acceptable result;
- `packets`: one to three nonempty descriptions, default one;
- `independent_acceptance: false`: the author/reviewer declares no independently
  acceptable outcomes are bundled;
- `boundary_reason`: one nonempty short explanation of the cohesive boundary;
- `inseparability_reason`: one nonempty short explanation, required for two or
  three packets, of the unsafe/incomplete intermediate behavior.

These declarations are required evidence, not a semantic proof. Counters alone
cannot establish atomicity; the existing author/reviewer must compare the goal,
paths, contracts, failure/recovery ownership and AC matrix. A misleading single
string does not make independent outcomes atomic. Missing, malformed or declared
independent evidence is rejected by shared generic validation before new task
acceptance/publication and by all equivalent admission actions.

Compatibility: accepted 5.5 and older TASKs/events/evidence remain byte-stable
and readable. The hash-bound accepted-task inventory identifies legacy records;
new records require evidence immediately, including the governing Correction.
Legacy future admission requires an append-only `readiness-accepted` event with
`policy_sha256`, `task_sha256` and `atomicity` for the current policy and exact
TASK bytes, plus the existing brief/AC matrix. Do not rewrite old TASKs. Changed
policy/task/dependencies/rules invalidate queued readiness as before. A later
scope/dependency/readiness change requires renewed accepted readiness. Admission
may validate the existing matrix in that event for a legacy TASK that lacks it.
The readiness declaration does not itself authorize scope expansion or rewrite
accepted dependencies; ambiguous changed dependencies still stop for resolution.

Adopt 5.6 in each consuming repository through its own S001 Correction, recording
the upstream document hash, governing Correction and source commit. Inventory
accepted tasks before enforcement; update authoring and equivalent admission
paths together, then revalidate queued work. Noncompliant accepted work uses the
existing replacement-first append-only supersession procedure. Product-specific
orchestration of an oversize discovery is a separate consuming-layer concern;
this generic contract does not define provider routing or runtime scheduling.

## Required medium-item contract

A ready medium item freezes one observable objective, source baseline, inputs,
dependencies, bounded allowed paths, exclusions/non-goals, security and
compatibility boundaries, failure/recovery behaviour, one cohesive implementation
packet (two or three only with the inseparability reason below), risk and impact assessment, observable acceptance
criteria, local verification identities and cleanup.

Acceptance criteria use stable IDs (`AC-01`, `AC-02`, ...). A readiness matrix maps
each criterion to the scenario, test level, exact trusted command or manual steps,
fixture/environment, expected result and tolerance. Existing immutable tasks that
lack this information receive an append-only readiness event before dispatch.

Keep the execution brief compact. Reference standing repository policy, schemas
and architecture by stable path/version instead of copying them into every task.
Include only facts needed to implement or accept this outcome. Raw discovery logs,
conversation history, alternative designs already rejected and unrelated project
background belong in evidence or linked decisions, not in the executor brief.

An executor may keep a checklist inside a task. A separately accepted result
with its own verification or ownership boundary is a separate task. An
orchestrator may choose how to decompose the accepted outcome and schedule that
work within these lifecycle constraints.

## Proportional development control

The objective of the lifecycle is verified completed work. Control, review and
evidence must be proportional to the risk and must not consume more of the normal
development cycle than implementation and validation. Append-only history protects
material project state; it does not require a Git event, approval or commit for
every internal command, model turn, preflight observation or test phase.

An accepted ready item, together with the repository's standing authorization,
creates one task-scoped execution envelope. Within that envelope an agent may
inspect the repository, edit the accepted file scope, run declared focused and
impact-selected checks, diagnose and correct in-scope failures, clean proven-owned
disposable artifacts, record evidence, and commit or publish under repository
policy without intermediate approval cycles. Fresh authorization is required only
when scope or architecture changes materially, an action is destructive or
privilege-expanding, an external/production/account/billing effect is introduced,
credentials or authority are missing, or a policy explicitly defines a one-shot
boundary.

Use this control granularity:

- Keep one primary closure target per workspace or agent. Plan its bounded
  implementation and checks together without opening control-only work
  items. Parallel work requires isolated ownership, a resource budget and a stated
  integration order.
- Create immutable events for material scope or architecture decisions, status
  transitions, externally relevant failures or blockers, verification outcomes and
  closure. Keep routine reads, command invocations, provider turns, preflight data,
  hashes and resource samples in the bounded local journal/CAS/ledger and summarize
  them in the next material event.
- The default publication unit combines implementation, tests and its task record
  in one coherent commit. A separate result/closure commit is appropriate when the
  result can exist only after testing a published candidate. Additional
  control-only commits require a hard concurrency handoff, a durable blocker, or
  authorization that must precede an irreversible external effect.
- Run focused checks during implementation. Once the candidate is stable, run its
  declared diff-local set once. Correct a candidate-caused failure and rerun the
  failed and directly affected checks; do not repeat unchanged accepted checks.
  Reuse a content-addressed
  PASS when source, policy, toolchain, command, environment and inputs are identical.
  Evidence formatting, projection or publication repair alone does not invalidate
  technical evidence.
- Store detailed streams, manifests, provider material and resource samples in the
  bounded local evidence store. Git records compact hash-bound summaries, exact
  commands and outcomes needed for audit and portability. Preserve generated
  evidence through the protected development archive defined below.
- Use the existing clean workspace before creating another. The default limit is
  two active worktrees per repository: one implementation workspace and one
  independent verification workspace. More require an explicit parallel-work plan,
  ownership boundaries, resource limits and cleanup. Reuse safe content-addressed
  build caches and remove a stale owned worktree only after proving it contains no
  unique changes.

Before widening a gate or adding a control step, state the risk it mitigates and
why an existing check cannot cover it. If process-only work repeatedly dominates a
cycle or prevents a medium item from closing, batch or remove redundant controls
and create one bounded process correction. This rule never weakens security,
required independent review, immutable material history or explicit authorization
for external effects.

## Development objective, task context and completion

Accept one explicit objective before work begins. It can name a task, an ordered
or dependency-constrained group of tasks, or one or more Epics. Freeze its
scope, dependencies, completion condition and authority. The objective owner
coordinates the entire accepted scope, including any required final review and
cleanup. Complete dependency-ready work within that scope without asking for
another instruction simply because one task finished. Work outside the accepted
scope requires a separate instruction or a recorded scope amendment.

## Continuous development and startup

The accepted specification and its task list define the stopping boundary.
Finishing a task, publishing a commit, ending a turn, or approaching its
context limit is a handoff while work remains. Stop only when the complete
objective is settled, the owner explicitly pauses or cancels it, or a
documented external blocker prevents every remaining authorized path.
Record the blocker and exact condition for continuation. An ordinary failure
with an authorized recovery path is work to resolve within the objective.

Before AI development starts, establish a persistent objective using
Codex Goal or an equivalent continuation mechanism. Verify it can start a
fresh task turn automatically after the previous task is verified and
published and its successor is dependency-ready. Keep the approved scope
and current handoff durable. The mechanism must preserve task context
isolation and allow owner pause or cancellation. The consuming orchestrator
owns dispatch and recovery.

Start development in a session with administrator rights on the authorized
development host. Before starting the objective, the owner or host administrator
must grant those rights, and the developer must verify that the session actually
has them. If the rights are missing, record the missing host permission as
a startup blocker. This concerns the developer session. Individual task effects
and child executor permissions still require their own applicable authorization.

Each task gets a fresh task context. A human starts a separate work session for
that task, and an AI executor starts a separate turn with no conversation
history from earlier tasks. A resumed task may reuse its own authorized
checkpoint. Earlier tasks contribute only the published source, applicable
rules, verified prerequisites, and explicitly referenced durable task records
or evidence. The objective handoff contains the task identity, accepted state,
evidence references and hashes, the exact next action, and resource and
authority status. This requirement constrains what context may carry forward.
Creating turns, dispatching work and implementing transitions are runtime
orchestration concerns.

Per task, implement the accepted scope, run the focused local checks and
directly affected boundary checks, record the result and publish each verified
task to GitHub under the repository's publication rules. A failed, incomplete
or uncertain result remains identified as such. Item publication preserves the
task boundary and lets the next task consume the published result. It does not
replace the independent review required to finish the complete objective.

After the requested scope has been delivered and published, obtain independent
review of the complete result and its evidence. A reviewer must be independent
of implementation and disclose the independence boundary. The separate
development-Epic gate and review tasks satisfy this requirement for their
scope. For a single task or group outside that topology, record a bounded
independent objective review on the exact published result. This does not add
a second review when a qualifying review already covers that result or an Epic
review task to a permanent Epic. Resolve blocking findings and obtain an
updated verdict on the affected candidate. After acceptance, remove obsolete
owned builds, disposable workspaces and artifacts within authorized scope.
Preserve evidence through the protected archive. Keep locally only the
artifacts needed by remaining work in the accepted objective. Record cleanup
and report completion only when the entire objective, review and cleanup are settled.

Stop work only when the entire objective is complete, the owner explicitly
pauses or cancels it, or a concrete external blocker prevents all remaining authorized
progress. A blocker may include missing required input or authority, an
unavailable dependency, a policy conflict, exhausted bounded recovery, or an
uncertain external effect. Record the blocker, remaining work and exact
condition for continuation. Continue other authorized work in scope through an
unblocked path when possible.

## Development checkout, Local workspace and protected archive

### Provision and refresh source at startup

At startup and before beginning the next task, identify the approved repository,
target branch or pinned revision, and project workspace. Verify the configured
remote and obtain its current published revision before using local source.
Clone an existing approved remote into the missing checkout, or initialize a
new repository in the project workspace when creating one is authorized and
there is no remote history. Bind the new repository to its approved remote
before publication.

Update a behind, clean checkout by fast-forward when the target is the current
branch. Use the approved exact revision for frozen work. Preserve local-only
commits, edits, concurrent ownership and active or retained candidates.
Divergence, local changes that prevent a safe update, or an unreachable
authority require reconciliation before using that checkout. Refreshing a
baseline grants no reset, force push, or replacement of a retained candidate.

### Keep generated files under Local

Create the root `Local/` directory in the project workspace and verify its
root-anchored ignore rule before writing generated development files. Verify
that Git tracks no paths below it and reject attempts to stage its contents,
including forced additions. If existing tracked contents conflict, preserve
them and reconcile the layout through an authorized change.

Store build outputs, test execution data, logs, raw evidence, scratch files
and caches under `Local/` in directories owned by the task, run or objective.
Configure tool scratch, cache and output paths accordingly. Development
agents may write project files only within the approved workspace. Enforce
the resolved path boundary for reads and writes that can redirect output,
including links and junctions. Existing installed tools and the authorized
local credential store remain available through their host interfaces.

Write intended deliverables to their normal tracked repository paths.
Deliverables include product source, reusable test source, and canonical
task records and compact audit summaries required for publication. Place
tool-generated output and other working files in `Local/`. Store archives,
credential material and raw evidence outside the Git staging and commit set.

### Archive required artifacts and prune completed work

At objective startup resolve an owner-approved private cloud folder with
project-scoped access. Reuse an existing authorized connection. When it or
the folder parameters are missing, ask the owner for the destination and a
secure sign-in flow. Store credentials in a local secure credential store
and keep only a reference in configuration. Keep secrets out of chat, Git,
task evidence and uploaded artifacts. Check access before relying on the
archive. A required unavailable archive remains a prerequisite to the work
that needs it and to closing or pruning the affected task.

Resolve the project archive to an approved private folder whose name exactly
matches the registered project name. If the owner designates a parent archive
root, resolve a direct child with that name. Create the child only when folder
creation is already authorized. If the approved destination is already the
named project folder, use it directly without adding a nested duplicate.
Treat the project name as one valid folder segment and bind the resolved
folder to the originating project. Do not reuse another project's folder or
substitute another name when resolution is invalid, ambiguous, or outside the
approved scope. Hold the affected archive and retain required local copies
until an authorized valid destination is available. If a project is renamed,
resolve and verify its approved new destination before the next upload. The
rename does not authorize moving or deleting existing archives.

After each task, identify the approved artifacts required by later work,
review or recovery. Upload them over authenticated encrypted transport to
the protected project-named folder. Use a project, task and source identity in
the archive manifest. Record the destination reference, relative paths,
sizes and content hashes. Verify remote availability and integrity before
declaring the archive complete. Preserve an existing verified object on
retry or conflict. Upload only permitted data to the approved destination.

After verified upload, remove owned local artifacts no longer needed by
the current task series or Epic. Keep its active inputs, retained candidates,
unresolved evidence, and any local copy whose required upload is unverified.
Delete reproducible artifacts that need no retention within the same owned
cleanup boundary. Validate the resolved paths and ownership before pruning
and leave the Git checkout and unrelated files outside that operation.
Reconcile partial uploads or failed cleanup and preserve required files.
Repeat this check at objective closure so the local working set serves
current work and the protected archive supports future development.

## Verification levels

1. **Changed code:** run focused local checks as needed during implementation.
2. **Medium item:** before its source commit, run short focused checks for the changed behavior and direct tests
   for every interface, persistence, compatibility or security boundary changed
   by the diff; review the actual diff, clean owned disposable artifacts and
   record exact evidence. Do not automatically add dependent, invariant,
   canonical or whole-project suites.
3. **Development Epic gate:** once all implementation/correction items are ready
   for Epic closure, run one targeted local integration gate on a frozen candidate.
   Cover the areas
   changed by the Epic and their direct interaction boundary. Do not expand the
   gate to unrelated project areas merely because a canonical suite exists.
4. **Development Epic review:** after a successful current gate, perform an independent
   Level-0 review through a separate medium review task and immutable review
   request/result artifacts.
5. **Release:** run release build, signing, install/update/rollback acceptance and
   publication checks under separate authorization.

Test selection follows behavioural impact, not filenames alone. A changed shared
API, schema, workflow, persistence or security boundary requires its direct
contract/negative tests. It does not automatically select every dependent caller.
If impact cannot be bounded, the item is not ready: split it or create a separate
explicit verification task rather than using a project-wide suite as discovery.
EPIC-S001 and EPIC-S002 items follow the same local rule.
Functional failures are never retried unchanged. A project may permit one
host-controlled infrastructure retry after cleanup; PASS after FAIL is FLAKY and
does not by itself accept the candidate.

Evidence identifies the source SHA, policy SHA, commands/manual scenarios,
environment, fixtures/seeds, outcomes including fail/skip/timeout, limitations,
reviewer and cleanup. Textual model claims and unavailable checks are not passing
evidence. UI changes require interaction tests and inspected visual evidence on
the supported sizes, DPI/themes and packaged/native targets.

### Local verification and hosted workflow boundary

Task acceptance and Epic-gate tests run in the owning local development or
verification turn before the applicable source or closure commit. A medium item
uses its declared short diff-focused checks and direct changed-boundary tests;
the development Epic runs its targeted changed-area and direct-interaction gate
once on the closure candidate. Candidate-caused changes invalidate only affected
evidence. Record exact commands, results and source/policy identities in the
immutable closure evidence. Committed evidence is consumed, not regenerated, by
hosted publication.

GitHub Actions and other hosted CI workflows may compile, build, package and
publish artifacts. They may perform only narrow deterministic input/schema
checks necessary to safely carry out that build or publication and narrow
integrity checks of the resulting package. Such checks must not exercise task
acceptance, product behaviour or an Epic gate. Hosted workflows must not run
focused task tests, integration or project-wide test suites, load/soak tests,
refactoring verification, or an automatic broad quality gate. This applies to
every manually dispatched hosted workflow, including release and deployment.
Separate tasks may authorize broader tests locally; they do not grant a hosted
workflow an implicit test exception. A deliberate exception requires a later
explicit lifecycle successor.

The restriction follows the complete reachable command graph, not just the YAML
step name or first command. A workflow step called `build` violates it if an npm,
Cargo, shell or program wrapper invoked by that step runs a test stage. A package
integrity check is allowed only when it validates artifact structure or metadata
without invoking a product/task test suite. Before publishing a workflow change,
inspect the workflow and every local build/publication entrypoint it invokes,
including nested scripts and task runners; document their reachable stages and
run a local policy check. An opaque, changed or unreviewed wrapper fails closed
until its command graph is inspected. Do not treat a successful hosted build as
task or Epic acceptance evidence.

Consuming repositories adopt 5.5 by an explicit local S001 Correction: inventory
all hosted workflow triggers and transitive entrypoints, remove automatic
triggers and test stages, move version allocation into local closure publication,
add manual artifact cleanup when build artifacts are retained, update local
workflow-policy checks, then revalidate queued work. Preserve accepted 5.4
records and evidence byte-for-byte; no historical rewrite is required.

## Mandatory Epic gate and review tasks

Every newly created development Epic (excluding EPIC-S001 and EPIC-S002) delivers one integrated
behavior area and normally contains no more than six functionality items, exactly
one targeted integration-gate task and one separate independent review task.
Larger outcomes are split into dependency-ordered Epics before dispatch. The gate
depends on the implementation/correction set;
the review depends on the gate. The gate never depends on the review. Membership
is resolved from the Epic specification plus all append-only membership events.

For an already accepted open development Epic that lacks this topology, add the two medium
items and membership/dependency events before closure; do not rewrite its original
records. A historically closed Epic is not rewritten retroactively.

The review task owns immutable rounds under
`Tasks/epics/<epic>/reviews/<review-id>/REQUEST.md` and `RESULT.md`. The reviewer
must be a different person or a fresh independent model session and must disclose
the independence boundary. A request is not approval. Only an `Accepted` result
for the current tested source can close the review task.

Findings become medium correction items in the same Epic. Adding a correction or
changing the candidate immediately reopens a Done gate and any Done review task by
new events. After corrections, repeat the targeted gate and create a new review
round. Keep all prior rounds. Epic closure requires every member Done, the latest
gate passed, the latest review Accepted, all blocking findings resolved and a
separate Epic closure event/evidence.

An Epic normally admits no more than four correction items between clean gate
attempts. A fifth correction freezes new functionality and requires a split or an
explicit owner-authorized exception. Security, data-loss, compatibility or
regulatory corrections may exceed the normal bound by at most two when the event
records why a split would be less safe.

Project-wide regression, load/performance testing, broad security audit and
cross-cutting refactoring are separate explicit Tasks or Epics. Their specifications
name the source candidate, environments, resource budget, affected project areas,
stop conditions and acceptance evidence. They are never hidden prerequisites of
an ordinary item or a targeted Epic gate.

## Adoption and nonterminal-task migration

Adoption never edits an accepted specification. Audit only nonterminal items
against the 5.2 readiness and split rules. Completed, cancelled and already
superseded items remain untouched historical input.

For each audited nonterminal item:

1. If it is compliant, append a readiness/adoption event identifying the 5.2
   policy revision and selected local checks; keep its identity and dependencies.
2. If it is not compliant, prepare every replacement item with a new identity,
   bounded scope, stable acceptance criteria, dependencies and Epic membership.
3. Validate that the replacement graph covers the old accepted outcome without
   gaps or dependency cycles. Publish and link all replacements first. Re-link
   every nonterminal downstream dependency from the old identity to the terminal
   replacement item or items that preserve its prerequisite.
4. Only then append a `superseded` event to the old item naming every replacement
   identity and the reason. Do not execute the old scope and replacement scopes
   concurrently.

Migration is atomic per old item. If any required replacement or link cannot be
accepted, leave the old item nonterminal and record the blocker; a partial set of
replacement drafts does not authorize supersession. Process dependency-ready
items in bounded batches so that failures do not invalidate unrelated migrations.

## Canonical version and allocation

The canonical version is four non-negative integers:
`MAJOR.RELEASE.EPIC.ITEM`.

- `MAJOR`: explicit owner-authorized fundamental transition; lower fields reset.
- `RELEASE`: published release; EPIC and ITEM reset.
- `EPIC`: first verified closure of a development Epic; ITEM resets. The
  permanently open EPIC-S001 and EPIC-S002 never produce this transition.
- `ITEM`: first verified closure of each medium Task, Bug or Correction.

The closing agent never assigns a version or edits allocated state/history. It
adds exactly one immutable `fdtasks-version-request/v1` JSON file on first closure.
Reopening and reclosing the same gate/review/item adds events and evidence but no
second request. The allocator permanently deduplicates both `request_id` and the
closed work-item/Epic identity across version epochs.

The local closure/publication command is the sole automatic allocator. Run it
after verified closure in a clean disposable checkout. It fetches current
`main`, replays and validates the immutable ledger, assigns each pending
request once, writes immutable events, updates `Tasks/version.json`, regenerates
`Tasks/VERSION_HISTORY.md`, commits and fast-forward pushes. On a concurrent
push, retry from newly fetched `main`; never force-push or hand-edit the ledger.
Replaying the same requests is idempotent. The command is started locally by the
authorized closure process and is never triggered by GitHub Actions.

Every hosted repository workflow has exactly one trigger: explicit
`workflow_dispatch`. Push, pull request, schedule, repository dispatch,
workflow chaining and all other automatic triggers are forbidden, including
for version allocation, build, release and cleanup. A manual run is not task
or Epic acceptance evidence. The 5.4 prohibition on reachable hosted test
stages remains in force.

Repositories retaining build artifacts provide a separate manually dispatched
cleanup workflow. It lists all artifact pages before deletion, compares each
valid UTC `created_at` against one cutoff captured at run start, and deletes
only artifacts with `created_at < now - 10 * 24 hours`; artifacts at exactly
ten days or newer remain. An artifact already deleted (HTTP 404) is harmless;
other API errors fail the run. Use the narrow `actions: write` token permission
required for artifact deletion, plus `contents: read` only if source checkout
is needed, without broad repository write access. The
cleanup command runs no task, Epic or project tests.

## Request contract

```json
{
  "schema": "fdtasks-version-request/v1",
  "request_id": "globally-unique-id",
  "type": "task_closed",
  "epic_id": "EPIC-ID",
  "work_item_id": "TASK-ID",
  "summary": "Completed outcome",
  "verification": ["Tasks/items/.../evidence/... or exact durable reference"]
}
```

Allowed types are `task_closed`, `bug_closed`, `correction_closed`,
`epic_closed`, `release_published` and `major_changed`. `major_changed` also
requires the new integer `major` and explicit owner authorization evidence.
Invalid, duplicate, unknown-member or evidence-free requests fail closed.

SemVer surfaces represent the tuple as `MAJOR.RELEASE.EPIC+item.ITEM`; Windows
file versions may use all four integers. Update comparison uses the integer tuple.

## Immutable records

Accepted TASK.md, EPIC.md, ADRs, events, evidence, review request/results and
version requests/events are never edited, moved, renamed or deleted. Current
status is derived from ordered events, not `initial_status`. Mutable aggregate
task lists, Kanban and version history are generated projections, not hand-edited
authority.
