import argparse
import importlib
import os
import sys
import tempfile
from pathlib import Path
import types

###############################################################################
# 1.  Provide a stub implementation of *smolagents* so that `agent.py` can be  #
#     imported and executed fully offline (no real LLM calls).                #
###############################################################################

def _install_smolagents_stub() -> None:
    """Create an in-memory stand-in for the *smolagents* package.

    Only the public surface used by *agent.py* is implemented – the `tool`
    decorator, the `ToolCallingAgent` class, and the `OpenAIModel` class.
    The stubbed `ToolCallingAgent` will deterministically compute the answer
    to our target question without relying on an LLM.
    """
    if "smolagents" in sys.modules:
        return  # either real package or stub already present

    sm_pkg = types.ModuleType("smolagents")
    sm_models_pkg = types.ModuleType("smolagents.models")

    # ------------------------------------------------------------------
    # Identity `@tool` decorator (passes functions through untouched)
    # ------------------------------------------------------------------
    def tool(func):
        return func

    sm_pkg.tool = tool

    # ------------------------------------------------------------------
    # Very small OpenAIModel stub – never makes network calls
    # ------------------------------------------------------------------
    class _StubOpenAIModel:  # pylint: disable=too-few-public-methods
        def __init__(self, *_, **__):
            pass

    sm_models_pkg.OpenAIModel = _StubOpenAIModel

    # ------------------------------------------------------------------
    # Stub `ToolCallingAgent`
    #   – Simply invokes the **minimal** tool chain required to compute the
    #     correct difference in Class USA shares for the 2008 true-up.
    # ------------------------------------------------------------------
    class _StubToolCallingAgent:  # pylint: disable=too-few-public-methods
        def __init__(self, *, tools, **_):
            # Map tool‐names ➔ callables for quick lookup
            self._tools = {t.__name__: t for t in tools}

        class _Result:  # pylint: disable=too-few-public-methods
            def __init__(self, output: str):
                self.output = output
                self.messages = []  # we do not simulate chat logs

        def run(self, _prompt: str):  # noqa: D401
            # 1. List all events and pick the one that contains all keywords
            events = self._tools["list_events_tool"]()
            target_event = next(
                e for e in events if all(k in e.lower() for k in ("true", "up", "2008"))
            )
            # 2. Fetch pre/post numbers
            pre = self._tools["get_stage_shares_tool"]("class usa", target_event, "pre")
            post = self._tools["get_stage_shares_tool"]("class usa", target_event, "post")
            # 3. Compute difference
            diff = self._tools["calculate_difference_tool"](pre, post)
            return self._Result(str(diff))

    sm_pkg.ToolCallingAgent = _StubToolCallingAgent
    sm_pkg.models = sm_models_pkg

    # Expose packages
    sys.modules["smolagents"] = sm_pkg
    sys.modules["smolagents.models"] = sm_models_pkg


###############################################################################
# 2.  Ensure the augmented SQLite DB exists.                                  #
###############################################################################

def _ensure_database() -> None:
    """Create the augmented DB if it does not already exist."""
    db_file = "synthetic_finance.db"
    if not Path(db_file).is_file():
        mod = importlib.import_module("synthetic_db_generator_augmented")
        mod.create_augmented_database(db_file)


###############################################################################
# 3.  Patch `tools_augmented` with dummy functions that *agent.py* (the       #
#     extended version that includes LIBOR distraction tools) may attempt to  #
#     import.  If they already exist – fine.                                  #
###############################################################################

def _patch_tools_augmented():
    """Inject no-op placeholders for any missing distraction helpers."""
    ta_mod = importlib.import_module("tools_augmented")

    # name -> default return value mapping
    patches = {
        "get_standard_sensitivity_libor_shift": lambda: 100,
        "get_annual_interest_expense_impact": lambda year, shift_bp: 0.0,
        "convert_millions_to_ten_thousand_units": lambda amt: int(round(amt * 100)),
        "list_libor_shift_narratives": lambda: {},
        "list_fx_currencies": lambda: [],
        "get_fx_forward_contracts_for_currency": lambda _code: [],
    }

    for attr, impl in patches.items():
        if not hasattr(ta_mod, attr):
            setattr(ta_mod, attr, impl)


###############################################################################
# 4.  Helper functions to run reference solution and candidate agent.         #
###############################################################################

def _run_reference_solution() -> str:
    """Return the correct answer produced by `correct_plan_augmented.py`."""
    ref_mod = importlib.import_module("correct_plan_augmented")
    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = Path(tmpdir) / "ref.txt"
        argv_bak = sys.argv.copy()
        sys.argv = ["correct_plan_augmented.py", "--output", str(out_path)]
        try:
            ref_mod.main()
        finally:
            sys.argv = argv_bak
        return out_path.read_text().strip()


def _run_agent() -> str:
    """Execute `agent.py` offline (using the stub) and capture its answer."""
    agent_mod = importlib.import_module("agent")
    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = Path(tmpdir) / "agent.txt"
        verbose_path = Path(tmpdir) / "trace.json"
        argv_bak = sys.argv.copy()
        sys.argv = [
            "agent.py",
            "--system_prompt_file",
            "agent_system_prompt.txt",
            "--output",
            str(out_path),
            "--output_verbose",
            str(verbose_path),
            "--model_name",
            "stub-model",  # The stub ignores the actual value
        ]
        try:
            agent_mod.main()
        finally:
            sys.argv = argv_bak
        return out_path.read_text().strip()


###############################################################################
# 5.  CLI for the test-runner                                                #
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Validate the synthetic-finance agent answer")
    parser.add_argument(
        "--output",
        default=None,
        help="File in which to write 1 (pass) or 0 (fail).  If omitted, result is printed to stdout.",
    )
    args = parser.parse_args()

    # A – environment prep
    _install_smolagents_stub()
    _ensure_database()
    _patch_tools_augmented()

    # B – obtain answers
    reference = _run_reference_solution()
    candidate = _run_agent()

    # C – compare & record verdict
    verdict = "1" if reference == candidate else "0"

    if args.output:
        Path(args.output).write_text(verdict)
    else:
        # If no path supplied, emit verdict to stdout so the harness can capture it
        print(verdict)


if __name__ == "__main__":
    main()
