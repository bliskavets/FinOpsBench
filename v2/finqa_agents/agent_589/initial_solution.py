import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Financial statement table data for the year 2015 (in millions)
    # All figures are taken exactly from the disclosure reproduced in the scenario.
    year_2015_data = {
        "balance_at_jan_1": 384,
        "additions_current_year": 2,
        "additions_prior_years": 12,
        "reductions_prior_years": -7,  # negative because it decreases the balance
        "foreign_currency_translation": -3,
        "settlements": -17,
        "lapse_statute_limitations": -7,
    }

    # Check the reconciliation recreates the reported ending balance (364)
    computed_ending_with_settlements = (
        year_2015_data["balance_at_jan_1"]
        + year_2015_data["additions_current_year"]
        + year_2015_data["additions_prior_years"]
        + year_2015_data["reductions_prior_years"]
        + year_2015_data["foreign_currency_translation"]
        + year_2015_data["settlements"]
        + year_2015_data["lapse_statute_limitations"]
    )

    # Sanity-check (optional in production, but it documents the logic)
    assert computed_ending_with_settlements == 364, "Table reconstruction mismatch!"

    # Remove the effect of settlements: simply add back the settlements reduction.
    ending_without_settlements = computed_ending_with_settlements - year_2015_data["settlements"]
    # Since settlements is negative, subtracting it is equivalent to adding its absolute value.

    answer = str(ending_without_settlements)  # "381"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()