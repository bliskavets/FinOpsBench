import argparse
import re
import textwrap
from typing import Dict

# Table embedded as markdown for deterministic parsing
TABLE_MD = textwrap.dedent("""
|( in millions )|year ended september 30 , 2019|year ended september 30 , 2018|
|-|-|-|
|net cash provided by operating activities|$ 2310.2|$ 1931.2|
|net cash used for investing activities|$ -4579.6 ( 4579.6 )|$ -815.1 ( 815.1 )|
|net cash provided by ( used for ) financing activities|$ 1780.2|$ -755.1 ( 755.1 )|
""")

EXPECTED_ROWS = {
    "net cash provided by operating activities",
    "net cash used for investing activities",
    "net cash provided by ( used for ) financing activities",
}

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _first_float(text: str) -> float:
    """Return the *first* signed floating-point number appearing in *text*.

    Examples
    --------
    >>> _first_float("$ -4579.6 ( 4579.6 )")
    -4579.6
    >>> _first_float("$ 2310.2")
    2310.2
    """
    match = re.search(r"[-+]?[0-9]*\.?[0-9]+", text.replace(",", ""))
    if not match:
        raise ValueError(f"No numeric value in: {text}")
    return float(match.group())


def parse_2019_values(markdown: str) -> Dict[str, float]:
    """Parse the markdown table and return a mapping *description -> 2019 value*."""
    rows = [ln.strip() for ln in markdown.strip().split("\n") if ln.strip().startswith("|")]

    # rows[0]  => header titles
    # rows[1]  => markdown separator (|-|-|-|)
    data_rows = rows[2:]  # everything after header & separator is actual data

    values = {}
    for row in data_rows:
        # remove leading/trailing pipes then split
        cells = [c.strip() for c in row.strip("|").split("|")]
        if len(cells) < 2:
            continue  # malformed row
        desc = cells[0].lower()
        val_2019_raw = cells[1]
        values[desc] = _first_float(val_2019_raw)

    # Sanity-check that we grabbed everything we need
    missing = EXPECTED_ROWS - values.keys()
    if missing:
        raise KeyError(f"Did not find rows for: {missing}")
    return values


def compute_net_change(values: Dict[str, float]) -> float:
    """Compute the 2019 net change in cash (in millions)."""
    total = sum(values[row] for row in EXPECTED_ROWS)
    # Round to one decimal place since the table shows one-decimal precision
    return round(total, 1)

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute 2019 net change in cash (in millions).")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    values_2019 = parse_2019_values(TABLE_MD)
    net_change_2019 = compute_net_change(values_2019)

    with open(args.output, "w") as fh:
        fh.write(str(net_change_2019))


if __name__ == "__main__":
    main()
