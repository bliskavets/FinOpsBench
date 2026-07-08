import argparse
import importlib
import os
import re
import sys
from pathlib import Path
import tempfile

# ----------------------------------------------------------------------------
# Ensure the augmented synthetic DB exists (generate it lazily if missing)
# ----------------------------------------------------------------------------

def _ensure_db_generated() -> None:
    """Create the SQLite DB by invoking the generator script if required."""
    db_path = Path(os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db"))
    if db_path.exists():
        return  # Already present – nothing to do

    # Import and run the generator *programmatically* so we don't spawn a shell
    generator = importlib.import_module("synthetic_db_generator_augmented")
    generator.main()


# ----------------------------------------------------------------------------
# Helper utilities
# ----------------------------------------------------------------------------

def _extract_first_percentage(text: str) -> str:
    """Return the first percentage-like token (e.g. ``'23.5%'``) found in *text*.

    If no such token exists we fall back to the stripped input.  This makes the
    comparison more tolerant to additional commentary from the agent.
    """
    m = re.search(r"\d+(?:\.\d+)?%", text)
    return m.group(0) if m else text.strip()


# ----------------------------------------------------------------------------
# Main evaluation routine
# ----------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Compare the agent's answer with the ground-truth and write 1/0 to a file."""

    parser = argparse.ArgumentParser(
        description="Evaluate the agent's response against the authoritative answer",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--system_prompt_file",
        default="agent_system_prompt.txt",
        help="Path to the system-prompt text file (default: agent_system_prompt.txt)",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="OpenAI / compatible chat-model ID",
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    parser.add_argument(
        "--output",
        default="test_agent_result.txt",
        help="File where 1 (pass) or 0 (fail) will be written",
    )
    args = parser.parse_args()

    # 1️⃣  Make sure the DB is in place
    _ensure_db_generated()

    # 2️⃣  Ground-truth answer via our deterministic plan
    correct_mod = importlib.import_module("correct_plan_augmented")
    expected_answer = correct_mod.compute_q4_percentage(2014).strip()

    # 3️⃣  Run the LLM agent with the provided system prompt
    from agent import build_agent  # local import to avoid heavy deps on import

    system_prompt = Path(args.system_prompt_file).read_text().strip()
    agent_instance = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent_instance.run(system_prompt)
    agent_answer_raw = agent_result.output.strip()

    # 4️⃣  Canonicalise both answers (first percentage token, case-insensitive)
    expected_canon = _extract_first_percentage(expected_answer.lower())
    agent_canon = _extract_first_percentage(agent_answer_raw.lower())

    success = int(expected_canon == agent_canon)

    # 5️⃣  Persist outcome
    Path(args.output).write_text(str(success))


if __name__ == "__main__":
    # Allow the module to be *imported* without side effects, but still be
    # executable as a script with sensible defaults.
    main()
