import argparse

from tools_augmented import (
    find_region_id_by_keyword,
    get_audited_annual_spread,
    compute_difference,
    format_as_currency,
)

def main(output_path: str):
    """Derive the difference between the 2008 audited crack spreads for the
    Chicago and U.S. Gulf Coast LLS 6-3-2-1 markets using only the public tools.
    """

    # ------------------------------------------------------------------
    # 1. Map textual clues to internal region identifiers (adds indirection).
    # ------------------------------------------------------------------
    chicago_region_id = find_region_id_by_keyword("chicago")
    gulf_region_id = find_region_id_by_keyword("gulf coast")

    # ------------------------------------------------------------------
    # 2. Retrieve audited annual crack-spread figures for the target year.
    # ------------------------------------------------------------------
    chicago_spread_2008 = get_audited_annual_spread(chicago_region_id, 2008)
    gulf_spread_2008 = get_audited_annual_spread(gulf_region_id, 2008)

    # ------------------------------------------------------------------
    # 3. Compute Chicago minus Gulf Coast difference and format as currency.
    # ------------------------------------------------------------------
    difference_val = compute_difference(chicago_spread_2008, gulf_spread_2008)
    answer_text = format_as_currency(difference_val)

    # ------------------------------------------------------------------
    # 4. Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(output_path, "w") as f:
        f.write(answer_text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute crack-spread difference using augmented tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    main(args.output)
