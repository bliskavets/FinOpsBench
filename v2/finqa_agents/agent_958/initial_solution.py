import argparse

def compute_five_year_return(initial_value: float, final_value: float) -> str:
    """Compute percentage return rounded to 2 decimals formatted with % sign."""
    if initial_value == 0:
        raise ValueError("Initial value cannot be zero when computing return.")
    pct_return = (final_value - initial_value) / initial_value * 100
    # We want exactly two decimal places as appears in the report (e.g., 64.15%)
    return f"{pct_return:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the 5-year return of the S&P Financial Index from the provided scenario.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    # The relevant data extracted from the scenario's table.
    # According to the scenario, investments started at $100 on 12/31/2010.
    # The table provides the value for each subsequent year including 2015.
    s_and_p_financial_index_values = {
        2010: 100.00,
        2011: 82.94,
        2012: 106.78,
        2013: 144.79,
        2014: 166.76,
        2015: 164.15,
    }

    initial_value = s_and_p_financial_index_values[2010]
    final_value = s_and_p_financial_index_values[2015]

    answer = compute_five_year_return(initial_value, final_value)

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()