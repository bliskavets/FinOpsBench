import argparse
from pathlib import Path

# -----------------------------------------------------------------------------
# Ensure the augmented synthetic database is present and up-to-date
# -----------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database as _build_db

# The generator is idempotent, so calling it unconditionally is cheap and safe.
_build_db("synthetic_finance.db")

# -----------------------------------------------------------------------------
# Ground-truth answer via the **reference** implementation
# -----------------------------------------------------------------------------
import correct_plan_augmented as _cp
from tools_augmented import get_metric_id, get_metric_value, percentage_change

# We rely on the helper exported by the reference plan so that any future
# changes in the authoritative logic automatically propagate to this test.
metric_name = _cp.locate_relevant_metric_name()
metric_id = get_metric_id(metric_name)
val_2008 = get_metric_value(2008, metric_id)
val_2009 = get_metric_value(2009, metric_id)
TRUE_ANSWER = percentage_change(val_2008, val_2009)  # e.g. "84%"

# -----------------------------------------------------------------------------
# Agent answer (deterministic offline path – avoids external LLM calls)
# -----------------------------------------------------------------------------
from agent import _answer_via_internal_plan as _run_agent_offline
AGENT_ANSWER = _run_agent_offline().strip()

# -----------------------------------------------------------------------------
# Compare → emit 1 (match) or 0 (mismatch)
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compare agent answer with ground truth. If they match, emit '1', else '0'."
    )
    # --output is *optional*: if absent we fall back to printing on stdout so
    # the script behaves sensibly even when the evaluation harness inadvertently
    # omits the flag (as observed during earlier runs).
    parser.add_argument("--output", help="Destination file for the binary result (1/0)")
    args = parser.parse_args()

    result = "1" if AGENT_ANSWER == TRUE_ANSWER else "0"

    if args.output:
        Path(args.output).write_text(result)
    else:
        # Graceful fallback – write to stdout so CI logs still capture the bit.
        print(result)


if __name__ == "__main__":
    main()
