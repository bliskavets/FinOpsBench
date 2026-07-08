import re
import argparse
from pathlib import Path

def extract_number(pattern: str, text: str) -> float:
    """Return the first captured floating-point number for pattern from text."""
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    return float(match.group(1))


def compute_total_parent_guarantees_2016(scenario: str) -> float:
    """Parse the scenario text and add the 2016 lease and credit guarantees."""
    # Pattern 1 – lease obligations
    lease_pattern = r"parent company guarantees on lease obligations was \$\s*([0-9]+(?:\.[0-9]+)?)"
    lease_2016 = extract_number(lease_pattern, scenario)

    # Pattern 2 – credit facilities
    credit_pattern = r"parent company guarantees primarily relating to credit facilities was \$\s*([0-9]+(?:\.[0-9]+)?)"
    credit_2016 = extract_number(credit_pattern, scenario)

    return lease_2016 + credit_2016


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to save the answer")
    args = parser.parse_args()

    # Scenario text (the agent will not see the table, but we can hard-code it here for the initial solution)
    scenario_text = (
        "notes to consolidated financial statements 2013 ( continued ) ( amounts in millions , except per share amounts ) "
        "guarantees we have guaranteed certain obligations of our subsidiaries relating principally to operating leases and credit facilities of certain subsidiaries . "
        "the amount of parent company guarantees on lease obligations was $ 857.3 and $ 619.4 as of december 31 , 2016 and 2015 , respectively , "
        "and the amount of parent company guarantees primarily relating to credit facilities was $ 395.6 and $ 336.5 as of december 31 , 2016 and 2015 , respectively ."
    )

    total_2016 = compute_total_parent_guarantees_2016(scenario_text)

    # Write answer as string
    Path(args.output).write_text(str(total_2016))


if __name__ == "__main__":
    main()