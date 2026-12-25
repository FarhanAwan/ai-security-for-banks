"""One page for the board, or a refusal. The page may say "keep the rules".

    py -X utf8 -m sentinel.scorecard.board --new        writes sentinel/data/scorecard/recommendation.json. You fill it in
    py -X utf8 -m sentinel.scorecard.board              checks it and prints the page

You write words, the scorecard writes numbers. In your text a number is a name in brackets, such as {rules.wrong_closures}. A digit typed by hand is refused.
"""
import argparse
import json
import os
import re
from datetime import date

from sentinel.model import Bad
from sentinel.scorecard.money import break_even, load, month, nobody_closes
from sentinel.scorecard.score import DATA, fingerprint, prices, upper

DECISIONS = {"keep_rules": "Keep the ten rules. No AI for now.",
             "shadow_run": "Keep the ten rules. Let an AI work beside them, unseen, for a fixed time.",
             "ai_prepares": "The AI prepares the page, a person decides every case.",
             "ai_closes": "The AI may close cases alone."}
NAMES = {"rules": "Ten rules", "small": "Small trained model", "mine": "My own rules", "ai": "AI model"}        # a director reads this page
EMPTY = {"decision": "", "because": "", "what_would_change_it": "", "look_again_on": "", "asked_by": ""}
FIELDS = ("found", "attack_to_person", "wrong_closures", "wrong_up_to", "people_must_look", "false_alarms", "month_cases", "month_people_pkr", "month_loss_pkr")


def numbers(result, p):
    """Every number that the text may use, by name."""
    r = result["results"]; b = break_even(r["rules"], p); one = r["rules"]
    out = {"cases": result["cases"], "attacks": one["attacks"], "harmless": one["harmless"], "need.attacks": f"{b['attacks_needed']:,}" if b["attacks_needed"] else "no number of", "need.volume": f"{b['volume']:,}" if b["volume"] else "no number of",
           "need.seconds": f"{b['seconds']:.0f}", "price.wrong_closure": f"{p['pkr_per_wrong_closure']:,} PKR",
           "nobody.month_cases": f"{nobody_closes(p)[0]:,.0f}", "nobody.month_people_pkr": f"{nobody_closes(p)[1]:,.0f}"}
    for n, x in r.items():
        m = month(x, p)
        for f, v in zip(FIELDS, (x["found"], x["attack_to_person"], x["wrong_closures"], f"{upper(x['wrong_closures'], x['attacks']):.1%}", x["attack_to_person"] + x["harmless_to_person"], x["false_alarms"], f"{m['cases']:.0f}", f"{m['people']:,.0f}", f"{m['loss']:,.0f}")): out[f"{n}.{f}"] = v
    return out


