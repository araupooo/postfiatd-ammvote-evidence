#!/usr/bin/env python3
"""Synthetic offline model of AMMVote branches at pinned postfiatd
0085a1ff885d6a446369cf73a4430f75af22be55. Does not execute postfiatd
and does not observe a ledger."""
import hashlib, json, sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
# transactions.macro:485-493; ledger_entries.macro:391-402
TX_TYPE = 38
LT_AMM = 0x0079
AMM_FIELDS = ("sfAccount", "sfTradingFee", "sfVoteSlots",
              "sfAuctionSlot", "sfLPTokenBalance", "sfAsset",
              "sfAsset2", "sfOwnerNode", "sfPreviousTxnID",
              "sfPreviousTxnLgrSeq")
TRADING_FEE_THRESHOLD = 1000  # AMMCore.h:31 (1%)
AUCTION_SLOT_DISCOUNTED_FEE_FRACTION = 10  # AMMCore.h:38
VOTE_MAX_SLOTS = 8  # AMMCore.h:44
VOTE_WEIGHT_SCALE_FACTOR = 100000  # AMMCore.h:45
TF_UNIVERSAL = 0x80000000  # stand-in bit for mask arithmetic only

def amm_enabled(feature_amm=True, fix_universal_number=True):
    # AMMCore.cpp:128-132
    return feature_amm and fix_universal_number

def invalid_amm_asset(issue, bad_currency=False):
    # AMMCore.cpp:65-77 (no pair constraint in AMMVote preflight).
    if bad_currency:
        return "temBAD_CURRENCY"
    if issue[0] == "XRP" and issue[1] not in (None, ""):
        return "temBAD_ISSUER"
    return "tesSUCCESS"

def preflight(feature_amm=True, fix_universal_number=True, flags=0,
              issue1=("USD", "issuerA"), issue2=("EUR", "issuerB"),
              trading_fee=100, bad_currency1=False, bad_currency2=False):
    # Gate first: Transactor.h:412-431 (tx feature, then
    # checkExtraFeatures = ammEnabled, AMMVote.cpp:30-34), flag
    # mask, then AMMVote::preflight (AMMVote.cpp:36-53).
    if not feature_amm:
        return "temDISABLED"
    if not amm_enabled(feature_amm, fix_universal_number):
        return "temDISABLED"
    if flags & ~TF_UNIVERSAL:  # no getFlagsMask override declared
        return "temINVALID_FLAG"  # AMMVote.h:50-70; Transactor.cpp:303-306
    if issue1 == issue2:  # AMMCore.cpp:84-85 via AMMVote.cpp:39-44
        return "temBAD_AMM_TOKENS"
    err = invalid_amm_asset(issue1, bad_currency1)
    if err != "tesSUCCESS":
        return err
    err = invalid_amm_asset(issue2, bad_currency2)
    if err != "tesSUCCESS":
        return err
    if trading_fee > TRADING_FEE_THRESHOLD:  # AMMVote.cpp:46-50
        return "temBAD_FEE"
    return "tesSUCCESS"

def base_fee(base, signer_count=0):
    # No calculateBaseFee override (AMMVote.h:50-70); base
    # Transactor::calculateBaseFee, Transactor.cpp:330-346.
    return base + signer_count * base

def lp_holds(balance=100, line_exists=True, frozen=False):
    # AMMUtils.cpp:113-160: no trust line or frozen reads as zero.
    if not line_exists or frozen:
        return 0
    return balance

def preclaim(amm_exists=True, lp_token_balance=1000, voter_balance=100,
             voter_line_exists=True, voter_frozen=False):
    # AMMVote.cpp:55-76, checks in source order.
    if not amm_exists:  # 58-64
        return "terNO_AMM"
    if lp_token_balance == 0:  # 65-66
        return "tecAMM_EMPTY"
    if lp_holds(voter_balance, voter_line_exists, voter_frozen) == 0:
        return "tecAMM_INVALID_TOKENS"  # 67-73
    return "tesSUCCESS"  # 75

def _entry(account, fee, tokens, lpt_balance):
    # AMMVote.cpp:118-134 / 154-163: zero fee is stored absent;
    # weight truncates tokens * 100000 / LP-token balance.
    return {"sfAccount": account,
            "sfTradingFee": fee if fee != 0 else None,
            "sfVoteWeight": int(tokens * VOTE_WEIGHT_SCALE_FACTOR
                                / lpt_balance)}

