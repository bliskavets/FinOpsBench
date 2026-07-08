import argparse
from typing import List

# Import augmented toolset
from tools_augmented import (
    list_aliases_for_year,
    resolve_alias_to_category,
    get_receivable_value,
    compute_ratio,
)

###############################################################################
# Helper functions (private – not exposed as tools)
###############################################################################

def _select_fx_alias(aliases: List[str]) -> str:
    """Return the alias that designates Foreign Exchange (i.e. contains 'fx').

    The augmented DB deliberately introduces aliases; we rely on the simple
    heuristic that *any* alias whose case-insensitive form contains the token
    "fx" refers to the Foreign-Exchange category.  Exactly one such alias is
    expected for the target years; otherwise the schema would not match the
    task assumptions.
    """
    matches = [a for a in aliases if "fx" in a.lower()]
    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly one FX alias, found {matches or 'none'} in {aliases}."
        )
    return matches[0]


###############################################################################
# Main correct plan for the *augmented* environment
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of Foreign-Exchange derivative receivables 2016 / 2015 using augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step 1 – Determine the canonical category name via alias resolution
    # ---------------------------------------------------------------------
    target_years = [2016, 2015]
    fx_category_name: str | None = None
    year_to_value: dict[int, float] = {}

    for yr in target_years:
        # 1a. Discover aliases defined for that year.
        aliases = list_aliases_for_year(yr)

        # 1b. Pick the alias that corresponds to Foreign Exchange.
        fx_alias = _select_fx_alias(aliases)

        # 1c. Resolve alias → canonical category *name*.
        category_name = resolve_alias_to_category(fx_alias, yr)

        # Ensure consistency: both years must map to the same canonical name.
        if fx_category_name is None:
            fx_category_name = category_name
        elif category_name != fx_category_name:
            raise ValueError(
                f"Alias resolution mismatch between years: '{fx_category_name}' vs '{category_name}'."
            )

        # -----------------------------------------------------------------
        # Step 2 – Fetch the receivable value for that category & year.
        # -----------------------------------------------------------------
        value = get_receivable_value(category_name, yr, currency="USD")
        year_to_value[yr] = value

    # ---------------------------------------------------------------------
    # Step 3 – Compute the required ratio (2016 / 2015) rounded to 2 decimals.
    # ---------------------------------------------------------------------
    ratio = compute_ratio(year_to_value[2016], year_to_value[2015], decimals=2)
    answer = f"{ratio:.2f}"

    # Persist answer so the evaluation harness can load it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
