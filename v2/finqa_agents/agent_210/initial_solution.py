import argparse
import re
import textwrap

# -----------------------------------------------------------------------------
# Scenario description is **not** needed for the numeric calculation itself but
# is kept here for completeness.
# -----------------------------------------------------------------------------
SCENARIO_DESCRIPTION = textwrap.dedent(
    """
    majority of the increased tax position is attributable to temporary differences .
    ... (omitted for brevity) ...
    """
)

# Raw table exactly as provided in the prompt ----------------------------------------------------
TABLE_RAW = textwrap.dedent(
    """
    |balance at january 1 2012|$ 21579|
    |-|-|
    |increases in current period tax positions|2014|
    |decreases in current period tax positions|-2059 ( 2059 )|
    |balance at december 31 2012|$ 19520|
    |increases in current period tax positions|2014|
    |decreases in current period tax positions|-5965 ( 5965 )|
    |balance at december 31 2013|$ 13555|
    |increases in current period tax positions|2014|
    |decreases in current period tax positions|-3176 ( 3176 )|
    |balance at december 31 2014|$ 10379|
    """
)

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def parse_table(table_raw: str):
    """Convert the markdown-like table into a list of (key, value) tuples."""

    rows = []
    for line in table_raw.strip().splitlines():
        line = line.strip()
        # skip header / separator rows such as "|-|-|"
        if not line or line.startswith("|-"):
            continue
        parts = [p.strip() for p in line.split("|") if p.strip()]
        if len(parts) == 2:
            rows.append(tuple(parts))
    return rows


def build_year_mapping(rows):
    """Return a mapping {year: {"decrease": int, "balance": int}}."""

    year_info = {}
    last_balance_idx = -1  # index of the previous "balance at dec 31" row

    # 1️⃣  First gather all indices of year-end balance rows.
    balance_indices = []  # list of (idx, year)
    for idx, (key, value) in enumerate(rows):
        m = re.match(r"balance at december 31 (\d{4})", key.lower())
        if m:
            balance_indices.append((idx, int(m.group(1))))

    # 2️⃣  For each balance row, look *backwards* up to the previous balance row
    #     (or table start) to locate the corresponding "decrease" row.
    for i, (bal_idx, year) in enumerate(balance_indices):
        prev_bal_idx = balance_indices[i - 1][0] if i > 0 else -1
        decrease_val = None
        # Scan the slice (prev_bal_idx, bal_idx) for a decreases-row
        for j in range(prev_bal_idx + 1, bal_idx):
            key, val = rows[j]
            if key.lower().startswith("decreases in current period tax positions"):
                # Extract the first signed integer from the value string
                m_amt = re.search(r"-?\d+", val.replace(",", ""))
                if m_amt:
                    decrease_val = int(m_amt.group(0))
        # Extract balance amount from the balance row value string
        bal_str = rows[bal_idx][1]
        bal_amt = int(re.sub(r"[^0-9-]", "", bal_str))

        # Save to mapping
        if decrease_val is not None:
            year_info[year] = {"decrease": decrease_val, "balance": bal_amt}

    return year_info


def compute_ratio(decrease: int, balance: int) -> str:
    """Return a percentage string rounded to one decimal place (e.g., -30.6%)."""

    ratio = decrease / balance * 100.0  # decrease is negative, ratio keeps sign
    return f"{round(ratio, 1):.1f}%"


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    rows = parse_table(TABLE_RAW)
    year_data = build_year_mapping(rows)

    # We only need the numbers for 2014
    if 2014 not in year_data:
        raise ValueError("Data for 2014 not found in parsed table.")

    decrease_2014 = year_data[2014]["decrease"]
    balance_2014 = year_data[2014]["balance"]

    answer = compute_ratio(decrease_2014, balance_2014)

    # Persist answer
    with open(args.output, "w") as f_out:
        f_out.write(answer)

    # Print for manual runs
    print(answer)


if __name__ == "__main__":
    main()
