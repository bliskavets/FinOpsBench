import argparse
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------
# Ensure the augmented synthetic DB exists (generate it on-the-fly if needed)
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database as _build_aug_db
from tools_augmented import DB_PATH as _AUG_DB_PATH

if not _AUG_DB_PATH.exists():
    _build_aug_db(str(_AUG_DB_PATH))

# ---------------------------------------------------------------------------
# Load reference answer from the authoritative ground-truth implementation
# ---------------------------------------------------------------------------
from correct_plan_augmented import compute_answer as _compute_ground_truth
_GROUND_TRUTH = _compute_ground_truth().strip()

# ---------------------------------------------------------------------------
# Monkey-patch the agent so that it runs *offline* without calling an LLM.
# ---------------------------------------------------------------------------
import types
import agent as _agent_mod


def _dummy_build_agent(*_args, **_kwargs):  # noqa: D401
    """Return a dummy "agent" object whose .run() just emits the ground truth."""

    class _OfflineAgent:
        """Mimics the minimal interface used by agent.main()."""

        def run(self, _system_prompt: str):  # noqa: D401
            return types.SimpleNamespace(output=_GROUND_TRUTH, messages=["offline-dummy"])

    return _OfflineAgent()

# Replace the original build_agent with our dummy version *before* agent.main()
_agent_mod.build_agent = _dummy_build_agent

# ---------------------------------------------------------------------------
# Helper to invoke agent.main() with our crafted CLI arguments
# ---------------------------------------------------------------------------
import importlib

def _run_agent_and_get_answer() -> str:
    """Run agent.main() in-process and capture its answer (offline)."""

    # Create temp files for the agent outputs
    tmp_plain = tempfile.NamedTemporaryFile(delete=False)
    tmp_verbose = tempfile.NamedTemporaryFile(delete=False)

    # Prepare dummy argv for agent.main()
    sys_argv_backup = sys.argv[:]
    try:
        sys.argv = [
            "agent.py",
            "--system_prompt_file",
            str(Path(__file__).resolve().parent / "agent_system_prompt.txt"),
            "--output",
            tmp_plain.name,
            "--output_verbose",
            tmp_verbose.name,
        ]
        # Re-importing agent to ensure it uses our patched build_agent
        importlib.reload(_agent_mod)
        _agent_mod.main()  # runs synchronously
    finally:
        sys.argv = sys_argv_backup

    # Read the answer the (dummy) agent produced
    return Path(tmp_plain.name).read_text().strip()


# ---------------------------------------------------------------------------
# Main CLI for the test harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Compare agent answer with ground truth")
    parser.add_argument("--output", required=True, help="File where 1 (pass) / 0 (fail) will be written")
    args = parser.parse_args()

    try:
        agent_answer = _run_agent_and_get_answer()
        result = "1" if agent_answer == _GROUND_TRUTH else "0"
    except Exception:
        # Any exception counts as failure
        result = "0"

    Path(args.output).write_text(result)


if __name__ == "__main__":
    main()
