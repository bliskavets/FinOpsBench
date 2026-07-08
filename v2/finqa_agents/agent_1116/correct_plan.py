import argparse
import contextlib
import sqlite3
from pathlib import Path

import tools  # original toolset created in previous steps

# -----------------------------------------------------------------------------
# Patch the broken `_connect` helper inside *tools.py*
# -----------------------------------------------------------------------------
# In the previous implementation, `tools._connect()` was written as a *plain*
# generator but used as a context-manager (i.e. inside a `with`-statement).
# That generator therefore lacks the `__enter__` / `__exit__` magic methods and
# any call like `with _connect():` crashes with `AttributeError: __enter__`.
#
# Rather than editing *tools.py* in-place, we monkey-patch the function here so
# that it behaves like a proper context-manager.  This keeps the public API
# intact (the agent and other modules can keep calling `with _connect():`)
# while unblocking execution.
# -----------------------------------------------------------------------------

if not hasattr(tools._connect, "__enter__"):
    @contextlib.contextmanager
    def _fixed_connect(db_path: Path | None = None):  # type: ignore[override]
        """Context-manager that yields a SQLite cursor and commits on exit."""
        final_path = db_path or Path("synthetic_finance.db")
        conn = sqlite3.connect(final_path)
        try:
            yield conn.cursor()
            conn.commit()
        finally:
            conn.close()

    # Inject the patched version so that *all* subsequent imports / uses see it
    tools._connect = _fixed_connect  # type: ignore[assignment]

# Now we can safely import the high-level helper functions that rely on
# `tools._connect`.
from tools import (
    get_route_miles,
    get_freight_revenue_millions,
    millions_to_dollars,
)


# -----------------------------------------------------------------------------
# Core logic – a single deterministic computation, no LLMs involved
# -----------------------------------------------------------------------------

def freight_rev_per_route_mile(year: int = 2009) -> int:
    """Return Union Pacific's freight-revenue-per-route-mile for *year*.

    Steps
    -----
    1. Retrieve the total route-mile figure for the given year.
    2. Retrieve *total freight revenues* (reported in **millions** of USD).
    3. Convert the revenue to plain U.S. dollars.
    4. Divide dollars by route miles and round to the nearest whole dollar.
    """
    miles = get_route_miles(year)
    revenue_millions = get_freight_revenue_millions(year)
    revenue_dollars = millions_to_dollars(revenue_millions)
    return int(round(revenue_dollars / miles))


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Compute the answer and write it to the file given via `--output`."""
    parser = argparse.ArgumentParser(description="Compute freight revenue per route mile for 2009.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored")
    args = parser.parse_args()

    answer = freight_rev_per_route_mile(2009)

    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()
