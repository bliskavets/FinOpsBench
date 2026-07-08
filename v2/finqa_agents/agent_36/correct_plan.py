import argparse

# Import the tools that were purposely created for the agent
from tools import (
    get_net_reserves,
    calculate_percentage_change,
    round_to_half_percent,
    format_percentage,
)


def main():
    """Compute the percentage change in net reserves from 2011 to 2012."""
    parser = argparse.ArgumentParser(
        description="Solve the question: As of Dec 31 2012 what was the percentage change in net reserves from 2011?"
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Retrieve the relevant net-reserve figures (in millions USD)
    # ------------------------------------------------------------------
    net_2012 = get_net_reserves(2012)
    net_2011 = get_net_reserves(2011)

    # ------------------------------------------------------------------
    # Step-2: Calculate the raw percentage change between the two years
    # ------------------------------------------------------------------
    raw_pct_change = calculate_percentage_change(net_2012, net_2011)

    # ------------------------------------------------------------------
    # Step-3: Round to the nearest 0.5-percentage point, per company policy
    # ------------------------------------------------------------------
    rounded_pct_change = round_to_half_percent(raw_pct_change)

    # ------------------------------------------------------------------
    # Step-4: Format the result as a string with one decimal place + "%"
    # ------------------------------------------------------------------
    answer = format_percentage(rounded_pct_change)

    # ------------------------------------------------------------------
    # Step-5: Persist the answer for downstream evaluation
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()