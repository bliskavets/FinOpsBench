import argparse

# All data access must go through the publicly-exposed tools.
from tools_augmented import (
    get_index_id_from_alias,
    get_yearly_value,
)

# ---------------------------------------------------------------------------
# Deterministic reference implementation for the *augmented* environment.
# The steps mirror the reasoning encoded in `correct_plan.py`, but they now
# have to go through the extra indirection introduced by the alias table that
# exists only in the augmented schema.
# ---------------------------------------------------------------------------

# Human-readable names exactly as they appear in the narrative question.
ALIAS_KBW = "KBW Bank Index"
ALIAS_SP_FIN = "S&P Financial Index"

# The annual report frames the comparison as the "five-year cumulative return"
# beginning with a $100 investment on 31-Dec-2012.  Year 0 → 2012, therefore
# year 5 → 2015.
TARGET_YEAR = 2015


def compute_ratio() -> str:
    """Compute the KBW-to-S&P-Financial performance ratio for TARGET_YEAR.

    Returns
    -------
    str
        The ratio rounded to three decimal places, as required by the tests.
    """

    # 1) Resolve human aliases → internal `index_id` values.
    kbw_id = get_index_id_from_alias(ALIAS_KBW)
    sp_fin_id = get_index_id_from_alias(ALIAS_SP_FIN)

    if kbw_id is None:
        raise ValueError(f"Alias '{ALIAS_KBW}' could not be resolved in the DB.")
    if sp_fin_id is None:
        raise ValueError(f"Alias '{ALIAS_SP_FIN}' could not be resolved in the DB.")

    # 2) Fetch the cumulative return values for the target calendar year.
    kbw_value = get_yearly_value(kbw_id, TARGET_YEAR)
    sp_fin_value = get_yearly_value(sp_fin_id, TARGET_YEAR)

    # 3) Ratio & rounding.
    ratio = kbw_value / sp_fin_value
    return f"{ratio:.3f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written"
    )
    args = parser.parse_args()

    answer = compute_ratio()

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
