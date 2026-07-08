import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------
# Ensure the augmented database exists before anything else ------------------
# ---------------------------------------------------------------------------
DB_PATH = Path("synthetic_finance.db")
if not DB_PATH.exists():
    # Lazy-generate the database on first use so that downstream imports work.
    from synthetic_db_generator_augmented import create_database  # noqa: E402

    create_database(DB_PATH)

# ---------------------------------------------------------------------------
# Import tool layer *in-process* so that we can compute the reference answer.
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    search_companies_by_keyword,
    get_company_id,
    get_share_class_id,
    get_authorised_shares,
    get_par_value,
    compute_total_par_value,
)

# ---------------------------------------------------------------------------
# Helper – compute correct (reference) answer --------------------------------
# ---------------------------------------------------------------------------

def _compute_reference_answer() -> int:
    """Replicate the canonical logic embedded in *correct_plan_augmented.py* to
    derive the ground-truth answer.  Keeping this function local avoids an
    additional import and therefore potential circular-import pitfalls.
    """
    names = search_companies_by_keyword("Skyworks")
    if not names:
        raise RuntimeError("Company with keyword 'Skyworks' not found in DB.")

    company_id = get_company_id(names[0])
    share_class_id = get_share_class_id(company_id, "common")

    authorised = get_authorised_shares(share_class_id)
    par_val = get_par_value(share_class_id)
    if par_val is None:
        raise ValueError("Unexpected: common stock has no par value.")

    return compute_total_par_value(authorised, par_val)


# ---------------------------------------------------------------------------
# Helper – run *agent.py* as a subprocess and capture its answer -------------
# ---------------------------------------------------------------------------

def _run_agent(system_prompt: Path, model_name: str, api_key: str | None, api_base: str | None) -> str:
    """Invoke *agent.py* with the supplied parameters.

    The function executes the agent in a temporary working directory, reads the
    answer from the file path provided to the ``--output`` argument and returns
    it stripped of whitespace.  Any failure (non-zero exit status, exception,
    etc.) results in an empty string so that the comparison will clearly fail.
    """
    with tempfile.TemporaryDirectory() as td:
        agent_out = Path(td) / "agent_answer.txt"
        verbose_out = Path(td) / "agent_verbose.json"

        cmd: list[str] = [
            sys.executable,
            "agent.py",
            "--system_prompt_file",
            str(system_prompt),
            "--output",
            str(agent_out),
            "--output_verbose",
            str(verbose_out),
            "--model_name",
            model_name,
        ]
        if api_key is not None:
            cmd.extend(["--api_key", api_key])
        if api_base is not None:
            cmd.extend(["--api_base", api_base])

        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            return agent_out.read_text().strip()
        except Exception as exc:  # noqa: BLE001 – broad catch is fine here
            # Capture the failure in the verbose output for easier debugging
            verbose_out.write_text(json.dumps({"exception": str(exc), "cmd": cmd}, indent=2))
            return ""


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def _normalise_numeric(ans: str) -> str:
    """Remove commas, whitespace, etc., leaving just the digits so that we can
    compare answers that differ only in formatting (e.g., "131,250,000" vs
    "131250000").  If the answer contains no digits, return the raw string.
    """
    digits = re.findall(r"\d+", ans)
    return "".join(digits) if digits else ans.strip()


def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(
        description="Run the agent, compare its answer with the reference answer, and write 1 (match) or 0 (mismatch)."
    )
    parser.add_argument("--system_prompt_file", default="agent_system_prompt.txt")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"))
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"))
    parser.add_argument("--output", help="File that will contain 1 or 0.  If omitted, the result is printed to stdout.")
    args = parser.parse_args()

    # 1️⃣  Reference (ground-truth) answer ----------------------------------
    reference = str(_compute_reference_answer()).strip()

    # 2️⃣  Agent's answer ----------------------------------------------------
    agent_answer_raw = _run_agent(
        system_prompt=Path(args.system_prompt_file),
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    success = _normalise_numeric(agent_answer_raw) == _normalise_numeric(reference)

    # 3️⃣  Emit result -------------------------------------------------------
    if args.output:
        Path(args.output).write_text("1" if success else "0")
    else:
        print("1" if success else "0")


if __name__ == "__main__":
    main()
