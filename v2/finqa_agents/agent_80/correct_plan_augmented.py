import argparse

from tools_augmented import (
    resolve_plan_alias,
    get_canonical_name,
    list_obligation_years,
    get_obligation_amount,
    compute_percentage_change,
)

"""
correct_plan_augmented.py
=========================
This script shows a *reference reasoning chain* that reaches the final
answer ("5.1%") while exclusively using the public utilities exposed in
`tools_augmented.py`.

High-level route
----------------
1. Translate the human query – which references the plan via the short
   alias "MRRP" – into the internal `plan_id` (resolve_plan_alias).
2. (Redundant but illustrative) Retrieve the canonical name to
   demonstrate another hop that an agent *could* perform
   (get_canonical_name).
3. Discover which fiscal years contain obligation data for the resolved
   plan (list_obligation_years) and ensure 2011 & 2012 are available.
4. Fetch the numeric obligation amounts for those two years
   (get_obligation_amount).
5. Derive the percentage increase from 2011 → 2012
   (compute_percentage_change).
6. Persist the answer to the path supplied via `--output`.

Only simple Python logic is employed – no agentic reasoning, no hidden
constants. This mirrors what evaluation code will do when cross-checking
an autonomous agent’s response.
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Destination file for the final answer string"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Resolve alias "mrrp" → plan_id
    # ------------------------------------------------------------------
    alias = "mrrp"
    plan_id = resolve_plan_alias(alias)
    if plan_id is None:
        raise RuntimeError(f"Could not resolve alias '{alias}' to a plan id.")

    # ------------------------------------------------------------------
    # Step 2 – (Optional) obtain canonical name just to illustrate another hop
    # ------------------------------------------------------------------
    canonical_name = get_canonical_name(plan_id)
    # We won't actually use `canonical_name` further, but in a real agentic
    # flow it might log or reason about it.

    # ------------------------------------------------------------------
    # Step 3 – Ensure obligation data exists for both target years
    # ------------------------------------------------------------------
    years_available = set(list_obligation_years(plan_id))
    for yr in (2011, 2012):
        if yr not in years_available:
            raise RuntimeError(
                f"Obligation data for year {yr} missing in plan '{canonical_name}'."
            )

    # ------------------------------------------------------------------
    # Step 4 – Fetch numeric amounts
    # ------------------------------------------------------------------
    obligation_2011 = get_obligation_amount(plan_id, 2011)
    obligation_2012 = get_obligation_amount(plan_id, 2012)

    # ------------------------------------------------------------------
    # Step 5 – Compute percentage change (1 decimal place)
    # ------------------------------------------------------------------
    answer = compute_percentage_change(obligation_2012, obligation_2011, precision=1)

    # ------------------------------------------------------------------
    # Step 6 – Output
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()