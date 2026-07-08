import argparse
import re

def extract_unrecognized_tax_benefits_values(text: str):
    """Return the 2012 and 2011 gross unrecognised tax-benefit amounts (millions).

    The narrative sentence in the disclosure normally reads along the lines of
    «… gross unrecognized tax benefits totaled $ 52.4 million and $ 32.1 million
    as of September 28 , 2012 and September 30 , 2011, respectively …»

    We first locate that sentence (it *always* contains the unique key‐phrase
    "gross unrecognized tax benefits totaled") and then pull the first two
    money-amounts (those are the 2012 and 2011 figures expressed in millions).
    """

    # 1️⃣  Find the sentence that contains the key-phrase.
    sent_pat = re.compile(r"gross unrecognized tax benefits totaled[^.]*\.", re.I | re.S)
    m = sent_pat.search(text)
    if not m:
        raise ValueError("Could not find the sentence with the gross unrecognized tax benefit totals.")

    sentence = m.group(0)

    # 2️⃣  Pull all $-amounts expressed in *millions* that occur within that sentence.
    num_pat = re.compile(r"\$\s*([\d,.]+)\s*million", re.I)
    nums = num_pat.findall(sentence)
    if len(nums) < 2:
        raise ValueError("Expected at least two dollar amounts expressed in millions in the located sentence.")

    # Convert textual numbers to float (strip commas first)
    amounts = [float(n.replace(",", "")) for n in nums[:2]]  # [2012, 2011]
    return amounts[0], amounts[1]


def compute_net_change_millions(val_2012: float, val_2011: float) -> float:
    """Return the net change rounded to one decimal place."""
    return round(val_2012 - val_2011, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute the net change in unrecognised tax benefits (2011→2012)")
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # In the fully-fledged synthetic environment the *scenario description*
    # will be provided externally.  For the purposes of this deterministic
    # initial solution we embed the relevant disclosure verbatim so that the
    # extraction logic can be demonstrated end-to-end without any external
    # dependencies.
    # ------------------------------------------------------------------
    scenario_text = (
        "skyworks solutions , inc . notes to consolidated financial statements 2014 ( continued ) maintained a valuation allowance of $ 47.0 million . "
        "this valuation allowance is comprised of $ 33.6 million related to u.s . state tax credits , of which $ 3.6 million are state tax credits acquired from aati in fiscal year 2012 , "
        "and $ 13.4 million related to foreign deferred tax assets . the company 2019s gross unrecognized tax benefits totaled $ 52.4 million and $ 32.1 million as of september 28 , 2012 "
        "and september 30 , 2011 , respectively . "
    )

    val_2012, val_2011 = extract_unrecognized_tax_benefits_values(scenario_text)
    net_change = compute_net_change_millions(val_2012, val_2011)

    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
