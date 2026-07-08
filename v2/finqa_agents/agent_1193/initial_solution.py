import argparse
import re
from typing import List

def extract_2019_expense(text: str) -> float:
    """Return the 2019 rental expense (in million USD) from the scenario description."""
    pattern = re.compile(r"total\s+rental\s+expense[^$]*\$\s*([0-9]+(?:\.[0-9]+)?)\s*million\s+in\s+fiscal\s+2019",
                         re.IGNORECASE)
    m = pattern.search(text)
    if not m:
        raise ValueError("Could not locate 2019 rental expense in scenario text")
    return float(m.group(1))


def _clean_amount(amount_str: str) -> float:
    """Helper to convert a cell value such as '$ 79,789' to *numeric* **millions**."""
    amount_str = amount_str.replace("$", "").replace(",", "").strip()
    if not amount_str:
        raise ValueError("Empty amount")
    number = float(amount_str)
    # the table lists values in *thousands* of dollars – convert to millions
    if number > 1000:
        number /= 1000.0
    return number


def parse_markdown_table(table_md: str) -> List[List[str]]:
    """Parse a 2-column markdown table into a list of rows (each row is list[str])."""
    lines = [ln.strip() for ln in table_md.splitlines() if ln.strip()]
    # Drop header (1st) and separator (2nd) – then split remaining rows
    body_lines = lines[2:]
    rows: List[List[str]] = []
    for line in body_lines:
        if not line.startswith("|"):
            continue
        parts = [p.strip() for p in line.strip("|").split("|")]
        rows.append(parts)
    return rows


def extract_2020_commitment(table_md: str) -> float:
    """Return the 2020 operating-lease minimum payment, in *millions* of USD."""
    rows = parse_markdown_table(table_md)
    for fy, amount in rows:
        if fy == "2020":
            return _clean_amount(amount)
    raise ValueError("2020 commitment not found in table")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # --- Scenario excerpt (the agent will eventually read it from the prompt) ---
    scenario_text = (
        "lease commitments the company leases certain land , facilities , equipment and software under various operating leases that expire at various dates through 2057 . "
        "the lease agreements frequently include renewal and escalation clauses and require the company to pay taxes , insurance and maintenance costs . "
        "total rental expense under operating leases was approximately $ 92.3 million in fiscal 2019 , $ 84.9 million in fiscal 2018 and $ 58.8 million in fiscal 2017 ."
    )

    # --- Markdown table with future minimum lease payments ---
    table_md = (
        "|fiscal years|operating leases|\n"
        "|-|-|\n"
        "|2020|$ 79789|\n"
        "|2021|67993|\n"
        "|2022|40338|\n"
        "|2023|37673|\n"
        "|2024|32757|\n"
        "|later years|190171|\n"
        "|total|$ 448721|\n"
    )

    expense_2019_mn = extract_2019_expense(scenario_text)  # 92.3
    commitment_2020_mn = extract_2020_commitment(table_md)  # 79.789

    pct_change = (commitment_2020_mn - expense_2019_mn) / expense_2019_mn * 100
    pct_change_rounded = round(pct_change, 1)

    answer = f"{pct_change_rounded}%"
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
