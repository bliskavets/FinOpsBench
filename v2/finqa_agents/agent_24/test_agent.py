import argparse
import subprocess
import sys
import tempfile
import pathlib
import os
import re

# ---------------------------------------------------------------------------
# Ensure the augmented SQLite DB exists before we do anything else.
# ---------------------------------------------------------------------------
DB_FILE = pathlib.Path("synthetic_finance.db")
if not DB_FILE.exists() or DB_FILE.stat().st_size == 0:
    # Lazily create the DB in-process (rather than importing the generator as a
    # module which would execute code at import-time).
    gen_rc = subprocess.call([sys.executable, "synthetic_db_generator_augmented.py", "--output", str(DB_FILE)])
    if gen_rc != 0 or not DB_FILE.exists():
        raise RuntimeError("Failed to create the required synthetic_finance.db database. Aborting test.")

# ---------------------------------------------------------------------------
# Local imports that *depend* on the DB being present.
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_category_identifier,
    get_metric_value,
    calculate_percentage,
)


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def compute_ground_truth() -> str:
    """Return the expected answer string, e.g. "99.67%" (two decimals)."""
    consolidated_id = resolve_category_identifier("consolidated")
    total_id = resolve_category_identifier("total")
    if consolidated_id is None or total_id is None:
        raise RuntimeError("Unable to resolve category identifiers – DB corrupt?")

    consolidated_cnt = get_metric_value(consolidated_id, "communities")
    total_cnt = get_metric_value(total_id, "communities")
    return calculate_percentage(consolidated_cnt, total_cnt, precision=2)


def extract_percentage(text: str) -> str | None:
    """Extract the last percentage pattern (e.g. 12.34%) from *text*."""
    matches = re.findall(r"\d+\.\d+%|\d+%", text)
    return matches[-1] if matches else None


# ---------------------------------------------------------------------------
# Main test routine
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    parser = argparse.ArgumentParser(
        description="Run the agent and compare its answer with ground truth.")
    parser.add_argument(
        "--output",
        default=None,
        help="Optional path where 1 (pass) / 0 (fail) will be written. If omitted, the result is printed to stdout.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------------------------------------------------
    # 1) Ground-truth answer
    # ------------------------------------------------------------
    try:
        expected = extract_percentage(compute_ground_truth())
    except Exception:
        expected = None  # catastrophic failure – mark as incorrect later

    # ------------------------------------------------------------
    # 2) Run the agent under test via a subprocess
    # ------------------------------------------------------------
    tmp_out_fd, tmp_out_path = tempfile.mkstemp(suffix="_agent_out.txt")
    os.close(tmp_out_fd)  # we only need the path
    tmp_verbose_fd, tmp_verbose_path = tempfile.mkstemp(suffix="_agent_verbose.json")
    os.close(tmp_verbose_fd)

    cmd = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        "agent_system_prompt.txt",
        "--output",
        tmp_out_path,
        "--output_verbose",
        tmp_verbose_path,
        "--model_name",
        args.model_name,
    ]
    if args.api_key:
        cmd.extend(["--api_key", args.api_key])
    if args.api_base:
        cmd.extend(["--api_base", args.api_base])

    rc = subprocess.call(cmd)
    if rc != 0 or not pathlib.Path(tmp_out_path).exists():
        result_flag = "0"
    else:
        agent_raw = pathlib.Path(tmp_out_path).read_text().strip()
        agent_norm = extract_percentage(agent_raw)
        if agent_norm and expected and agent_norm == expected:
            result_flag = "1"
        else:
            result_flag = "0"

    # ------------------------------------------------------------
    # 3) Emit result
    # ------------------------------------------------------------
    if args.output:
        pathlib.Path(args.output).write_text(result_flag)
    else:
        print(result_flag)


if __name__ == "__main__":
    main()