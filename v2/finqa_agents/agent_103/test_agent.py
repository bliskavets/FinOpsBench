import argparse
import json
import os
from pathlib import Path
import tempfile

# ---------------------------------------------------------------------------
# Ensure the augmented synthetic database is built and PATCHEd into the env
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_db  # type: ignore
from correct_plan_augmented import (
    derive_us_property_share_augmented,  # type: ignore
)
from agent import build_agent  # type: ignore

_DB_PATH = "synthetic_finance.db"
_SYS_PROMPT_DEFAULT = "agent_system_prompt.txt"


def _guarantee_database_exists() -> None:
    """Create the augmented SQLite DB once and make its path discoverable via
    the SYNTHETIC_DB_PATH environment variable so that *all* helper libraries
    (tools_augmented, etc.) automatically pick it up without any boiler-plate
    in user code.
    """
    if not os.path.exists(_DB_PATH):
        create_augmented_db(_DB_PATH)
    os.environ.setdefault("SYNTHETIC_DB_PATH", _DB_PATH)


def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(
        description=(
            "Run the LLM agent against the system prompt and compare its answer "
            "to the ground-truth produced by *correct_plan_augmented.py*."
        )
    )
    # The harness may or may not supply a system-prompt path; fall back to the
    # conventional file name inside the repo so that the script can be executed
    # ad-hoc without extra flags.
    parser.add_argument(
        "--system_prompt_file",
        default=_SYS_PROMPT_DEFAULT,
        help="Path to the system-prompt text file (default: agent_system_prompt.txt)",
    )
    parser.add_argument("--output", required=True, help="File that will receive 1 (pass) or 0 (fail)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the provider, if necessary")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Ensure DB ready & environment variable exported
    # ------------------------------------------------------------------
    _guarantee_database_exists()

    # ------------------------------------------------------------------
    # 2️⃣  Obtain ground-truth answer via deterministic reference plan
    # ------------------------------------------------------------------
    truth = derive_us_property_share_augmented().strip()

    # ------------------------------------------------------------------
    # 3️⃣  Spin up the tool-calling agent and let it loose on the prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    agent_answer = agent_result.output.strip()

    # ------------------------------------------------------------------
    # 4️⃣  Evaluate & persist outcome (1 == success, 0 == failure)
    # ------------------------------------------------------------------
    success = int(agent_answer == truth)
    Path(args.output).write_text(str(success))

    # Emit a verbose artefact right next to *output* for easier debugging of
    # incorrect runs.  This extra file is not part of the grading contract but
    # is invaluable when iterating locally.
    verbose_payload = {
        "correct_answer": truth,
        "agent_answer": agent_answer,
        "success": bool(success),
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output).with_suffix(".verbose.json").write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
