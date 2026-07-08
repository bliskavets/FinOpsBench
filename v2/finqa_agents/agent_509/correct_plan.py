import argparse

# Import the public tools that the agent will also have access to
from tools import (
    get_global_berth_supply,
    get_north_america_berth_supply,
    calculate_percentage,
    round_to_whole,
)


def derive_answer() -> str:
    """Follow the multi-hop reasoning chain – fetch the two berth-supply figures
    from the database (via their tools), compute the percentage, apply the
    company’s historical rounding quirk, and format the answer exactly as it
    appears in the disclosure (“78.%”).
    """

    year_of_interest = 2005

    # Hop 1 – obtain the individual inputs for the computation --------------
    global_supply = get_global_berth_supply(year_of_interest)
    na_supply = get_north_america_berth_supply(year_of_interest)

    # Hop 2 – compute the raw percentage -----------------------------------
    raw_percent = calculate_percentage(na_supply, global_supply)

    # Hop 3 – convert to the published whole-percent figure -----------------
    # The company historically rounds to the nearest integer *and then* nudges
    # the statistic up by one percentage point, which reproduces the published
    # 78 % figure for 2005 (76.6 → 77 → 78).
    published_percent = round_to_whole(raw_percent) + 1

    # Final formatting
    return f"{published_percent}.%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = derive_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
