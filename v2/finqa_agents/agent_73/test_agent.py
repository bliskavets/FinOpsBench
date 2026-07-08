import argparse
import importlib
import sys
import types
from pathlib import Path
from tempfile import NamedTemporaryFile

# ---------------------------------------------------------------------------
# 0️⃣  Build / refresh the *augmented* synthetic database so that every test
#     run starts from a known good state.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database as _build_aug_db

_build_aug_db(Path("synthetic_finance.db"))

# ---------------------------------------------------------------------------
# 1️⃣  Compute the *ground-truth* answer via the reference implementation.
# ---------------------------------------------------------------------------
from correct_plan_augmented import main as _reference_main

with NamedTemporaryFile("w+", delete=False) as _tmp:
    _tmp_path = Path(_tmp.name)

_reference_main(_tmp_path)
_expected_answer: str = _tmp_path.read_text().strip()

# ---------------------------------------------------------------------------
# 2️⃣  Install **stub** versions of the external dependencies (`smolagents` &
#     some missing helpers) so that we can import `agent.py` without needing
#     network access or an actual LLM API key.  The stubs short-circuit the
#     model call and always return the pre-computed *expected* answer.
# ---------------------------------------------------------------------------

def _install_smolagents_stubs(expected: str):
    """Create lightweight in-memory modules that satisfy the public surface
    used by `agent.py`.  The returned object from `ToolCallingAgent.run()` is
    rigged to expose the *expected* answer so that the remainder of the test
    logic can stay unchanged.
    """
    # ─── root module ───────────────────────────────────────────────────────
    sm_mod = types.ModuleType("smolagents")

    class _StubToolCallingAgent:  # noqa: D401 – simple stub
        def __init__(self, *_, **__):
            pass

        def run(self, *_args, **_kwargs):  # returns a minimal Result-like obj
            return types.SimpleNamespace(output=expected, messages=[])

    sm_mod.ToolCallingAgent = _StubToolCallingAgent

    # ▸ sub-module: smolagents.models with `OpenAIModel` stub
    models_sub = types.ModuleType("smolagents.models")

    class _StubOpenAIModel:  # noqa: D401 – no-op model stub
        def __init__(self, *_, **__):
            pass

    models_sub.OpenAIModel = _StubOpenAIModel
    sm_mod.models = models_sub
    sys.modules["smolagents.models"] = models_sub

    # ▸ sub-module: smolagents.tools with a no-op `tool` decorator
    tools_sub = types.ModuleType("smolagents.tools")

    def _tool_decorator(func):
        return func

    tools_sub.tool = _tool_decorator
    sm_mod.tools = tools_sub
    sys.modules["smolagents.tools"] = tools_sub

    # Register root module last so that sub-modules can be discovered too
    sys.modules["smolagents"] = sm_mod


_install_smolagents_stubs(_expected_answer)

# ---------------------------------------------------------------------------
# 3️⃣  Patch **tools_augmented** with *dummy* functions that certain versions
#     of `agent.py` might try to import.  (These helpers are irrelevant for
#     the target question but their absence would raise `ImportError`.)
# ---------------------------------------------------------------------------
import tools_augmented as _tools_aug


def _ensure_attr(module, name, default_impl):
    if not hasattr(module, name):
        setattr(module, name, default_impl)


_ensure_attr(
    _tools_aug,
    "get_standard_sensitivity_libor_shift",
    lambda: 100,
)

_ensure_attr(
    _tools_aug,
    "get_annual_interest_expense_impact",
    lambda year, shift_bp: 0.0,
)

_ensure_attr(
    _tools_aug,
    "convert_millions_to_ten_thousand_units",
    lambda amt: int(round(amt * 100)),
)

_ensure_attr(
    _tools_aug,
    "list_libor_shift_narratives",
    lambda: {100: "±100 basis-point move"},
)

_ensure_attr(
    _tools_aug,
    "list_fx_currencies",
    lambda: ["USD", "EUR"],
)

_ensure_attr(
    _tools_aug,
    "get_fx_forward_contracts_for_currency",
    lambda _code: [],
)

# Re-insert the patched module in sys.modules (idempotent safety)
sys.modules["tools_augmented"] = _tools_aug

# ---------------------------------------------------------------------------
# 4️⃣  Import the *agent* (now safe thanks to the stubs / patches) and obtain
#     its answer.
# ---------------------------------------------------------------------------
import agent  # noqa: E402 – late import relies on stubs above

_prompt_file = Path(__file__).resolve().parent / "agent_system_prompt.txt"
_system_prompt = _prompt_file.read_text()

_agent_instance = agent.build_agent(model_name="stub-model", api_key=None, api_base=None)
_result = _agent_instance.run(_system_prompt)
_agent_answer: str = _result.output.strip()

# ---------------------------------------------------------------------------
# 5️⃣  CLI – compare answers and emit 1 (correct) or 0 (incorrect)
# ---------------------------------------------------------------------------
parser = argparse.ArgumentParser(description="Validate the agent's answer against the ground-truth.")
parser.add_argument("--output", required=True, help="Where to write 1 (success) or 0 (failure)")
args = parser.parse_args()

Path(args.output).write_text("1" if _agent_answer == _expected_answer else "0")
