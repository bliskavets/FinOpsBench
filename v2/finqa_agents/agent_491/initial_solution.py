import re
import argparse

# -----------------------------------------------------------------------------
# Scenario narrative (truncated to what is strictly needed for the calculation)
# -----------------------------------------------------------------------------
SCENARIO_TEXT = """
news corporation notes to the consolidated financial statements as of june 30 , 2016 , the company had income tax net operating loss carryforwards ( nols ) ( gross , net of uncertain tax benefits ) , in various jurisdictions as follows : jurisdiction expiration amount ( in millions ) .
utilization of the nols is dependent on generating sufficient taxable income from our operations in each of the respective jurisdictions to which the nols relate , while taking into account limitations and/or restrictions on our ability to use them .
...
as of june 30 , 2016 , the company had approximately $ 26 million of u.s .
federal tax credit carryforward which includes $ 22 million of foreign tax credits and $ 4 million of research & development credits which begin to expire in 2025 and 2036 , respectively .
as of june 30 , 2016 , the company had approximately $ 5 million of non-u.s . tax credit carryforwards which expire in various amounts beginning in 2025 and $ 8 million of state tax credit carryforwards ( net of u.s .
federal benefit ) , of which the balance can be carried forward indefinitely .
"""

TABLE_TEXT = """
|jurisdiction|expiration|amount ( in millions )|
|-|-|-|
|u.s . federal|2021 to 2036|$ 858|
|u.s . states|various|581|
|australia|indefinite|452|
|u.k .|indefinite|134|
|other foreign|various|346|
"""

# -----------------------------------------------------------------------------
# Helper utilities
# -----------------------------------------------------------------------------

def _normalize(text: str) -> str:
    """Lower-case & strip spaces/periods for lenient comparisons."""
    return text.lower().replace(" ", "").replace(".", "")


def extract_amount_from_table(table: str, jurisdiction_key: str) -> float:
    """Return the numeric amount (in millions) for the requested jurisdiction."""
    target = _normalize(jurisdiction_key)
    for line in table.splitlines():
        if line.strip().startswith("|"):
            cells = [c.strip() for c in line.split("|") if c.strip()]
            if not cells:
                continue
            juris_norm = _normalize(cells[0])
            if juris_norm == target:
                amt_txt = cells[-1].replace("$", "").replace(",", "").strip()
                return float(amt_txt)
    raise ValueError(f"Jurisdiction '{jurisdiction_key}' not found in table.")


def extract_credit_value(keyword: str, text: str) -> float:
    """Locate "$ n million" that occurs within ±100 chars of *keyword*.

    The narrative sometimes inserts periods (e.g., "non-u.s .") which can break
    naive sentence tokenisation.  Therefore we run a sliding-window regex over
    the *entire* disclosure instead of splitting into sentences.
    """
    keyword_lc = keyword.lower()
    # Find every "$ 123 million" occurrence.
    for m in re.finditer(r"\$\s*([\d\.]+)\s*million", text, flags=re.I):
        start, end = m.span()
        window = text[max(0, start - 100) : min(len(text), end + 100)].lower()
        if keyword_lc in window:
            return float(m.group(1))
    raise ValueError(f"Figure for '{keyword}' not found in scenario text.")

# -----------------------------------------------------------------------------
# Core computation
# -----------------------------------------------------------------------------

def compute_ratio() -> str:
    """Calculate the ratio of U.S. federal NOLs to U.S. state NOLs (adjusted)."""
    # 1️⃣  Gross NOL amounts from the table (in millions).
    us_federal_nol = extract_amount_from_table(TABLE_TEXT, "u.s . federal")  # 858
    us_states_nol_gross = extract_amount_from_table(TABLE_TEXT, "u.s . states")  # 581

    # 2️⃣  Credits that reduce the *states* amount.
    foreign_tax_credit = extract_credit_value("foreign tax credits", SCENARIO_TEXT)  # 22
    rnd_credit = extract_credit_value("research & development", SCENARIO_TEXT)       # 4
    non_us_credit = extract_credit_value("non-u.s . tax credit", SCENARIO_TEXT)      # 5
    state_credit = extract_credit_value("state tax credit", SCENARIO_TEXT)           # 8

    total_credits = foreign_tax_credit + rnd_credit + non_us_credit + state_credit  # 39

    # 3️⃣  Net state NOLs after credit reduction.
    us_states_nol_net = us_states_nol_gross - total_credits  # 581 – 39 = 542

    # 4️⃣  Ratio and formatting.
    ratio = us_federal_nol / us_states_nol_net  # 858 / 542 ≈ 1.5858 → 1.58
    return f"{ratio:.2f}"


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_ratio()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
