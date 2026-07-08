import argparse
from pathlib import Path

# First, **ensure** the augmented DB exists *with the right schema* BEFORE we
# import the tool layer that depends on it.  We do that by invoking the DB
# generator in a lazy / idempotent fashion.  The generator itself is designed
# to recreate the whole schema each time, so calling it is safe.
import synthetic_db_generator_augmented as db_gen

def _ensure_fresh_db(db_path: Path) -> None:
    """Create / overwrite the synthetic DB so that subsequent tool calls see
    the expected augmented schema & data.  We purposefully regenerate the DB on
    every run because:
    * earlier steps of the pipeline might have produced an *outdated* file with
      a different schema (e.g., missing `site_commitments`).
    * sqlite file creation is inexpensive at the small scale we use here.
    """
    # The CLI of the generator takes an --output argument.  We emulate that by
    # building a small arg namespace.
    class _Args:  # pylint: disable=too-few-public-methods
        output = str(db_path)
    db_gen.main.__wrapped__(_Args) if hasattr(db_gen.main, "__wrapped__") else db_gen.main()  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Now that we are certain the DB is ready, we can safely import the tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (  # pylint: disable=wrong-import-position
    list_acquisition_names,
    list_price_component_types,
    get_price_component_amount_million,
    list_commitment_types,
    get_site_count,
    million_to_dollars,
    compute_unit_cost,
    format_cost_for_reporting,
)

###############################################################################
# Helper routines – implement the deterministic reasoning steps               #
###############################################################################

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _select_colombia_movil() -> str:
    """Return the acquisition name corresponding to the Colombia-Movil deal."""
    for name in list_acquisition_names():
        lower = name.lower()
        if "colombia" in lower and "movil" in lower:
            return name
    raise ValueError("Colombia Movil acquisition not found in DB.")


def _sum_relevant_price_components(acq_name: str) -> float:
    """Add up all *non-fee* price components (in millions USD)."""
    total_million = 0.0
    for comp_type in list_price_component_types(acq_name):
        if "fee" in comp_type.lower():
            continue  # skip transaction fees, etc.
        total_million += get_price_component_amount_million(acq_name, comp_type)
    return total_million


def _get_maximum_site_count(acq_name: str) -> int:
    """Retrieve the contractual *maximum* site count for the acquisition."""
    for ctype in list_commitment_types(acq_name):
        if ctype.strip().lower() == "maximum":
            return get_site_count(acq_name, ctype)
    # Fallback: try to fetch explicitly with literal 'maximum' in case the list
    # function malfunctioned (defensive programming for robustness).
    try:
        return get_site_count(acq_name, "maximum")
    except ValueError as exc:
        raise ValueError("Maximum site commitment not found for acquisition.") from exc


def compute_final_answer() -> int:
    """Complete multi-step computation mirroring the agent's reasoning path."""
    acq_name = _select_colombia_movil()

    total_price_million = _sum_relevant_price_components(acq_name)
    total_price_dollars = million_to_dollars(total_price_million)

    tower_count = _get_maximum_site_count(acq_name)

    unit_cost = compute_unit_cost(total_price_dollars, tower_count)
    reported_value = format_cost_for_reporting(unit_cost)
    return reported_value


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():  # noqa: D401
    """Generate/refresh DB, compute the answer, and persist it to --output."""
    parser = argparse.ArgumentParser(
        description="Compute the cost-per-tower for the Colombia Movil acquisition using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # 1️⃣  Make sure the DB is freshly generated with the augmented schema
    _ensure_fresh_db(DB_PATH)

    # 2️⃣  Perform deterministic calculation
    answer_int = compute_final_answer()

    # 3️⃣  Write answer
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(str(answer_int))


if __name__ == "__main__":
    main()