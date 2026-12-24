# Postfiatd AMMVote evidence pack

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. [FAKTA] Every source claim below
was read at that commit in a local checkout and cited by
file and line. [ANALISIS] The harness is a synthetic branch
model of those citations; it does not execute postfiatd.
[ESTIMASI] No live-network quantities are estimated.

Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`, misc `src/xrpld/app/misc/`.
AMMVote.cpp/.h and Transactor.cpp/.h are transactor-detail
files unless pathed.

## A1. Transactor, format, flags, feature gate

[FAKTA] `ttAMM_VOTE` is transaction type 38, delegatable,
gated on `featureAMM`, marked `noPriv`, with `sfAsset`,
`sfAsset2`, and `sfTradingFee` all required
(`include/xrpl/protocol/detail/transactions.macro:485-493`).
The class derives from `Transactor`, uses a `Normal`
consequences factory, and declares `checkExtraFeatures`,
`preflight`, `preclaim`, and `doApply` — no
`getFlagsMask` and no `calculateBaseFee` override
(`AMMVote.h:50-70`).
[FAKTA] The gate runs before the transactor's own
preflight: `invokePreflight` returns `temDISABLED` when the
transaction type's feature is not enabled, then when
`checkExtraFeatures` fails, then flag-mask preflight, then
`T::preflight` (`Transactor.h:412-431`).
`AMMVote::checkExtraFeatures` requires `ammEnabled`
(`AMMVote.cpp:30-34`), which is `featureAMM` AND
`fixUniversalNumber` (`src/libxrpl/protocol/AMMCore.cpp:128-132`).
[ANALISIS] AMMVote therefore needs both amendments; the
macro gate alone is not sufficient. `featureAMM` and
`fixUniversalNumber` are declared supported, default-yes
(`include/xrpl/protocol/detail/features.macro:85,90`); that
declaration alone does not establish enablement on any
live network.
[FAKTA] There are no AMMVote-specific flags: with no
`getFlagsMask` override, the base
`Transactor::getFlagsMask` returning `tfUniversalMask`
applies (`Transactor.cpp:303-306`).
[FAKTA] The base fee is likewise the default: the fee
schedule's `base` plus one further `base` per signer
(`Transactor.cpp:330-346`).
[FAKTA] Field numbers: `sfTradingFee` is UINT16 field 5,
`sfDiscountedFee` UINT16 field 6, `sfVoteWeight` UINT32
field 48, `sfAsset` ISSUE field 3, `sfAsset2` ISSUE
field 4, `sfVoteEntry` OBJECT field 25, `sfAuctionSlot`
OBJECT field 26, `sfVoteSlots` ARRAY field 12
(`include/xrpl/protocol/detail/sfields.macro:54-55,116,368-369,401-402,429`).
[FAKTA] Vote constants: at most 8 vote slots
(`VOTE_MAX_SLOTS`), vote weight scaled by 100000, trading
fee threshold 1000 commented 1%, and the auction-slot
discounted fee is the trading fee divided by 10
(`include/xrpl/protocol/AMMCore.h:31,38,44-45`).

## A2. AMM ledger object and vote slots

[FAKTA] The pool object is `ltAMM` (0x0079) with required
`sfAccount`, `sfLPTokenBalance`, `sfAsset`, `sfAsset2`,
`sfOwnerNode`; default `sfTradingFee`; optional
`sfVoteSlots`, `sfAuctionSlot`, `sfPreviousTxnID`,
`sfPreviousTxnLgrSeq`
(`include/xrpl/protocol/detail/ledger_entries.macro:391-402`).
[FAKTA] Its keylet hashes the AMM namespace with the two
issues in sorted (min, max) order, account then currency
for each (`src/libxrpl/protocol/Indexes.cpp:454-464`), so
the pair (A, B) and (B, A) name the same object and the
same vote slots.
[FAKTA] The header documents the design: the `sfVoteSlots`
array keeps up to eight active votes, each entry carrying
the account, its proposed fee, and its vote weight, and
the trading fee is the token-weighted mean of the entry
fees (`AMMVote.h:27-48`). [ANALISIS] One detail in that
comment does not match the code at this commit: the
comment says a full slot array with all holders above the
voter fails the transaction (`AMMVote.h:42-44`), but
`applyVote` only logs that case and still returns success
with the refreshed slots applied (A5). The code, not the
comment, is what the harness models.

## A3. Preflight: asset pair, trading fee

[FAKTA] `preflight` first validates the asset pair with
`invalidAMMAssetPair` and returns its result unchanged on
failure (`AMMVote.cpp:39-44`): identical issues (same
currency AND issuer) return `temBAD_AMM_TOKENS`, a
bad-currency sentinel returns `temBAD_CURRENCY`, and an
XRP issue with a non-zero issuer returns `temBAD_ISSUER`
(`src/libxrpl/protocol/AMMCore.cpp:65-93`). The same
currency from different issuers is a different issue and
passes. No pair constraint is passed, so no
membership-in-pair check is made here.
[FAKTA] `sfTradingFee` above `TRADING_FEE_THRESHOLD`
returns `temBAD_FEE` (`AMMVote.cpp:46-50`); the threshold
is 1000, commented 1%, with 1 = 0.001%
(`include/xrpl/protocol/AMMCore.h:31,96-99`). Fee 0 and
fee 1000 pass; 1001 fails. The pair check runs first, so
an invalid pair with an over-threshold fee returns the
pair result. Otherwise preflight returns `tesSUCCESS`
(`AMMVote.cpp:52`).

## A4. Preclaim: pool exists, pool non-empty, voter is an LP

[FAKTA] Checks run in source order (`AMMVote.cpp:55-76`).
No `ltAMM` object for the pair returns retryable
`terNO_AMM` (`AMMVote.cpp:58-64`; declaration comment at
`include/xrpl/protocol/TER.h:227`). An existing pool whose
`sfLPTokenBalance` is zero returns `tecAMM_EMPTY`
(`AMMVote.cpp:65-66`; code 166 at `TER.h:332`), checked
before the voter's own holdings.
[FAKTA] The voter's LP-token holdings are read with
`ammLPHolds`; zero holdings return
`tecAMM_INVALID_TOKENS` (`AMMVote.cpp:67-73`; code 165 at
`TER.h:331`). `ammLPHolds` reads the LP-token trust line
between voter and pool account: a missing line reads as
zero, and a frozen LP-token line also reads as zero,
otherwise the line balance is returned in account terms
(`src/xrpld/app/misc/detail/AMMUtils.cpp:113-160`).
[ANALISIS] A frozen or absent LP position therefore
cannot vote, and neither can any account against an
empty or nonexistent pool; a positive, unfrozen LP
balance passes preclaim (`AMMVote.cpp:75`).

## A5. Apply: vote-slot refresh, replacement, trading-fee update

[FAKTA] `doApply` works in a `Sandbox` and applies it to
the raw view only when `applyVote` reports true, so the
one failure return discards its writes
(`AMMVote.cpp:232-244`). `applyVote` peeks the `ltAMM`
object in the sandbox; a missing object there is
`{tecINTERNAL, false}` (code 144, `TER.h:310`)
(`AMMVote.cpp:85-88`). [ANALISIS] After a passing
preclaim that path needs the object to vanish between
preclaim and apply; the code still guards it.
[FAKTA] Every existing vote entry is refreshed against
current holdings (`AMMVote.cpp:104-148`): an entry whose
account now holds zero LP tokens is dropped from the
updated array and from the fee sums
(`AMMVote.cpp:109-114`); the voter's own existing entry
takes the voter's current tokens and the new fee
(`AMMVote.cpp:119-123`); each kept entry contributes
`fee * tokens` to a numerator and `tokens` to a
denominator (`AMMVote.cpp:125-126`) and is rewritten with
its account, its fee (stored absent when zero), and
`sfVoteWeight` = tokens * 100000 / pool LP-token balance,
truncated (`AMMVote.cpp:127-134`). The least entry is
tracked deterministically: fewest tokens, then lowest
fee, then lowest account (`AMMVote.cpp:137-146`).
[FAKTA] A voter with no existing entry is appended when
the refreshed array holds fewer than 8 entries — so
zero-holder drops can free a slot in a previously full
array (`AMMVote.cpp:151-174`). When 8 entries remain, the
voter replaces the least entry in place only with
strictly more tokens than it, or equal tokens and a
strictly higher fee; the replaced entry's contribution is
subtracted from the sums first
(`AMMVote.cpp:177-186`). Equal tokens with an equal or
lower fee, or fewer tokens, does not add the voter: the
branch only logs (`AMMVote.cpp:188-194`) and execution
continues to the fee update, returning
`{tesSUCCESS, true}` (`AMMVote.cpp:229`). [ANALISIS] A
vote that cannot displace anyone is therefore not an
error; it still refreshes every slot's weight and
recomputes the fee, and the sandbox is applied.
[FAKTA] The updated array is stored to `sfVoteSlots` and
the trading fee becomes the truncated quotient
numerator / denominator (`AMMVote.cpp:202-205`): a
token-weighted mean of entry fees, with zero-fee entries
counting in the denominator. When that quotient is
non-zero, `sfTradingFee` is set to it and, if an auction
slot is present, `sfDiscountedFee` is set to fee / 10
when that is non-zero and made absent when it is zero
(`AMMVote.cpp:203-215`). When the quotient is zero,
`sfTradingFee` is made absent and any `sfDiscountedFee`
is made absent too (`AMMVote.cpp:216-226`). An assertion
ties `fixInnerObjTemplate` enablement to auction-slot
presence (`AMMVote.cpp:196-199`); without an auction slot
only `sfTradingFee` is updated. The object is then
updated in the sandbox (`AMMVote.cpp:227`).

## A6. Result codes and negative cases

[FAKTA] Malformed-class (preflight): `temDISABLED`
(feature gate), `temINVALID_FLAG` (non-universal flag),
`temBAD_AMM_TOKENS`, `temBAD_CURRENCY`, `temBAD_ISSUER`,
`temBAD_FEE` (A1, A3; declarations at
`TER.h:90,92-93,111,114,129`).
[FAKTA] Claim/apply-class: retryable `terNO_AMM`
(no pool for the pair, `TER.h:227`), `tecAMM_EMPTY`
(166), `tecAMM_INVALID_TOKENS` (165), and `tecINTERNAL`
(144) for a pool missing at apply time
(`TER.h:310,331-332`).
[ANALISIS] Negative-case summary: identical issues, bad
currency, XRP with a non-zero issuer, fee above 1%,
nonexistent pool, empty pool, and a voter with zero,
absent, or frozen LP holdings all fail before any write.
The notable non-failure is a full 8-slot array the voter
cannot displace: success, refreshed slots, recomputed
fee, voter not added (A5). A zero weighted fee is also
not an error; it clears `sfTradingFee` and
`sfDiscountedFee` to absent.

## What this does not prove

- The harness is a synthetic branch model of the cited
  lines; it does not execute postfiatd, trust-line reads,
  freeze checks, `Number` arithmetic, or ledger writes,
  and does not observe a ledger.
- Token amounts are modelled as exact integers; STAmount
  exponent/mantissa limits and `Number` rounding in the
  weight and fee quotients are not computed beyond
  truncation of exact values.
- Amendment enablement (`featureAMM`,
  `fixUniversalNumber`, `fixInnerObjTemplate`) on any
  live network is not established; both gate branches are
  documented from source.
- Delegation permission semantics for a delegatable
  AMMVote are cited at format level only, not modelled.
- AMMCreate/Deposit/Withdraw/Bid/Delete, auction-slot
  bidding against the discounted fee, and invariant
  checkers over AMM state are out of scope.
