import sqlite3
from typing import Tuple, Optional

# ---------------------------------------------------------------------------
# CONFIGURATION --------------------------------------------------------------
# ---------------------------------------------------------------------------
# The augmented database is always created under this name by
# `synthetic_db_generator_augmented.py` unless the caller overrides it.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# INTERNAL HELPERS -----------------------------------------------------------
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Run a SQL query and return the first row (or None)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---------------------------------------------------------------------------
# TOOLS EXPOSED TO THE AGENT -------------------------------------------------
# ---------------------------------------------------------------------------

# 1) CONTRACT & META INFORMATION -------------------------------------------

def find_contract_id(contract_name: str) -> int:
    """
    Return the internal identifier used in the database for a given contract
    (derivative) name.  The lookup is case-insensitive.

    Parameters
    ----------
    contract_name : str
        The full contract name, e.g. "interest rate swaps".

    Returns
    -------
    int
        The numeric primary-key identifier for the contract.
    """
    row = _fetch_one(
        """
        SELECT id FROM contracts WHERE name = ? COLLATE NOCASE;
        """,
        (contract_name,),
    )
    if row is None:
        raise ValueError(f"No contract found with name '{contract_name}'.")
    return row[0]


# 2) BALANCES ---------------------------------------------------------------

def get_balance_record(contract_id: int, year: int) -> Tuple[int, str]:
    """
    Retrieve the raw balance amount *as stored* plus its unit code
    (e.g. THOUSANDS, MILLIONS) for a given contract and fiscal year.

    Parameters
    ----------
    contract_id : int
        The primary key obtained from `find_contract_id`.
    year : int
        Four-digit year (e.g. 2009).

    Returns
    -------
    (int, str)
        A pair of the numerical amount and its `unit_code`.
    """
    row = _fetch_one(
        """
        SELECT balance_amount, unit_code
        FROM balances
        WHERE contract_id = ? AND year = ?;
        """,
        (contract_id, year),
    )
    if row is None:
        raise ValueError(
            f"Balance not found for contract_id={contract_id} in year={year}."
        )
    return row  # (balance_amount, unit_code)


# 3) UNIT CONVERSION --------------------------------------------------------

def get_unit_multiplier(unit_code: str) -> int:
    """
    Given a unit code such as "ONES", "THOUSANDS" or "MILLIONS", return the
    integer multiplier that converts the stored amount to plain dollars.

    Example: unit_code == "THOUSANDS"  ->  multiplier == 1_000
    """
    row = _fetch_one(
        "SELECT multiplier FROM unit_scales WHERE unit_code = ?;",
        (unit_code,),
    )
    if row is None:
        raise ValueError(f"Unknown unit code '{unit_code}'.")
    return row[0]


def convert_to_dollars(amount: int, unit_code: str) -> int:
    """
    Convert a stored `amount` together with its `unit_code` into *absolute
    dollars* by applying the multiplier.
    """
    multiplier = get_unit_multiplier(unit_code)
    return amount * multiplier


# 4) BASIC ARITHMETIC -------------------------------------------------------

def subtract(value_a: int, value_b: int) -> int:
    """Return the algebraic difference `value_a - value_b`."""
    return value_a - value_b


def divide(value: int, divisor: int) -> float:
    """Return value / divisor as a float (helper – may or may not be useful)."""
    if divisor == 0:
        raise ZeroDivisionError("Cannot divide by zero.")
    return value / divisor


# 5) MISCELLANEOUS / DISTRACTION TOOLS -------------------------------------

def get_currency_symbol(currency_code: str) -> str:
    """Return the symbol (e.g. "$", "€") for a given ISO currency code."""
    row = _fetch_one(
        "SELECT symbol FROM currencies WHERE currency_code = ?;",
        (currency_code,),
    )
    if row is None:
        raise ValueError(f"Currency '{currency_code}' not found in database.")
    return row[0]
