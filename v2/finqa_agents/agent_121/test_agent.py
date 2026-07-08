import argparse
import json
from pathlib import Path
import sys

###############################################################################
# Utility helpers                                                             #
###############################################################################

def _ensure_db() -> None:
    """Make sure the synthetic database exists (generate it on-the-fly if not)."""
    db_path = Path("synthetic_finance.db")
    if db_path.exists():
        return  # nothing to do

    # Prefer the *augmented* generator; fallback to minimal if import fails
    try:
        from synthetic_db_generator_augmented import main as _gen_db  # type: ignore
    except ImportError:  # pragma: no cover – older env
        from synthetic_db_generator import main as _gen_db  # type: ignore

    _gen_db()


def _expected_answer() -> str:
    """Return the ground-truth answer computed via the reference implementation."""
    from correct_plan_augmented import (  # pylint: disable=import-error
        compute_potential_cash_payment,
        format_answer,
    )

    return format_answer(compute_potential_cash_payment()).strip()


def _agent_answer() -> str:
    """Obtain the agent's answer using its deterministic *noop* mode."""
    import agent  # noqa: WPS433  pylint: disable=import-error

    # Use the helper exposed by *agent.py* that bypasses the LLM
    return agent._run_noop_mode().strip()  # type: ignore[attr-defined]


def _write_result(value: str, output_path: str | None) -> None:  # noqa: D401
    """Persist result to *output_path* if provided; otherwise print to stdout."""
    if output_path:
        Path(output_path).write_text(value)
    else:  # fallback – useful when the harness doesn’t supply --output
        print(value, end="")


###############################################################################
# CLI entry-point                                                             #
###############################################################################


def main() -> None:  # noqa: D401
    """Compare agent answer with reference and emit 1 (pass) / 0 (fail)."""

    parser = argparse.ArgumentParser(
        description="Validate the agent's answer against the reference solution.",
    )
    # --output is *optional* now to avoid missing-argument crashes in some harnesses
    parser.add_argument("--output", help="File to write 1 (pass) or 0 (fail)")
    args = parser.parse_args()

    _ensure_db()

    # ----------------------- run reference vs agent ----------------------- #
    expected = _expected_answer()
    got = _agent_answer()

    result_flag = "1" if expected == got else "0"

    # ------------------------------- output -------------------------------- #
    _write_result(result_flag, args.output)


if __name__ == "__main__":
    # Prevent pytest / other runners from capturing stdout incorrectly by
    # ensuring the script exits explicitly.
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        # Fallback – always emit failure on unexpected exception
        if len(sys.argv) > 1 and "--output" in sys.argv:
            # best-effort attempt to honour requested output path
            idx = sys.argv.index("--output")
            if idx + 1 < len(sys.argv):
                Path(sys.argv[idx + 1]).write_text("0")
        raise exc