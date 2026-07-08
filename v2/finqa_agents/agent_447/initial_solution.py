import argparse
import re
import sys
from pathlib import Path


def extract_avg_exposure(text: str) -> float:
    """Pull the *three-year avg exposure* figure for 2017 (in billions)."""
    # Example sentence (present in the scenario text):
    # "The three year avg exposure was $ 29.0 billion and $ 31.1 billion at
    #  december 31 , 2017 and 2016 , respectively ..."
    pattern = re.compile(
        r"avg exposure[^$]*\$\s*([\d\.]+)\s*billion[^0-9]*2017",
        re.IGNORECASE,
    )
    m = pattern.search(text)
    if not m:
        raise ValueError("Average exposure figure for 2017 not found")
    return float(m.group(1))


def extract_derivative_receivables(text: str) -> float:
    """Pull *derivative receivables, net of all collateral* for 2017 (billions)."""
    # Example snippet in the scenario text:
    # "... compared with derivative receivables , net of all collateral , of
    #   $ 40.4 billion and $ 41.4 billion at december 31 , 2017 and 2016 , respectively."
    pattern = re.compile(
        r"derivative receivables[^\.]*net of all collateral[^$]*\$\s*([\d\.]+)\s*billion[^0-9]*2017",
        re.IGNORECASE,
    )
    m = pattern.search(text)
    if not m:
        raise ValueError("Derivative receivables (net of all collateral) for 2017 not found")
    return float(m.group(1))


def calculate_percentage(avg: float, receivables: float) -> str:
    """Return the percentage (rounded to nearest whole number) as a string w/ % sign."""
    percent = round(avg / receivables * 100)
    return f"{percent}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Minimal slice of the scenario text that contains the required nums.
    # ------------------------------------------------------------------
    scenario_text = (
        "management 2019s discussion and analysis … the three year avg exposure was "
        "$ 29.0 billion and $ 31.1 billion at december 31 , 2017 and 2016 , respectively , "
        "compared with derivative receivables , net of all collateral , of $ 40.4 billion "
        "and $ 41.4 billion at december 31 , 2017 and 2016 , respectively ."
    )

    try:
        avg_exposure_2017 = extract_avg_exposure(scenario_text)
        receivables_2017 = extract_derivative_receivables(scenario_text)
        answer = calculate_percentage(avg_exposure_2017, receivables_2017)
    except ValueError as err:
        print(f"Error extracting data: {err}", file=sys.stderr)
        sys.exit(1)

    # Write the answer to the requested output path
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
