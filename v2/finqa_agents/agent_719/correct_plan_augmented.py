import argparse
from tools_augmented import (
    resolve_metric_alias,
    list_metric_value_ids,
    get_value_and_unit_by_id,
)

def highest_dividend_yield(start_year: int = 2016, end_year: int = 2018) -> str:
    """Compute the highest *annual* dividend-yield between the two years (inclusive).

    The function purposely composes several tools from `tools_augmented` to
    mirror the multi-hop reasoning that an agent is expected to perform.
    """
    # ------------------------------------------------------------------
    # 1. Translate the human-readable name to the canonical metric ID.
    # ------------------------------------------------------------------
    metric_id = resolve_metric_alias("dividend_yield")

    # ------------------------------------------------------------------
    # 2. Obtain the *row IDs* for annual observations in the year range.
    # ------------------------------------------------------------------
    value_row_ids = list_metric_value_ids(
        metric_id, start_year, end_year, time_frame="annual"
    )
    if not value_row_ids:
        raise RuntimeError("No annual dividend-yield rows found for the requested range.")

    # ------------------------------------------------------------------
    # 3. Retrieve the numeric value for each row.
    # ------------------------------------------------------------------
    values = []
    for vid in value_row_ids:
        val, unit = get_value_and_unit_by_id(vid)
        # Guard-rail: ensure the unit is the expected percentage sign.
        if unit != "%":
            raise ValueError(f"Unexpected unit '{unit}' for dividend_yield row id={vid}.")
        values.append(val)

    # ------------------------------------------------------------------
    # 4. Compute the maximum and format it as a percentage with 3-decimals.
    # ------------------------------------------------------------------
    highest = max(values)
    return f"{highest:.3f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the highest dividend yield for 2016-2018 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    answer = highest_dividend_yield()

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()