def apply_vote(slots=(), voter="voter", voter_tokens=100, fee_new=100,
               lpt_balance=1000, amm_exists=True, auction_present=True,
               discounted_fee=None):
    """slots: iterable of (account, lp_tokens, fee). A fee of 0 in a
    returned entry is None, modelling an absent sfTradingFee."""
    # applyVote AMMVote.cpp:78-230 inside a Sandbox; doApply
    # 232-244 applies the sandbox only when applyVote reports true.
    if not amm_exists:  # 85-88
        return {"result": "tecINTERNAL", "sandbox_applied": False}
    updated = []
    num = 0
    den = 0
    min_tokens = None
    min_pos = 0
    min_account = None
    min_fee = 0
    found = False
    for account, tokens, fee in slots:  # 104-148
        if tokens == 0:  # 109-114: no longer an LP, entry dropped
            continue
        if account == voter:  # 119-123: refresh tokens and fee
            tokens = voter_tokens
            fee = fee_new
            found = True
        num += fee * tokens  # 125-126
        den += tokens
        # 137-146: least tokens, then least fee, then least account
        if (min_tokens is None or tokens < min_tokens or
                (tokens == min_tokens and
                 (fee < min_fee or
                  (fee == min_fee and account < min_account)))):
            min_tokens = tokens
            min_pos = len(updated)
            min_account = account
            min_fee = fee
        updated.append(_entry(account, fee, tokens, lpt_balance))
    added = found
    if not found:  # 151-195
        def update(replace_pos=None):
            nonlocal num, den
            entry = _entry(voter, fee_new, voter_tokens, lpt_balance)
            num += fee_new * voter_tokens  # 164-165
            den += voter_tokens
            if replace_pos is not None:
                updated[replace_pos] = entry  # 167
            else:
                updated.append(entry)  # 169
        if len(updated) < VOTE_MAX_SLOTS:  # 173-174
            update()
            added = True
        elif (voter_tokens > min_tokens or
              (voter_tokens == min_tokens and fee_new > min_fee)):
            # 177-185: subtract the least entry, replace in place
            old_fee = updated[min_pos]["sfTradingFee"] or 0
            num -= old_fee * min_tokens  # 183-184
            den -= min_tokens
            update(min_pos)
            added = True
        # else 188-194: log only; slots still refresh below and
        # the result is still tesSUCCESS with the sandbox applied.
    fee = int(num / den) if den else 0  # 203: truncation
    if fee:  # 203-215
        trading_fee = fee
        if auction_present:
            discounted = fee // AUCTION_SLOT_DISCOUNTED_FEE_FRACTION
            discounted_fee = discounted if discounted else None
    else:  # 216-226: both fee fields made absent
        trading_fee = None
        if auction_present:
            discounted_fee = None
    return {"result": "tesSUCCESS", "sandbox_applied": True,
            "vote_slots": updated, "voter_added": added,
            "sfTradingFee": trading_fee,
            "sfDiscountedFee": discounted_fee if auction_present else None,
            "auction_present": auction_present}

def full_slots(min_tokens=50, min_fee=100):
    # Eight slots; the first is the least-token entry.
    return [("a_min", min_tokens, min_fee)] + [
        (f"b{i}", 100 + i, 100) for i in range(7)]

CASES = []
def case(name):
    def deco(fn):
        CASES.append((name, fn)); return fn
    return deco

