import argparse, re, textwrap

def extract_floating_rates(text: str):
    """Extract the floating rate notes for 2016 and 2017 from the scenario text.

    Returns (val_2016, val_2017) as integers (millions)."""
    # Remove new-lines to simplify regex
    flat = " ".join(text.split())

    # Regex looking for the two dollar amounts followed by "respectively"
    # Example fragment (flattened):
    # "... include floating rate notes totaling $ 126 million ( classified ... , and $ 96 million ( included ... ), respectively , ..."
    pattern = re.compile(r"floating rate notes totaling \$\s*([\d,]+)\s*million.*?,\s*and\s*\$\s*([\d,]+)\s*million.*?respectively", re.IGNORECASE)
    m = pattern.search(flat)
    if not m:
        raise ValueError("Could not locate floating rate note figures in scenario text.")
    val2016 = int(m.group(1).replace(",", ""))
    val2017 = int(m.group(2).replace(",", ""))
    return val2016, val2017


def compute_ratio(val2016: int, val2017: int) -> str:
    """Return the ratio rounded to two decimal places as a string."""
    if val2017 == 0:
        raise ZeroDivisionError("2017 floating rate note value is zero; cannot compute ratio")
    ratio = val2016 / val2017
    # Round to two decimals following standard rounding rules (like financial reporting)
    return f"{ratio:.2f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # Scenario description (taken verbatim from the prompt)
    scenario_description = textwrap.dedent("""
    long-term debt payments due in 2016 and 2017 include floating rate notes totaling $ 126 million ( classified as current portion of long-term debt ) , and $ 96 million ( included as a separate floating rate note in the long-term debt table ) , respectively , as a result of put provisions associated with these debt instruments .
    """)

    # Extract the numbers
    val2016, val2017 = extract_floating_rates(scenario_description)

    # Compute ratio
    answer = compute_ratio(val2016, val2017)

    # Write the answer
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
