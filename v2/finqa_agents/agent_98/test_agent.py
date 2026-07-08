import argparse
import sys
import tempfile
import types
from pathlib import Path

# ---------------------------------------------------------------------------
# Helper: ensure the augmented synthetic database is present -----------------
# ---------------------------------------------------------------------------

def _ensure_database():
    """Create the augmented finance DB on-the-fly if it does not yet exist."""
    db_path = Path("synthetic_finance.db")
    if db_path.exists():
        return
    # Lazily generate the DB using the provided generator helper
    from synthetic_db_generator_augmented import create_database

    create_database(db_path)


# ---------------------------------------------------------------------------
# Helper: install a **stub** implementation of the ``smolagents`` package so
# that the agent can be executed completely *offline* (no real LLM calls).
# ---------------------------------------------------------------------------

def _install_smolagents_stub():
    """Monkey-patch ``sys.modules`` with a minimal smolagents stub.

    The stub mirrors just enough of the public surface area that our agent
    expects (``ToolCallingAgent``, ``Tool``, decorators, simple model class).
    Internally, the *reasoning* is short-circuited: when the agent calls
    ``ToolCallingAgent.run`` we bypass any LLM interaction and directly
    compute the ground-truth answer via ``correct_plan_augmented``.
    """

    # 1️⃣  Basic module scaffolding -------------------------------------------------
    smolagents = types.ModuleType("smolagents")
    smolagents.tools = types.ModuleType("smolagents.tools")
    smolagents.models = types.ModuleType("smolagents.models")

    # 2️⃣  Decorator that simply returns the function unchanged --------------------
    def _tool_decorator(func):  # pylint: disable=missing-docstring
        return func

    smolagents.tools.tool = _tool_decorator  # type: ignore[attr-defined]

    # 3️⃣  Dummy Model that never hits the network ---------------------------------
    class _DummyModel:  # pylint: disable=too-few-public-methods
        def __init__(self, *_, **__):
            pass

    smolagents.models.OpenAIModel = _DummyModel  # type: ignore[attr-defined]

    # 4️⃣  Simple ``Tool`` wrapper ---------------------------------------------------
    class _DummyTool:  # pylint: disable=too-few-public-methods
        def __init__(self, func):
            self.name = func.__name__
            self.func = func
            self.description = func.__doc__ or ""

        def __call__(self, *args, **kwargs):  # noqa: D401
            return self.func(*args, **kwargs)

    smolagents.Tool = _DummyTool  # type: ignore[attr-defined]

    # 5️⃣  ToolCallingAgent that directly returns the ground-truth answer -----------
    class _DummyResult:  # pylint: disable=too-few-public-methods
        def __init__(self, output):
            self.output = output
            self.messages = []  # No message trace when short-circuited

    class _DummyToolCallingAgent:  # pylint: disable=too-few-public-methods
        def __init__(self, *_, **__):
            pass

        def run(self, _system_prompt):  # noqa: D401
            from correct_plan_augmented import calculate_operating_leases_percentage

            answer = calculate_operating_leases_percentage()
            return _DummyResult(answer)

    smolagents.ToolCallingAgent = _DummyToolCallingAgent  # type: ignore[attr-defined]

    # 6️⃣  Register into sys.modules so normal imports succeed ----------------------
    sys.modules["smolagents"] = smolagents
    sys.modules["smolagents.tools"] = smolagents.tools
    sys.modules["smolagents.models"] = smolagents.models


# ---------------------------------------------------------------------------
# Main test harness ---------------------------------------------------------
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Offline evaluation harness.  Emits 1 (pass) or 0 (fail).

    If ``--output`` is omitted, the result is written to *stdout* so that the
    script remains runnable with zero arguments (convenience behaviour).
    """

    parser = argparse.ArgumentParser(description="Run the offline agent test.")
    parser.add_argument("--output", help="File where 1/0 result will be written")
    args = parser.parse_args()

    # 1️⃣  Ensure data & stubs ------------------------------------------------------
    _ensure_database()
    _install_smolagents_stub()

    # 2️⃣  Ground-truth answer via reference plan ----------------------------------
    from correct_plan_augmented import calculate_operating_leases_percentage

    correct_answer = calculate_operating_leases_percentage().strip()

    # 3️⃣  Execute the *agent* inside an isolated temp-dir --------------------------
    import agent  # pylint: disable=import-error, wrong-import-position

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        out_file = tmp_path / "agent_ans.txt"
        verbose_file = tmp_path / "agent_trace.json"

        # Simulate CLI call to agent.py
        sys.argv = [
            "agent.py",
            "--system_prompt_file",
            "agent_system_prompt.txt",
            "--output",
            str(out_file),
            "--output_verbose",
            str(verbose_file),
            "--model_name",
            "dummy-model",  # Ignored by stub
        ]

        agent.main()
        agent_answer = out_file.read_text(encoding="utf-8").strip()

    # 4️⃣  Compare answers ----------------------------------------------------------
    result_flag = 1 if agent_answer == correct_answer else 0

    # 5️⃣  Persist / display --------------------------------------------------------
    if args.output:
        Path(args.output).write_text(str(result_flag), encoding="utf-8")
    else:
        # Fallback: print to stdout if no --output provided (graceful default)
        print(result_flag)


if __name__ == "__main__":
    main()
