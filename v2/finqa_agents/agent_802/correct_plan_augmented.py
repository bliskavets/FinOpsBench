import argparse
from tools_augmented import (
    search_companies,
    get_net_revenue,
    get_net_income,
    calc_difference,
    calc_sum,
)

"""
correct_plan_augmented.py
-------------------------
Reference pipeline that solves the task *using exclusively the augmented tool
suite*.

High-level chain:
1. Locate the **exact** consolidated company record by doing a fuzzy search for
   "Entergy Louisiana".
2. Retrieve the *actual* 2016 net-revenue figure for that company.
3. Retrieve the *net-income* figures for 2015 and 2014 separately.
4. Compute the difference (2015 − 2014) using the calc_difference helper – this
   reproduces the +0.6 million delta described in the narrative.
5. Hypothesise that the same delta applies to 2016 net revenue; therefore add
   it to the 2016 net-revenue via calc_sum.
6. Round to the nearest integer (millions) and emit as string.

All computation is done through the exposed tools so that the testing harness
can observe the exact call-graph.
"""

# ---------------------------------------------------------------------------
# Implementation
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the company record programmatically.
    # ------------------------------------------------------------------
    # The search is case-insensitive and may return multiple matches; we pick
    # the one that contains the whole phrase "Entergy Louisiana – Consolidated"
    # if available, otherwise fall back to the first candidate.
    candidates = search_companies("entergy louisiana")
    if not candidates:
        raise RuntimeError("Expected at least one company matching keyword search")

    target_company = None
    for name in candidates:
        if "consolidated" in name.lower():
            target_company = name
            break
    if target_company is None:
        target_company = candidates[0]  # best guess

    # ------------------------------------------------------------------
    # 2) Fetch the factual numbers via the DB abstraction tools.
    # ------------------------------------------------------------------
    net_rev_2016 = get_net_revenue(target_company, 2016)  # millions USD
    net_income_2015 = get_net_income(target_company, 2015)
    net_income_2014 = get_net_income(target_company, 2014)

    # ------------------------------------------------------------------
    # 3) Derive the required intermediate and final results using *math tools*.
    # ------------------------------------------------------------------
    income_delta = calc_difference(net_income_2015, net_income_2014)  # +0.6
    hypothetical_net_rev_2016 = calc_sum(net_rev_2016, income_delta)

    # ------------------------------------------------------------------
    # 4) Format & persist answer.
    # ------------------------------------------------------------------
    answer_str = str(int(round(hypothetical_net_rev_2016)))
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
