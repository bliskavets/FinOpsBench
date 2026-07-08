import argparse

from tools import (
    get_total_real_estate_investments,
    get_total_assets_acquired,
    calculate_ratio,
    round_to_one_decimal,
)


def main():
    """Derive the required percentage using only the provided high-level tools."""
    parser = argparse.ArgumentParser(description="Compute answer using tool chain")
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Step 1 – pull the two necessary figures (two independent tool calls)
    total_re_investments = get_total_real_estate_investments()
    total_assets = get_total_assets_acquired()

    # Step 2 – compute the raw percentage (third tool call)
    raw_percentage = calculate_ratio(total_re_investments, total_assets)

    # Step 3 – round as required by the reporting convention (fourth tool call)
    rounded_percentage = round_to_one_decimal(raw_percentage)

    answer = f"{rounded_percentage}%"

    # Persist the answer so the evaluation harness can pick it up
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
