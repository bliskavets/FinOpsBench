import argparse, re, sys, textwrap

def extract_value(label: str, scenario: str) -> float:
    """Find the first occurrence of a number (could be with commas/parenthesis) on the
    markdown‐table row that starts with the provided label."""
    pattern = rf"\|\s*{re.escape(label)}\s*\|([^|]+)\|"  # capture the cell after label
    match = re.search(pattern, scenario, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find row for label: {label}")
    cell = match.group(1)
    # remove any parenthesis, commas, whitespace
    cell_clean = cell.replace("(", "-").replace(")", "").replace(",", "").strip()
    # find number (could be negative)
    num_match = re.search(r"-?\d+(?:\.\d+)?", cell_clean)
    if not num_match:
        raise ValueError(f"No numeric value found in cell for {label}: {cell}")
    return float(num_match.group(0))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Embedded scenario with markdown table (excerpt relevant for parsing)
    scenario = textwrap.dedent(
        """
        | |shares ( in thousands )|fair valueprice pershare*|
        |-|-|-|
        |non-vested performance awards at beginning of year|509|$ 59.36|
        |granted|180|77.33|
        |vested|-306 ( 306 )|58.94|
        |cancellations|-2 ( 2 )|69.23|
        |non-vested performance awards at end of year|381|68.13|
        """
    )

    begin = extract_value("non-vested performance awards at beginning of year", scenario)
    end = extract_value("non-vested performance awards at end of year", scenario)

    change_pct = (end - begin) / begin * 100.0
    # round to nearest integer to replicate presentation style (e.g., -25%)
    change_pct_rounded = round(change_pct)
    answer = f"{change_pct_rounded}%" if change_pct_rounded < 0 else f"+{change_pct_rounded}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()