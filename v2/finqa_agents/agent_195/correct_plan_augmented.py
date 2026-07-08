import argparse

from tools_augmented import (
    list_reporting_periods,
    get_total_combined_nol_billion,
    get_breakdown_amount_by_label,
    calculate_percentage,
)


def main(output_path: str):
    """Derive the required percentage (portion of NOL tied to employee stock-option
    losses relative to the combined total) for the 2010-12-31 reporting period and
    persist it to *output_path*.
    """
    target_date = "2010-12-31"

    # 1. Verify that the desired reporting period exists in the DB
    available_dates = list_reporting_periods()
    if target_date not in available_dates:
        raise ValueError(
            f"Expected reporting period {target_date} not found. Available periods: {available_dates}"
        )

    # 2. Fetch the combined (federal + state) NOL amount in billions
    total_nol_bil = get_total_combined_nol_billion(target_date)

    # 3. Fetch the amount attributable specifically to employee stock-option losses
    option_loss_bil = get_breakdown_amount_by_label(target_date, "stock_option_losses")

    # 4. Convert to whole-number percentage per business rule (nearest integer)
    percent_val = calculate_percentage(option_loss_bil, total_nol_bil)

    # 5. Write the answer in the expected format
    answer_str = f"{percent_val}%"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file for writing the final answer")
    args = parser.parse_args()
    main(args.output)
