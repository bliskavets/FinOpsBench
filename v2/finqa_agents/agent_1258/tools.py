import sqlite3
from pathlib import Path
from typing import Optional

# -----------------------------------------------------------------------------
# Helper (private) utilities – NOT exposed as tools to the agent
# -----------------------------------------------------------------------------
_DEFAULT_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

def _fetch_amount(year: int, line_item: str, db_path: Optional[Path] = None) -> int:
    """Internal helper – get raw amount (in millions) for a given year/line item."""
    db_file = db_path or _DEFAULT_DB_PATH
    if not db_file.exists():
        raise FileNotFoundError(
            f"Synthetic database not found at {db_file.resolve()}. "
            "Run synthetic_db_generator.py first."
        )
    conn = sqlite3.connect(db_file)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_million
        FROM financial_data
        WHERE year = ? AND line_item = ?
        """,
        (year, line_item),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data for {line_item} in {year} in the synthetic DB.")
    return int(row[0])

# -----------------------------------------------------------------------------
# TOOLS – these functions will be registered with the agent
# -----------------------------------------------------------------------------

def get_amount_for_line_item(year: int, line_item: str) -> int:
    """Retrieve the reported amount (in millions of USD) for a specific line item in a given year."""
    return _fetch_amount(year, line_item)


def calculate_year_over_year_change(line_item: str, base_year: int, comparison_year: int) -> int:
    """Calculate the change in a line item between two years.

    The result is (amount in comparison_year) – (amount in base_year).
    Positive means an increase, negative means a decrease.
    """
    amount_base = _fetch_amount(base_year, line_item)
    amount_comp = _fetch_amount(comparison_year, line_item)
    return amount_comp - amount_base


def determine_cfo_effect_from_receivables_change(base_year: int, comparison_year: int) -> int:
    """Determine the impact on Cash Flow from Operating activities (CFO) driven by the change
    in Receivables between two years.

    Accounting logic:
        • An increase in receivables consumes cash (negative impact on CFO).
        • A decrease in receivables releases cash (positive impact on CFO).

    Therefore, the CFO effect is simply the negative of the year-over-year change
    in the Receivables balance.
    """
    change = calculate_year_over_year_change("Receivables", base_year, comparison_year)
    return -change
