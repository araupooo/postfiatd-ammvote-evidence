# Postfiatd AMMVote evidence pack

AMMVote transactor rules at a pinned commit: transaction
format and dual feature gate (featureAMM and
fixUniversalNumber), universal-only flags, default base
fee, ltAMM vote slots (at most eight), preflight
asset-pair and trading-fee bounds (fee at most 1000 =
1%), preclaim pool-exists / pool-non-empty / voter-holds-
LP-tokens checks, apply vote-slot refresh with
zero-holder drops, least-entry replacement rules,
token-weighted trading-fee update with auction-slot
discounted fee, sandbox commit-or-discard, and result
codes.
Evidence: `evidence/2026-12-25-ammvote/` (REPORT.md,
INDEX.md, harness/model.py, scripts/verify-upstream-pin.sh,
unedited logs, MANIFEST.sha256, clean-clone transcript
archived in repo; the clean-clone check also runs in
CI). CI: harness, upstream pin, manifest, tamper
detection, clean clone; separate tamper-abort
expected-failure workflow. `ci-evidence.md` at the
repository root archives the verification evidence for
this pack: harness result and digest, manifest and
tamper checks, and clean-clone evidence.
