"""From mistakes to money, and the break-even: how good and how cheap must an AI be before it beats the rules?

    py -X utf8 -m sentinel.scorecard.money                                     with the last result of the tune part
    py -X utf8 -m sentinel.scorecard.money --part check
    py -X utf8 -m sentinel.scorecard.money --set harmless_cases_per_month=9000

The practice cases hold far more attacks than a real month (about 1 in 8). So we take only SHARES from the scorecard, and the numbers of a month from prices.json.
The break-even needs no model at all. It says what a model would have to prove.
"""
import argparse
import json
import math
import os

from sentinel.scorecard.score import DATA, prices, upper


def load(part, folder=DATA):
    path = os.path.join(folder, f"result-{part}.json")
    if not os.path.exists(path): raise SystemExit(f"no result for the {part} part yet. Run sentinel.scorecard.score first")
    with open(path, encoding="utf-8") as f: return json.load(f)


def month(r, p):
    """One month with this judge: cases that people see, their cost, and the expected loss from closed attacks."""
    hard = p["harmless_cases_per_month"] * (r["harmless_to_person"] + r["false_alarms"]) / r["harmless"]
    real = p["attacks_per_month"] * (r["found"] + r["attack_to_person"]) / r["attacks"]
    loss = p["attacks_per_month"] * p["pkr_per_wrong_closure"]
    return {"cases": hard + real, "hard": hard, "people": (hard + real) * p["minutes_per_case"] * p["pkr_per_minute"], "loss": loss * r["wrong_closures"] / r["attacks"], "loss_upper": loss * upper(r["wrong_closures"], r["attacks"])}


def nobody_closes(p):
    """The line that is often missing: no rule and no AI, a person looks at every case. (People get tired too. That mistake is not in here.)"""
    cases = p["harmless_cases_per_month"] + p["attacks_per_month"]; return cases, cases * p["minutes_per_case"] * p["pkr_per_minute"]


def call_price(p): return (p["tokens_in_per_call"] * p["usd_per_million_tokens_in"] + p["tokens_out_per_call"] * p["usd_per_million_tokens_out"]) / 1e6 * p["pkr_per_usd"]


def tests_needed(share):
    """How many attacks must be judged, with not one closed, to say with 95% confidence: the true share is below this?"""
    return math.ceil(math.log(0.05) / math.log(1 - share)) if 0 < share < 1 else None


def break_even(rules, p, closes=1.0):
    """The AI gets only what the rules leave open. Two jobs: it closes alone, or it prepares the page for a person."""
    m = month(rules, p); call = call_price(p)
    most = closes * m["hard"] * p["minutes_per_case"] * p["pkr_per_minute"] - m["cases"] * call         # all that can be saved, minus the calls
    share = most / (p["attacks_per_month"] * p["pkr_per_wrong_closure"])
    gain = p["minutes_saved_by_a_prepared_page"] * p["pkr_per_minute"] - call                           # for one prepared case
    return {"cases": m["cases"], "call": call, "most": most, "share": share, "attacks_needed": tests_needed(share), "seconds": 60 * call / p["pkr_per_minute"],
            "volume": math.ceil(p["pkr_fixed_per_month"] / gain) if gain > 0 else None}


def show(result, p):
    print(f"One month, with the shares of the {result['part']} part. All prices are examples from prices.json.\n")
    print(f"{'':<8}{'cases for people':>18}{'people, PKR':>14}{'expected loss, PKR':>20}{'loss up to (95%), PKR':>24}")
    for n, r in result["results"].items():
        if r["kind"] == "STAND-IN": print(f"{n:<8}  no money line: this is a stand-in, and its mistakes are our own invention"); continue
        m = month(r, p); print(f"{n:<8}{m['cases']:>18,.0f}{m['people']:>14,.0f}{m['loss']:>20,.0f}{m['loss_upper']:>24,.0f}")
    cases, cost = nobody_closes(p); print(f"{'nobody':<8}{cases:>18,.0f}{cost:>14,.0f}   closes alone: a person looks at every case")
    b = break_even(result["results"]["rules"], p); print(f"\nBREAK-EVEN: an AI for the {b['cases']:,.0f} cases a month that the rules leave to people. One call costs {b['call']:.1f} PKR.")
    print("\nJob 1, the AI closes alone")
    if b["share"] <= 0: print("  It can't pay, even if it never makes a mistake: the calls cost more than the people.")
    else:
        print(f"  If it closes every harmless one, it saves {b['most']:,.0f} PKR a month. One wrong closure costs {p['pkr_per_wrong_closure']:,.0f} PKR.")
        if b["share"] < 1: print(f"  So it may close at most {b['share']:.2%} of the attacks, 1 in {1 / b['share']:,.0f}. To show that, it must judge {b['attacks_needed']:,} attacks and close none.\n  At {p['attacks_per_month']} attacks a month this takes {b['attacks_needed'] / p['attacks_per_month'] / 12:,.0f} years.")
        else: print("  At these prices a wrong closure is cheaper than the people. Check that number again before you believe it.")
    print("\nJob 2, the AI prepares the page and a person decides")
    print(f"  It pays for its calls if it saves {b['seconds']:.0f} seconds per case. That is measured with a clock, in weeks, not years.")
    if b["volume"] is None: print("  With this call price and these minutes it never pays.")
    else: print(f"  With {p['minutes_saved_by_a_prepared_page']} minutes saved and {p['pkr_fixed_per_month']:,} PKR of fixed cost a month, it needs {b['volume']:,} cases a month for people. You have {b['cases']:,.0f}.")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--part", choices=("tune", "check"), default="tune"); a.add_argument("--set", action="append", default=[], metavar="NAME=NUMBER")
    a = a.parse_args(); p = prices()
    for s in a.set:
        name, _, value = s.partition("=")
        if type(p.get(name)) not in (int, float): raise SystemExit(f"no such number: {name}")
        try: p[name] = float(value) if "." in value else int(value)
        except ValueError: raise SystemExit(f"not a number: {value}") from None
        if not 0 < p[name] < 1e12: raise SystemExit("a number above 0, please")
    show(load(a.part), p)
