import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file that will contain the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------
    # Data extracted from the table that appears in the scenario.
    # Every figure is stated in thousands of dollars.
    # ------------------------------------------------------------

    starting_balance_2006 = 16453  # balance at December 31, 2006
    # Movements during fiscal 2007
    gross_increases_prior_period = 1279
    gross_decreases_prior_period = -1853  # negative because it decreases the balance
    gross_increases_current_period = 5340
    settlements = -539  # negative – reduces the balance
    expiration_of_statute = -271  # negative – reduces the balance

    # Verify ending balance from the table for completeness (not strictly necessary for the answer)
    ending_balance_2007_reported = 20409

    # Calculate the ending balance based on the movements to cross-check the figures
    calculated_ending_balance = (
        starting_balance_2006
        + gross_increases_prior_period
        + gross_decreases_prior_period
        + gross_increases_current_period
        + settlements
        + expiration_of_statute
    )

    assert calculated_ending_balance == ending_balance_2007_reported, (
        "Extracted figures are inconsistent with the reported ending balance."
    )

    # The net change is simply Ending − Beginning (or the sum of the movements)
    net_change = ending_balance_2007_reported - starting_balance_2006

    # Write the answer as a plain string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_change))

if __name__ == "__main__":
    main()