import argparse
import re

SCENARIO_TEXT = """
changes in the benchmark index component of the 10-year treasury yield .
... (omitted for brevity in this docstring) ...
revenues included $ 100 million and $ 243 million and net earnings included $ 10 million , anrr d $ 31 million , respectively , of unfavorable foreign currency impact during 2016 and 2015 resulting from a stronger u.s .
... (rest of scenario) ...
"""

# The core idea:
# The sentence says revenues included $100m and $243m (for 2016 and 2015) and
# net earnings included $10m and $31m (for 2016 and 2015) of unfavorable FX impact.
# Operating expense impact can be derived as Revenue impact - Net earnings impact.
# Thus for 2015 it is 243 - 31 = 212.


def extract_millions(pattern: str, text: str):
    """Extract list of integer million values (without the $ and 'million') using regex pattern."""
    matches = re.findall(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    values = []
    for match in matches:
        if isinstance(match, tuple):
            for m in match:
                if m:
                    values.append(int(m.replace(",", "")))
        else:
            values.append(int(match.replace(",", "")))
    return values


def compute_unfavorable_fx_operating_expense_2015(text: str) -> int:
    # Extract the sentence that contains the revenues and net earnings impacts.
    # Pattern to capture two revenue numbers (first for 2016, second for 2015)
    revenue_pattern = r"revenues included\s*\$\s*([0-9,]+)\s*million\s*and\s*\$\s*([0-9,]+)\s*million"
    revenue_values = extract_millions(revenue_pattern, text)
    if len(revenue_values) < 2:
        raise ValueError("Could not extract revenue FX impact values for 2016 and 2015.")

    # Pattern to capture two net earnings numbers (first for 2016, second for 2015)
    net_pattern = r"net earnings included\s*\$\s*([0-9,]+)\s*million[^$]*?\$\s*([0-9,]+)\s*million"
    net_values = extract_millions(net_pattern, text)
    if len(net_values) < 2:
        raise ValueError("Could not extract net earnings FX impact values for 2016 and 2015.")

    # According to wording, the first number corresponds to 2016, second to 2015
    revenue_2015 = revenue_values[1]
    net_earnings_2015 = net_values[1]

    # Operating expenses impact is the difference between revenue impact and net earnings impact
    operating_expense_impact_2015 = revenue_2015 - net_earnings_2015
    return operating_expense_impact_2015


def main():
    parser = argparse.ArgumentParser(description="Compute unfavorable FX impact in operating expenses for 2015.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    result_value = compute_unfavorable_fx_operating_expense_2015(SCENARIO_TEXT)

    # Write result as string
    with open(args.output, "w") as f:
        f.write(str(result_value))


if __name__ == "__main__":
    main()
