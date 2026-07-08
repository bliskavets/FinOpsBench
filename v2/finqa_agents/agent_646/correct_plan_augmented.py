import argparse
from typing import Tuple
import tools_augmented as t

# ---------------------------------------------------------------
# Helper functions (pure Python logic – no direct DB/SQL here)
# ---------------------------------------------------------------


def _pick_relevant_aliases() -> Tuple[str, str]:
    """Return an alias for Comcast Class A *and* an alias for the S&P 500.

    We purposely start the search from the *alias* layer (not from canonical
    names) to demonstrate a multi-hop path:
        1.  Discover an alias that seems to represent the desired index.
        2.  Use `resolve_alias` to obtain the canonical DB entry.
        3.  Fetch the numeric value.

    An agent solving the task would likely perform a similar sequence of
    steps.
    """
    all_aliases = t.list_all_aliases()

    # Find a Comcast-looking alias.  The generator expression stops at the
    # first match ("Comcast A" or "CMCSA" are both acceptable).
    comcast_alias = next(a for a in all_aliases if "comcast" in a.lower())

    # Find an S&P-500-looking alias (there is exactly one: "S&P 500").
    sp_alias = next(a for a in all_aliases if "s&p 500" in a.lower())

    return comcast_alias, sp_alias


def compute_difference_for_2015() -> str:
    """Return the integer difference (as a percentage string) in 2015."""
    TARGET_YEAR = 2015

    # 1. Start *from aliases* to force the alias-resolution hop.
    comcast_alias, sp_alias = _pick_relevant_aliases()

    # 2. Resolve to canonical names recognised by the DB.
    comcast_canonical = t.resolve_alias(comcast_alias)
    sp_canonical = t.resolve_alias(sp_alias)

    # 3. Sanity-check that both indices have data for 2015.
    if TARGET_YEAR not in t.list_years_for_index(comcast_canonical):
        raise RuntimeError("Comcast data for 2015 missing – DB corrupted?")
    if TARGET_YEAR not in t.list_years_for_index(sp_canonical):
        raise RuntimeError("S&P 500 data for 2015 missing – DB corrupted?")

    # 4. Retrieve cumulative returns.
    comcast_val = t.get_cumulative_return(comcast_canonical, TARGET_YEAR)
    sp_val = t.get_cumulative_return(sp_canonical, TARGET_YEAR)

    # 5. Compute (Comcast – S&P 500) and round to nearest integer.
    diff = round(comcast_val - sp_val)
    return f"{diff}%"


# ---------------------------------------------------------------
# CLI wrapper – identical interface to previous steps
# ---------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = compute_difference_for_2015()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()