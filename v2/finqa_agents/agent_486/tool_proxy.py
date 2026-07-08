from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the augmented‐finance helper functions as *smolagents* tools so that
`agent_runner.py` can import them via the global ``TOOLS`` list.

Each wrapper function:
1. Ensures the synthetic SQLite database exists (created on first import).
2. Delegates the heavy lifting to the real helpers in ``tools_augmented``.
3. Is decorated with ``@smolagents.tools.tool`` so the library can auto-
   generate a JSON-schema description that LLMs understand.
"""

from pathlib import Path
import subprocess
import sys
from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# 1️⃣  Ensure the *augmented* synthetic database exists before any tool is used
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _ensure_db_exists() -> None:
    """Create the SQLite DB (via the generator script) if it is missing."""
    if DB_PATH.exists():
        return  # Already present

    # Import lazily so we do not add an import cost unless the DB is needed
    import synthetic_db_generator_augmented as dbgen  # noqa: WPS433 – import inside function

    subprocess.run(
        [sys.executable, str(Path(dbgen.__file__).resolve()), "--output", str(DB_PATH)],
        check=True,
    )


# Build DB right away so that downstream imports succeed without race-conditions
_ensure_db_exists()

# ---------------------------------------------------------------------------
# 2️⃣  Pull in the *actual* business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after DB is ensured
    list_companies as _list_companies,
    get_company_id_by_name as _get_company_id_by_name,
    get_beginning_balance as _get_beginning_balance,
    get_ending_balance as _get_ending_balance,
    get_allowance_movements as _get_allowance_movements,
)

# ---------------------------------------------------------------------------
# 3️⃣  Smolagents-compatible wrapper functions
# ---------------------------------------------------------------------------


@_make_tool
def list_companies() -> List[str]:
    """Return an alphabetically-sorted list of company names present in the DB.

    Returns:
        List[str]: Sorted company-name list.
    """

    return _list_companies()


@_make_tool
def get_company_id_by_name(company_name: str) -> int:
    """Translate a *company name* to its internal integer ``company_id``.

    Args:
        company_name: Exact (case-insensitive) company name.

    Returns:
        int: The corresponding ``company_id``.

    Raises:
        ValueError: If *company_name* is not found in the database.
    """

    cid = _get_company_id_by_name(company_name)
    if cid is None:
        raise ValueError(f"Company '{company_name}' not found in database.")
    return cid


@_make_tool
def get_beginning_balance(company_id: int, year: int) -> int:
    """Fetch the *beginning* allowance balance (in millions of USD).

    Args:
        company_id: Identifier obtained via ``get_company_id_by_name``.
        year: Fiscal year of interest (e.g., ``2016``).

    Returns:
        int: Beginning balance expressed in millions of USD.
    """

    return _get_beginning_balance(company_id, year)


@_make_tool
def get_ending_balance(company_id: int, year: int) -> int:
    """Fetch the *ending* allowance balance (in millions of USD).

    Args:
        company_id: Company identifier.
        year: Fiscal year.

    Returns:
        int: Ending balance expressed in millions of USD.
    """

    return _get_ending_balance(company_id, year)


@_make_tool
def get_allowance_movements(company_id: int, year: int) -> List[Tuple[str, int]]:
    """Return detailed allowance movements for the given company and year.

    Args:
        company_id: Internal identifier of the company whose data is desired.
        year: Fiscal year for which movements should be retrieved.

    Returns:
        List[Tuple[str, int]]: A sequence where each element is
        ``(movement_type, amount_in_millions)``. Positive/negative amounts
        reflect increases/decreases to the allowance, respectively.
    """

    return _get_allowance_movements(company_id, year)


# ---------------------------------------------------------------------------
# 4️⃣  The list that *agent_runner.py* expects to import
# ---------------------------------------------------------------------------
TOOLS = [
    list_companies,
    get_company_id_by_name,
    get_beginning_balance,
    get_ending_balance,
    get_allowance_movements,
]
