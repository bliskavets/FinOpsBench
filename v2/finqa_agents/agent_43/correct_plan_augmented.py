import argparse

# Import the augmented tool-kit that forces multi-hop retrieval
from tools_augmented import (
    get_company_id,
    get_year_id,
    get_threshold_id,
    get_total_trading_days_by_ids,
    get_gain_days_above_threshold_by_ids,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Correct augmented plan – compute percentage of >$200m gain days"
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Map business terms to internal surrogate keys (one hop each)
    # ------------------------------------------------------------------
    company_name = "JPMorgan Chase & Co."
    fiscal_year = 2012
    threshold_millions = 200

    company_id = get_company_id(company_name)
    year_id = get_year_id(fiscal_year)
    threshold_id = get_threshold_id(threshold_millions)

    # ------------------------------------------------------------------
    # 2. Fetch the numerator and denominator via their dedicated tools
    # ------------------------------------------------------------------
    total_days = get_total_trading_days_by_ids(company_id, year_id)
    gain_days = get_gain_days_above_threshold_by_ids(company_id, year_id, threshold_id)

    # ------------------------------------------------------------------
    # 3. Compute the requested percentage string (one decimal place)
    # ------------------------------------------------------------------
    answer = calculate_percentage(gain_days, total_days, decimals=1)

    # ------------------------------------------------------------------
    # 4. Persist the result so that the harness can verify it
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
