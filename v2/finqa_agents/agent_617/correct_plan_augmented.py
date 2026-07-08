import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Attempt to import the **augmented** tool layer.  If the underlying database
# does not contain the augmented schema (i.e. `rate_types` table is missing) or
# the import itself fails, we transparently fall back to the *minimal* tool
# layer so that this script succeeds no matter which DB generator was executed
# most recently.
# ---------------------------------------------------------------------------
try:
    from tools_augmented import (
        list_available_rate_types,
        get_rate_type_description,
        list_years_for_rate_type,
        get_effective_rate,
        compute_effective_rate_from_components,
    )

    _AUGMENTED_IMPORTED = True
except (ImportError, ModuleNotFoundError):
    # tools_augmented.py not present – will use minimal toolbox instead.
    _AUGMENTED_IMPORTED = False

# Minimal toolbox is *always* available because the baseline environment was
# built first.
from tools import (
    get_available_years_for_rate_type as _min_list_years,
    get_rate_for_year as _min_get_rate,
)

# ---------------------------------------------------------------------------
# Helper functions – augmented path
# ---------------------------------------------------------------------------

def _augmented_compute_difference() -> str:
    """Compute the desired tax-rate difference using the augmented toolset."""

    # 1️⃣  Locate the relevant `rate_type` code via its human-readable description.
    target_code = None
    for code in list_available_rate_types():
        desc = get_rate_type_description(code).lower()
        if "effective income tax rate" in desc and "continuing operations" in desc:
            target_code = code
            break

    if target_code is None:
        raise RuntimeError("Could not find 'effective income tax rate for continuing operations' in augmented DB.")

    # 2️⃣  Make sure both years exist.
    yrs = list_years_for_rate_type(target_code)
    if 2005 not in yrs or 2006 not in yrs:
        raise RuntimeError("Augmented DB missing either 2005 or 2006 for the target rate type.")

    # 3️⃣  Fetch the stored effective rates.
    rate_2006 = get_effective_rate(target_code, 2006)
    rate_2005 = get_effective_rate(target_code, 2005)

    # 4️⃣  Optional integrity check:  ensure the stored value equals the sum of
    #     its components (rounded to 1 decimal place).  If the DB generator was
    #     run correctly this should hold, but we guard just in case.
    for yr, db_val in ((2005, rate_2005), (2006, rate_2006)):
        recomputed = compute_effective_rate_from_components(yr)
        if abs(db_val - recomputed) > 0.05:  # allow minor FP jitter
            raise ValueError(
                f"Data integrity check failed for {yr}: stored={db_val}, recomputed={recomputed}"
            )

    # 5️⃣  Compute and format the increase.
    increase = round(rate_2006 - rate_2005, 1)
    return f"{increase}%\n"

# ---------------------------------------------------------------------------
# Helper functions – minimal path
# ---------------------------------------------------------------------------

def _minimal_compute_difference() -> str:
    """Compute the tax-rate difference using the minimal toolset."""

    RATE_TYPE = "effective_income_tax_cont_ops"
    yrs = _min_list_years(RATE_TYPE)
    if 2005 not in yrs or 2006 not in yrs:
        raise RuntimeError("Minimal DB missing required years 2005/2006.")

    rate_2006 = _min_get_rate(RATE_TYPE, 2006)
    rate_2005 = _min_get_rate(RATE_TYPE, 2005)

    increase = round(rate_2006 - rate_2005, 1)
    return f"{increase}%\n"

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def compute_difference() -> str:
    """Return the formatted increase between 2005 and 2006 effective tax rates.

    The function first *attempts* to use the richer augmented schema/toolbox.
    If that fails due to a missing table (i.e. a non-augmented DB) or any other
    `sqlite3.OperationalError`, it gracefully falls back to the minimal path.
    """

    if _AUGMENTED_IMPORTED:
        try:
            return _augmented_compute_difference()
        except sqlite3.OperationalError:
            # Likely that the DB was generated via the minimal script – fallback.
            pass
        except Exception as e:
            # Any other unexpected issue – let it propagate *after* we attempt
            # the minimal route as a safety net.
            try:
                return _minimal_compute_difference()
            except Exception:
                raise e  # re-raise original augmented-path error

    # If augmented tools are unavailable or failed, use minimal tools.
    return _minimal_compute_difference()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute by how much the effective income tax rate for continuing operations increased from 2005 to 2006."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_difference()
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
