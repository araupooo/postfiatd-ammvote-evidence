# Claim index — AMMVote

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`. AMMVote.cpp/.h and
Transactor.cpp/.h are transactor-detail files unless pathed.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| ttAMM_VOTE=38 delegatable, Asset/Asset2/TradingFee required (A1) | transactions.macro:485-493; tx_format_type38_delegatable_required_fields | format | verified |
| No specific flags, universal mask only (A1) | AMMVote.h:50-70; Transactor.cpp:303-306; flags_universal_only_mask | temINVALID_FLAG | verified |
| featureAMM off (A1) | transactions.macro:487; Transactor.h:412-420; feature_amm_off_disabled | temDISABLED | verified |
| fixUniversalNumber off, checkExtraFeatures (A1) | AMMVote.cpp:30-34; AMMCore.cpp:128-132; fix_universal_number_off_disabled | temDISABLED | verified |
| Both features on reaches pair check (A1) | Transactor.h:422-431; AMMVote.cpp:39-44; both_features_on_reaches_preflight | temBAD_AMM_TOKENS | verified |
| ltAMM fields, vote slots optional (A2) | ledger_entries.macro:391-402; ltamm_object_fields_vote_slots_optional | object | verified |
| Base fee default plus per-signer (A1) | AMMVote.h:50-70; Transactor.cpp:330-346; base_fee_default_plus_signers | base+signers | verified |
| Vote constants 8 / 100000 / 1000 / 10 (A1) | AMMCore.h:31,38,44-45; vote_constants | constants | verified |
| Same issue pair (A3) | AMMVote.cpp:39-44; AMMCore.cpp:85-86; preflight_same_issue_bad_tokens | temBAD_AMM_TOKENS | verified |
| Same currency, different issuer passes (A3) | AMMCore.cpp:80-92; preflight_same_currency_diff_issuer_ok | tesSUCCESS | verified |
| Bad currency sentinel asset1 (A3) | AMMCore.cpp:70-71; preflight_bad_currency_asset1 | temBAD_CURRENCY | verified |
| Bad currency sentinel asset2 (A3) | AMMCore.cpp:70-71,89-90; preflight_bad_currency_asset2 | temBAD_CURRENCY | verified |
| XRP with non-zero issuer (A3) | AMMCore.cpp:72-73; preflight_xrp_nonzero_issuer_bad_issuer | temBAD_ISSUER | verified |
| XRP with zero issuer passes (A3) | AMMCore.cpp:72-73; preflight_xrp_zero_issuer_ok | tesSUCCESS | verified |
| Pair checked before fee (A3) | AMMVote.cpp:39-50; preflight_pair_checked_before_fee | temBAD_AMM_TOKENS | verified |
| Trading fee 1000 = threshold (A3) | AMMCore.h:31; AMMVote.cpp:46-50; preflight_trading_fee_1000_ok | tesSUCCESS | verified |
| Trading fee 1001 (A3) | AMMVote.cpp:46-50; preflight_trading_fee_1001_bad_fee | temBAD_FEE | verified |
| Trading fee 0 (A3) | AMMVote.cpp:46-52; preflight_trading_fee_zero_ok | tesSUCCESS | verified |
| No ltAMM for pair (A4) | AMMVote.cpp:58-64; preclaim_no_amm_ter_no_amm | terNO_AMM | verified |
| Empty pool LP balance zero (A4) | AMMVote.cpp:65-66; preclaim_empty_pool_tec_amm_empty | tecAMM_EMPTY | verified |
| Empty checked before voter holdings (A4) | AMMVote.cpp:65-73; preclaim_empty_checked_before_voter_holds | tecAMM_EMPTY | verified |
| Voter zero LP holdings (A4) | AMMVote.cpp:67-73; preclaim_voter_zero_invalid_tokens | tecAMM_INVALID_TOKENS | verified |
| Voter no LP trust line reads zero (A4) | AMMUtils.cpp:129-136; preclaim_voter_no_line_invalid_tokens | tecAMM_INVALID_TOKENS | verified |
| Voter frozen LP line reads zero (A4) | AMMUtils.cpp:137-143; preclaim_voter_frozen_invalid_tokens | tecAMM_INVALID_TOKENS | verified |
| LP voter passes preclaim (A4) | AMMVote.cpp:75; preclaim_lp_voter_ok | tesSUCCESS | verified |
| Pool missing at apply, sandbox discarded (A5) | AMMVote.cpp:85-88,239-243; apply_missing_amm_internal_no_sandbox | tecINTERNAL | verified |
| Existing voter fee/tokens refreshed (A5) | AMMVote.cpp:119-134; apply_existing_voter_updates_fee_and_weight | updated | verified |
| Zero-holder entry dropped from slots and sums (A5) | AMMVote.cpp:109-114; apply_zero_holder_entry_dropped | dropped | verified |
| New voter appended below 8 slots (A5) | AMMVote.cpp:173-174; apply_new_voter_appended_below_max | appended | verified |
| Zero-holder drop frees a full slot (A5) | AMMVote.cpp:109-114,173-174; apply_zero_drop_frees_full_slot | appended | verified |
| Full slots, more tokens replaces least (A5) | AMMVote.cpp:177-186; apply_full_replace_greater_tokens | replaced | verified |
| Full slots, equal tokens higher fee replaces (A5) | AMMVote.cpp:178-179; apply_full_replace_equal_tokens_higher_fee | replaced | verified |
| Full slots, equal tokens equal fee not added, success (A5) | AMMVote.cpp:188-194,229; apply_full_equal_tokens_equal_fee_not_added_success | tesSUCCESS | verified |
| Full slots, equal tokens lower fee not added (A5) | AMMVote.cpp:178-179,188-194; apply_full_equal_tokens_lower_fee_not_added | not added | verified |
| Full slots, fewer tokens not added, refresh success (A5) | AMMVote.cpp:188-194,202,229; apply_full_smaller_tokens_not_added_refresh_success | tesSUCCESS | verified |
| Least-entry tie broken by lower fee (A5) | AMMVote.cpp:137-146; apply_min_tie_smaller_fee_replaced | replaced | verified |
| Least-entry tie broken by lower account (A5) | AMMVote.cpp:137-146; apply_min_tie_smaller_account_replaced | replaced | verified |
| Trading fee token-weighted mean (A5) | AMMVote.cpp:125-126,164-165,203-205; apply_weighted_fee_by_tokens | 200 | verified |
| Trading fee quotient truncates (A5) | AMMVote.cpp:203; apply_fee_truncates | 100 | verified |
| Zero-fee entry absent, denominator counts (A5) | AMMVote.cpp:128-129,157-158,164-165; apply_zero_fee_entry_absent_denominator_counts | absent | verified |
| All zero fees clear trading and discounted fee (A5) | AMMVote.cpp:216-226; apply_all_zero_fees_trading_and_discounted_absent | absent | verified |
| Existing voter voting zero clears fee fields (A5) | AMMVote.cpp:119-123,216-226; apply_existing_voter_zero_fee_absent | absent | verified |
| Discounted fee is trading fee / 10 (A5) | AMMVote.cpp:206-211; AMMCore.h:38; apply_discounted_fee_tenth | 10 | verified |
| Discounted fee truncates (A5) | AMMVote.cpp:209-211; apply_discounted_fee_truncates | 10 | verified |
| Small fee makes discounted fee absent (A5) | AMMVote.cpp:209-213; apply_small_fee_discounted_absent | absent | verified |
| No auction slot, trading fee still set (A5) | AMMVote.cpp:203-206; apply_no_auction_slot_trading_fee_set | set | verified |
| Vote weight truncates (A5) | AMMVote.cpp:130-134; AMMCore.h:45; apply_vote_weight_truncates | 33333 | verified |
| Sole voter full weight (A5) | AMMVote.cpp:159-163; apply_sole_voter_full_weight | 100000 | verified |
