import argparse
from typing import Dict, Tuple, List

# Import ONLY the public tools an agent would normally have
from tools_augmented import (
    list_known_aliases,
    resolve_to_canonical,
    get_initial_cumulative_value,
    get_cumulative_value_on,
    calculate_absolute_return,
    compute_difference,
)

###############################################################################
# Helper logic (still **only** via public tools)                              #
###############################################################################


def _discover_canonical_name(keywords: Tuple[str, ...]) -> str:
    """Return a canonical entity whose *alias* contains **all** *keywords*.

    The function purposely performs two hops:
    1. Call ``list_known_aliases`` to retrieve *all* alias → canonical pairs.
    2. Perform string-matching locally, then *re-confirm* the result by
       calling ``resolve_to_canonical``.  This mirrors what an autonomous
       agent is expected to do in the augmented environment.
    """

    alias_map: Dict[str, str] = list_known_aliases()  # tool call #1

    # Search through *aliases* (keys of the mapping) for a match
    for alias, canonical in alias_map.items():
        alias_lc = alias.lower()
        if all(kw.lower() in alias_lc for kw in keywords):
            # Second hop: explicitly resolve again (robustness / demonstration)
            canonical_name = resolve_to_canonical(alias)  # tool call #2
            return canonical_name

    raise ValueError(f"No entity found whose alias matches keywords {keywords}.")


###############################################################################
# Core computation                                                            #
###############################################################################

def compute_answer() -> str:
    """Replicate the multi-step reasoning path using augmented tools."""

    # ------------------------------------------------------------------
    # 1) Identify the *canonical* names for UPS and the S&P 500 index ---
    # ------------------------------------------------------------------
    ups_canonical = _discover_canonical_name(("united", "parcel", "service"))
    spx_canonical = _discover_canonical_name(("standard", "poor", "500"))

    # ------------------------------------------------------------------
    # 2) Fetch the *initial* cumulative value for each entity -----------
    # ------------------------------------------------------------------
    _, init_val_ups = get_initial_cumulative_value(ups_canonical)       # tool #3
    _, init_val_spx = get_initial_cumulative_value(spx_canonical)      # tool #4

    # ------------------------------------------------------------------
    # 3) Fetch the *final* cumulative value on 2016-12-31 ---------------
    # ------------------------------------------------------------------
    comparison_date = "2016-12-31"
    final_val_ups = get_cumulative_value_on(ups_canonical, comparison_date)   # tool #5
    final_val_spx = get_cumulative_value_on(spx_canonical, comparison_date)   # tool #6

    # ------------------------------------------------------------------
    # 4) Convert to absolute returns (Δ$ == pct-points) -----------------
    # ------------------------------------------------------------------
    return_ups = calculate_absolute_return(init_val_ups, final_val_ups)       # tool #7
    return_spx = calculate_absolute_return(init_val_spx, final_val_spx)       # tool #8

    # ------------------------------------------------------------------
    # 5) Compute the difference in percentage points -------------------
    # ------------------------------------------------------------------
    diff_pct_pts = compute_difference(return_ups, return_spx)                 # tool #9

    # ------------------------------------------------------------------
    # 6) Format result to two decimals + '%' ---------------------------
    # ------------------------------------------------------------------
    answer = f"{diff_pct_pts:.2f}%"
    return answer


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented): compute the required shareholder-return difference."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    answer_str = compute_answer()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer_str)


if __name__ == "__main__":
    main()
