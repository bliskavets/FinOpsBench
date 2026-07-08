import argparse


def extract_values():
    """Return (value_2016, value_2015) taken from the hard-coded table snippet.

    In the real benchmark the agent will *not* be given the table, but here in
    the *ground-truth* script we *embed* the snippet so that we can deterministi-
    cally derive the answer without any manual hard-coding.
    """

    table = """
    ||2016|2015|
    |-| -| -|
    |trade receivables 2014 billed|$ 1452|$ 1546|
    |trade receivables 2014 unbilled|228|201|
    |total trade receivables|1680|1747|
    |allowance for doubtful accounts|-41 ( 41 )|-16 ( 16 )|
    |total trade receivables net|$ 1639|$ 1731|
    """

    # Go through each non-empty line, keep the one that **starts** with the row
    # label we care about (case-insensitive, strip the leading pipe and spaces).
    target_row = None
    for raw_line in table.splitlines():
        line = raw_line.strip()
        if not line or not line.startswith("|"):
            continue
        # Remove the leading pipe and excess whitespace for comparison
        label = line.lstrip("|").strip().lower()
        if label.startswith("total trade receivables net".lower()):
            target_row = line
            break

    if target_row is None:
        raise RuntimeError("Could not locate the 'total trade receivables net' row in the table text.")

    # target_row looks like:  |total trade receivables net|$ 1639|$ 1731|
    parts = [p.strip() for p in target_row.split("|") if p.strip()]
    # parts = ["total trade receivables net", "$ 1639", "$ 1731"]
    if len(parts) < 3:
        raise RuntimeError("Unexpected table row format while extracting numbers.")

    def _to_int(cell: str) -> int:
        # Remove currency symbols, commas, parentheses, etc., then cast to int.
        cleaned = (
            cell.replace("$", "")
            .replace(",", "")
            .split()[0]  # drop anything after the numeric portion
        )
        return int(cleaned)

    value_2016 = _to_int(parts[1])
    value_2015 = _to_int(parts[2])
    return value_2016, value_2015


def compute_percentage_change(new: int, old: int) -> float:
    """Return percentage change, e.g. -5.31 for a ~5.31% decline."""
    return (new - old) / old * 100.0


def format_percentage(val: float) -> str:
    # Round to the nearest whole percent and append % sign.  Negative numbers
    # should keep their minus sign, positives should *not* be prefixed with '+'.
    rounded = int(round(val))
    return f"{rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Compute % change in total trade receivables net from 2015 to 2016.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    value_2016, value_2015 = extract_values()
    pct = compute_percentage_change(value_2016, value_2015)
    answer = format_percentage(pct)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