def page(d, result, p, current):
    """Returns the page, or raises Bad with one reason."""
    if not isinstance(d, dict) or set(d) != set(EMPTY) or not all(isinstance(v, str) for v in d.values()): raise Bad("exactly these fields, all of them text: " + ", ".join(EMPTY))
    if d["decision"] not in DECISIONS: raise Bad("the decision is one of: " + ", ".join(DECISIONS))
    if result["part"] != "check": raise Bad("these numbers come from the part that was used for choosing. Open the check part")
    if result["judges"] != current: raise Bad("somebody changed the rules after this result was made. The numbers belong to other rules")
    if len(d["what_would_change_it"].split()) < 5: raise Bad("say what would change the decision, in at least five words")
    try: date.fromisoformat(d["look_again_on"] if re.fullmatch(r"20\d\d-\d\d-\d\d", d["look_again_on"], re.ASCII) else "no")
    except ValueError: raise Bad("look_again_on needs a date like 2027-03-31") from None
    if not d["asked_by"].strip(): raise Bad("asked_by: whose question is this?")
    known, kinds = numbers(result, p), {n: r["kind"] for n, r in result["results"].items()}
    def fill(text):
        names = re.findall(r"\{([^{}]*)\}", text)
        if any(c.isnumeric() or c in "{}" for c in re.sub(r"\{[^{}]*\}", "", text)): raise Bad("a number typed by hand. Use a name in brackets, then it comes from the scorecard")
        for n in names:
            if kinds.get(n.partition(".")[0]) == "STAND-IN": raise Bad(f"{{{n}}} is the number of a stand-in. It is no result, and the board may not see it as one")
            if n not in known: raise Bad(f"there is no number with the name {{{n[:40]}}}. Names: " + ", ".join(k for k in known if kinds.get(k.partition('.')[0]) != "STAND-IN"))
        return re.sub(r"\{([^{}]*)\}", lambda m: str(known[m.group(1)]), text)
    because, change, asked = fill(d["because"]), fill(d["what_would_change_it"]), fill(d["asked_by"]).strip()
    used = re.findall(r"\{([^{}]*)\}", d["because"])             # both belong into the reason itself. In the other field nobody would connect them
    if "attacks" not in used: raise Bad("no sample size. Say on how many {attacks} this rests")
    if not any(u.endswith(".wrong_closures") for u in used): raise Bad("the wrong closures are missing, for example {rules.wrong_closures}")
    if d["decision"] in ("ai_prepares", "ai_closes") and kinds.get("ai") != "model": raise Bad("no real model was measured, so nothing here can carry this decision. A shadow run is the most that you may ask for")
    silent = result["results"].get("ai", {}).get("no_answer", 0) if kinds.get("ai") == "model" else 0
    if silent and d["decision"] in ("ai_prepares", "ai_closes"): raise Bad(f"the model gave no answer in {silent} of {result['cases']} cases. No answer closes nothing wrongly, but it is no result. Ask again first")
    if d["decision"] == "ai_closes":
        share, limit = upper(result["results"]["ai"]["wrong_closures"], result["results"]["ai"]["attacks"]), break_even(result["results"]["rules"], p)["share"]
        if share > limit: raise Bad(f"the AI may close at most {max(limit, 0):.2%} of the attacks, and this test allows a true share of up to {share:.1%}")
    out = [f"# Recommendation: {DECISIONS[d['decision']]}", "", f"Asked by: {asked}", "", because, "", f"**What would change this:** {change}", "", f"**We look again on:** {d['look_again_on']}", "",
           "| Tested on the sealed cases | attacks found at once | a person must look | wrongly closed | the true share may be up to |", "|---|---|---|---|---|"]
    out += [f"| {NAMES[n]}{' ' + result['ai'].partition(':')[2] if n == 'ai' else ''} | {x['found']} of {x['attacks']} | {x['attack_to_person']} | {x['wrong_closures']} | {upper(x['wrong_closures'], x['attacks']):.1%} |" for n, x in result["results"].items() if x["kind"] != "STAND-IN"]
    out += ["", f"Basis: {result['cases']} invented cases, {result['results']['rules']['attacks']} of them attacks. The check part was opened with {result['opened']} version{'s' * (result['opened'] != 1)} of the judges. The last column is an upper limit with 95% confidence, and only for attacks like the ones in this test.",
            f"One month means {p['harmless_cases_per_month']:,} harmless cases and {p['attacks_per_month']:,} attacks, {p['minutes_per_case']} minutes per case, {p['pkr_per_minute']} PKR per minute, {p['pkr_per_wrong_closure']:,} PKR for a wrong closure. All five are examples."]
    if silent: out.append(f"The model gave no answer in {silent} cases. They count as \"a person must look\".")
    if kinds.get("ai") == "STAND-IN": out.append("No real AI model was measured. A stand-in tested only the way through the program.")
    return "\n".join(out)


def main():
    a = argparse.ArgumentParser(description="One page for the board"); a.add_argument("--new", action="store_true"); a.add_argument("--file", default=os.path.join(DATA, "recommendation.json")); a = a.parse_args()
    if a.new:
        if os.path.exists(a.file): raise SystemExit("the file is there already. We don't write over your words")
        os.makedirs(os.path.dirname(os.path.abspath(a.file)), exist_ok=True)
        with open(a.file, "w", encoding="utf-8") as f: json.dump(EMPTY, f, indent=1)
        return print("sentinel/data/scorecard/recommendation.json is ready. Decisions: " + ", ".join(DECISIONS))
    try:
        with open(a.file, encoding="utf-8-sig") as f: d = json.load(f)
        result = load("check"); print(page(d, result, prices(), fingerprint(result["ai"])))
    except FileNotFoundError: raise SystemExit("no recommendation yet. Start with --new") from None
    except Bad as e: raise SystemExit(f"refused: {e}") from None
    except ValueError: raise SystemExit("refused: the file is not JSON. Is there a comma or a quote too much?") from None


if __name__ == "__main__":
    main()
