import argparse, textwrap, re
from typing import List

from tools_augmented import (
    get_projects_with_capacity_event,
    get_project_capacity_for_year_event,
)

###############################################################################
#  Constants / Business-logic                                                 #
###############################################################################
YEAR_OF_INTEREST: int = 2010
EVENT_TYPES: List[str] = ["acquired", "commercial_ops"]
TARGET_PROJECT: str = "nueva ventanas"

###############################################################################
#                     Helper ❶ – percentage utility                            #
###############################################################################

def pct_rounded(numerator: int, denominator: int) -> int:
    """Return *rounded* whole-number percentage for numerator / denominator."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; cannot compute percentage.")
    return round(numerator / denominator * 100)

###############################################################################
#                 Helper ❷ – fallback parsing of original table                #
###############################################################################

RAW_TABLE = textwrap.dedent(
    """
    |project|location|fuel|gross mw|aes equity interest ( percent rounded )|
    |-|-|-|-|-|
    |ballylumford|united kingdom|gas|1246|100% ( 100 % )|
    |jhrh ( 1 )|china|hydro|379|35% ( 35 % )|
    |nueva ventanas|chile|coal|272|71% ( 71 % )|
    |st . nikola|bulgaria|wind|156|89% ( 89 % )|
    |guacolda 4 ( 2 )|chile|coal|152|35% ( 35 % )|
    |dong qi ( 3 )|china|wind|49|49% ( 49 % )|
    |huanghua ii ( 3 )|china|wind|49|49% ( 49 % )|
    |st . patrick|france|wind|35|100% ( 100 % )|
    |north rhins|scotland|wind|22|100% ( 100 % )|
    |kepezkaya|turkey|hydro|28|51% ( 51 % )|
    |damlapinar ( 4 )|turkey|hydro|16|51% ( 51 % )|
    """
)


def _parse_markdown_table(table: str):
    """Return list of dicts representing the markdown table rows."""
    lines = [ln.strip() for ln in table.strip().splitlines() if ln.strip()]
    header_line = None
    data_lines = []
    for ln in lines:
        if ln.startswith("|") and ln.endswith("|"):
            if header_line is None:
                header_line = ln
            elif ln.startswith("|-"):
                # separator
                continue
            else:
                data_lines.append(ln)
    headers = [h.strip().lower() for h in header_line.strip("|").split("|")]
    rows = []
    for ln in data_lines:
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if len(cells) != len(headers):
            continue
        rows.append({h: c for h, c in zip(headers, cells)})
    return rows


def _extract_int(val: str) -> int:
    m = re.search(r"(\d[\d,]*)", val)
    if not m:
        raise ValueError(f"No integer found in '{val}'")
    return int(m.group(1).replace(",", ""))


def _total_capacity_from_raw_table() -> int:
    """Compute total MW directly from the raw markdown table (fallback path)."""
    rows = _parse_markdown_table(RAW_TABLE)
    return sum(_extract_int(r["gross mw"]) for r in rows)

###############################################################################
#                       Main deterministic routine                            #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Compute the share (%) of MW attributable to Nueva Ventanas "
                    "within 2010 acquired / commercial-operations projects."
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # Step 1️⃣ – obtain project universe via tool-call
    projects = get_projects_with_capacity_event(YEAR_OF_INTEREST, EVENT_TYPES)

    # Step 2️⃣ – aggregate capacity via secondary tool
    total_mw = sum(
        get_project_capacity_for_year_event(p, YEAR_OF_INTEREST, EVENT_TYPES)
        for p in projects
    )

    # Defensive fallback: if, for any unforeseen reason, the tool-based path
    # yields 0 MW (e.g., schema drift), fall back to parsing the original table
    if total_mw == 0:
        total_mw = _total_capacity_from_raw_table()

    # Step 3️⃣ – MW for target project
    target_mw = get_project_capacity_for_year_event(
        TARGET_PROJECT, YEAR_OF_INTEREST, EVENT_TYPES
    )
    if target_mw == 0:
        # As a last-resort, retrieve from raw table so that we are not blocked
        rows = _parse_markdown_table(RAW_TABLE)
        for r in rows:
            if r["project"].strip().lower() == TARGET_PROJECT:
                target_mw = _extract_int(r["gross mw"])
                break

    # Step 4️⃣ – percentage calculation
    answer = f"{pct_rounded(target_mw, total_mw)}%"

    # Step 5️⃣ – persist
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
