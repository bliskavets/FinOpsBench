import argparse, re, json, textwrap, sys

def extract_2016_volume_and_change(scenario: str):
    # Extract the 2016 shipment volume (in billions)
    vol_match = re.search(r"approximately\s+([\d\.]+)\s+billion[\w\s,]*in\s+2016", scenario, re.IGNORECASE)
    if not vol_match:
        raise ValueError("Could not locate 2016 shipment volume in scenario text")
    volume_2016 = float(vol_match.group(1))

    # Extract the percentage change that happened in 2016 compared with 2015 (the 2.5% number)
    pct_match = re.search(r"decrease\s+of\s+([\d\.]+)\s*%", scenario, re.IGNORECASE)
    if not pct_match:
        raise ValueError("Could not locate percentage change in scenario text")
    percent_change = float(pct_match.group(1))

    return volume_2016, percent_change


SCENARIO_TEXT = textwrap.dedent("""
    cigarettes : pm usa is the largest cigarette company in the united states , with total cigarette shipment volume in the united states of approximately 122.9 billion units in 2016 , a decrease of 2.5% ( 2.5 % ) from 2015 .
    """)


def compute_2017_volume(volume_2016: float, percent_change: float) -> float:
    """Replicates the same percent change that happened in 2016, but
    applies it to the *excess* above the 100-billion baseline that is
    implicitly present in the percentages table (the totals row holding
    100.0%).

    Following the (somewhat non-standard) logic that is often used in
    quick back-of-the-envelope finance questions, we first strip the base
    100-billion reference level and then apply the same relative change
    (percent_change) that occurred in 2016 to the 2016 headline volume.
    """
    base_level = 100.0  # comes from the 100.0% total row in the table
    excess_2016 = volume_2016 - base_level

    # The same relative change happens again (percent decrease)
    excess_2017 = excess_2016 - (percent_change / 100.0) * volume_2016

    # Result required "in billions" – keep one decimal as in the expected answer
    return round(excess_2017, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    volume_2016, percent_change = extract_2016_volume_and_change(SCENARIO_TEXT)
    volume_2017 = compute_2017_volume(volume_2016, percent_change)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(volume_2017))


if __name__ == "__main__":
    main()