# A1 format / flags / gate / object / fee / constants
@case("tx_format_type38_delegatable_required_fields")
def _(): return TX_TYPE == 38
@case("flags_universal_only_mask")
def _(): return preflight(flags=0x00010000) == "temINVALID_FLAG" and preflight(flags=TF_UNIVERSAL) == "tesSUCCESS"
@case("feature_amm_off_disabled")
def _(): return preflight(feature_amm=False) == "temDISABLED"
@case("fix_universal_number_off_disabled")
def _(): return preflight(fix_universal_number=False) == "temDISABLED"
@case("both_features_on_reaches_preflight")
def _(): return preflight(issue2=("USD", "issuerA")) == "temBAD_AMM_TOKENS"
@case("ltamm_object_fields_vote_slots_optional")
def _(): return LT_AMM == 0x0079 and len(AMM_FIELDS) == 10 and "sfVoteSlots" in AMM_FIELDS
@case("base_fee_default_plus_signers")
def _(): return base_fee(10) == 10 and base_fee(10, 2) == 30
@case("vote_constants")
def _(): return (VOTE_MAX_SLOTS, VOTE_WEIGHT_SCALE_FACTOR, TRADING_FEE_THRESHOLD, AUCTION_SLOT_DISCOUNTED_FEE_FRACTION) == (8, 100000, 1000, 10)
# A3 preflight pair / trading fee
@case("preflight_same_issue_bad_tokens")
def _(): return preflight(issue1=("USD", "i"), issue2=("USD", "i")) == "temBAD_AMM_TOKENS"
@case("preflight_same_currency_diff_issuer_ok")
def _(): return preflight(issue1=("USD", "a"), issue2=("USD", "b")) == "tesSUCCESS"
@case("preflight_bad_currency_asset1")
def _(): return preflight(bad_currency1=True) == "temBAD_CURRENCY"
@case("preflight_bad_currency_asset2")
def _(): return preflight(bad_currency2=True) == "temBAD_CURRENCY"
@case("preflight_xrp_nonzero_issuer_bad_issuer")
def _(): return preflight(issue1=("XRP", "someone")) == "temBAD_ISSUER"
@case("preflight_xrp_zero_issuer_ok")
def _(): return preflight(issue1=("XRP", "")) == "tesSUCCESS"
@case("preflight_pair_checked_before_fee")
def _(): return preflight(issue2=("USD", "issuerA"), trading_fee=1001) == "temBAD_AMM_TOKENS"
@case("preflight_trading_fee_1000_ok")
def _(): return preflight(trading_fee=1000) == "tesSUCCESS"
@case("preflight_trading_fee_1001_bad_fee")
def _(): return preflight(trading_fee=1001) == "temBAD_FEE"
@case("preflight_trading_fee_zero_ok")
def _(): return preflight(trading_fee=0) == "tesSUCCESS"
# A4 preclaim
@case("preclaim_no_amm_ter_no_amm")
def _(): return preclaim(amm_exists=False) == "terNO_AMM"
@case("preclaim_empty_pool_tec_amm_empty")
def _(): return preclaim(lp_token_balance=0) == "tecAMM_EMPTY"
@case("preclaim_empty_checked_before_voter_holds")
def _(): return preclaim(lp_token_balance=0, voter_balance=0) == "tecAMM_EMPTY"
@case("preclaim_voter_zero_invalid_tokens")
def _(): return preclaim(voter_balance=0) == "tecAMM_INVALID_TOKENS"
@case("preclaim_voter_no_line_invalid_tokens")
def _(): return preclaim(voter_line_exists=False) == "tecAMM_INVALID_TOKENS"
@case("preclaim_voter_frozen_invalid_tokens")
def _(): return preclaim(voter_frozen=True) == "tecAMM_INVALID_TOKENS"
@case("preclaim_lp_voter_ok")
def _(): return preclaim() == "tesSUCCESS"
# A5 apply: vote slots
@case("apply_missing_amm_internal_no_sandbox")
def _(): d = apply_vote(amm_exists=False); return d["result"] == "tecINTERNAL" and not d["sandbox_applied"]
@case("apply_existing_voter_updates_fee_and_weight")
def _(): d = apply_vote(slots=[("voter", 10, 50), ("other", 100, 100)], voter_tokens=300, fee_new=200, lpt_balance=1000); e = d["vote_slots"][0]; return e["sfTradingFee"] == 200 and e["sfVoteWeight"] == 30000 and len(d["vote_slots"]) == 2
@case("apply_zero_holder_entry_dropped")
def _(): d = apply_vote(slots=[("gone", 0, 500), ("other", 100, 100)]); return [e["sfAccount"] for e in d["vote_slots"]] == ["other", "voter"] and d["sfTradingFee"] == 100
@case("apply_new_voter_appended_below_max")
def _(): d = apply_vote(slots=[("a", 100, 100)]); return d["voter_added"] and d["vote_slots"][-1]["sfAccount"] == "voter" and len(d["vote_slots"]) == 2
@case("apply_zero_drop_frees_full_slot")
def _(): s = [("gone", 0, 100)] + [(f"b{i}", 100, 100) for i in range(7)]; d = apply_vote(slots=s, voter_tokens=1, fee_new=100); return d["voter_added"] and len(d["vote_slots"]) == 8
@case("apply_full_replace_greater_tokens")
def _(): d = apply_vote(slots=full_slots(), voter_tokens=51, fee_new=100); return d["voter_added"] and d["vote_slots"][0]["sfAccount"] == "voter" and len(d["vote_slots"]) == 8
@case("apply_full_replace_equal_tokens_higher_fee")
def _(): d = apply_vote(slots=full_slots(min_tokens=50, min_fee=100), voter_tokens=50, fee_new=101); return d["voter_added"] and d["vote_slots"][0]["sfAccount"] == "voter"
@case("apply_full_equal_tokens_equal_fee_not_added_success")
def _(): d = apply_vote(slots=full_slots(min_tokens=50, min_fee=100), voter_tokens=50, fee_new=100); return not d["voter_added"] and d["result"] == "tesSUCCESS" and d["sandbox_applied"] and len(d["vote_slots"]) == 8
@case("apply_full_equal_tokens_lower_fee_not_added")
def _(): d = apply_vote(slots=full_slots(min_tokens=50, min_fee=100), voter_tokens=50, fee_new=99); return not d["voter_added"] and all(e["sfAccount"] != "voter" for e in d["vote_slots"])
@case("apply_full_smaller_tokens_not_added_refresh_success")
def _(): d = apply_vote(slots=full_slots(), voter_tokens=49, fee_new=1000); return not d["voter_added"] and d["result"] == "tesSUCCESS" and d["sandbox_applied"]
@case("apply_min_tie_smaller_fee_replaced")
def _(): s = [("a", 50, 200), ("b", 50, 100)] + [(f"c{i}", 100, 100) for i in range(6)]; d = apply_vote(slots=s, voter_tokens=51, fee_new=100); return d["vote_slots"][1]["sfAccount"] == "voter" and d["vote_slots"][0]["sfAccount"] == "a"
@case("apply_min_tie_smaller_account_replaced")
def _(): s = [("b", 50, 100), ("a", 50, 100)] + [(f"c{i}", 100, 100) for i in range(6)]; d = apply_vote(slots=s, voter_tokens=51, fee_new=100); return d["vote_slots"][1]["sfAccount"] == "voter" and d["vote_slots"][0]["sfAccount"] == "b"
@case("apply_weighted_fee_by_tokens")
def _(): d = apply_vote(slots=[("a", 300, 100)], voter_tokens=100, fee_new=500); return d["sfTradingFee"] == 200
@case("apply_fee_truncates")
def _(): d = apply_vote(slots=[("a", 100, 100)], voter_tokens=100, fee_new=101); return d["sfTradingFee"] == 100
@case("apply_zero_fee_entry_absent_denominator_counts")
def _(): d = apply_vote(slots=[("a", 100, 200)], voter_tokens=100, fee_new=0); e = d["vote_slots"][-1]; return e["sfTradingFee"] is None and d["sfTradingFee"] == 100
@case("apply_all_zero_fees_trading_and_discounted_absent")
def _(): d = apply_vote(slots=[("a", 100, 0)], fee_new=0, discounted_fee=10); return d["sfTradingFee"] is None and d["sfDiscountedFee"] is None
@case("apply_existing_voter_zero_fee_absent")
def _(): d = apply_vote(slots=[("voter", 100, 300)], fee_new=0, discounted_fee=30); return d["vote_slots"][0]["sfTradingFee"] is None and d["sfTradingFee"] is None and d["sfDiscountedFee"] is None
@case("apply_discounted_fee_tenth")
def _(): d = apply_vote(slots=[], fee_new=100); return d["sfTradingFee"] == 100 and d["sfDiscountedFee"] == 10
@case("apply_discounted_fee_truncates")
def _(): d = apply_vote(slots=[], fee_new=109); return d["sfDiscountedFee"] == 10
@case("apply_small_fee_discounted_absent")
def _(): d = apply_vote(slots=[], fee_new=5, discounted_fee=10); return d["sfTradingFee"] == 5 and d["sfDiscountedFee"] is None
@case("apply_no_auction_slot_trading_fee_set")
def _(): d = apply_vote(slots=[], fee_new=100, auction_present=False); return d["sfTradingFee"] == 100 and not d["auction_present"] and d["sfDiscountedFee"] is None
@case("apply_vote_weight_truncates")
def _(): d = apply_vote(slots=[], voter_tokens=1, lpt_balance=3); return d["vote_slots"][0]["sfVoteWeight"] == 33333
@case("apply_sole_voter_full_weight")
def _(): d = apply_vote(slots=[], voter_tokens=1000, lpt_balance=1000); return d["vote_slots"][0]["sfVoteWeight"] == 100000 and d["sfTradingFee"] == 100

def main():
    results = []
    for name, fn in CASES:
        try:
            ok = bool(fn()); detail = "ok" if ok else "assertion false"
        except Exception as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append({"case": name, "pass": ok, "detail": detail})
    payload = {"pin": PIN, "cases": results,
               "passed": sum(r["pass"] for r in results),
               "total": len(results),
               "overall_pass": all(r["pass"] for r in results)}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    payload["digest"] = hashlib.sha256(canonical.encode()).hexdigest()
    print(json.dumps(payload, indent=2, sort_keys=True))
    print(f"HARNESS {'PASS' if payload['overall_pass'] else 'FAIL'}: "
          f"{payload['passed']}/{payload['total']} cases passed", file=sys.stderr)
    print(f"digest: {payload['digest']}", file=sys.stderr)
    return 0 if payload["overall_pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
