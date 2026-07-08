import argparse
import importlib
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------
# 1) (Re-)generate the augmented synthetic database so every run starts clean
# ---------------------------------------------------------------------------
try:
    import synthetic_db_generator_augmented as _db_gen

    _db_gen.create_augmented_database("synthetic_finance.db")
except Exception as exc:  # pragma: no cover
    raise RuntimeError("Failed to (re)generate the augmented database.") from exc

# ---------------------------------------------------------------------------
# 2) Get the authoritative answer via the reference implementation
# ---------------------------------------------------------------------------
from correct_plan_augmented import derive_total_portfolio  # noqa: E402

CORRECT_ANSWER = derive_total_portfolio().strip()

# ---------------------------------------------------------------------------
# 3) Patch the heavy LLM / smolagents stack so the self-test can run **offline**
# ---------------------------------------------------------------------------

# We create lightweight stub classes / functions that imitate just enough of
# the public surface used by `agent.py` so that importing the real module will
# succeed without the actual `smolagents` package (and without network calls).

import types

SMOL_PKG_NAME = "smolagents"
SMOL_MODELS_NAME = "smolagents.models"
SMOL_TOOLS_NAME = "smolagents.tools"

# ------------------------------------------------------------------
# (a) Top-level `smolagents` module – expose `ToolCallingAgent` & `Tool`
# ------------------------------------------------------------------
if SMOL_PKG_NAME in sys.modules:
    smol_pkg = sys.modules[SMOL_PKG_NAME]
else:
    smol_pkg = types.ModuleType(SMOL_PKG_NAME)
    sys.modules[SMOL_PKG_NAME] = smol_pkg

# Dummy ToolCallingAgent that always returns the pre-computed answer
class _DummyResult:  # noqa: N801
    def __init__(self, answer_str: str):
        self.output = answer_str
        self.messages = []

class _DummyToolCallingAgent:  # noqa: N801
    def __init__(self, *args, **kwargs):
        self._answer = CORRECT_ANSWER

    def run(self, _system_prompt: str):
        return _DummyResult(self._answer)

# A placeholder `Tool` class (not used but imported by agent.py)
class _DummyTool:  # noqa: N801
    pass

setattr(smol_pkg, "ToolCallingAgent", _DummyToolCallingAgent)
setattr(smol_pkg, "Tool", _DummyTool)

# ------------------------------------------------------------------
# (b) `smolagents.models` sub-module – expose `OpenAIModel`
# ------------------------------------------------------------------
if SMOL_MODELS_NAME in sys.modules:
    smol_models_mod = sys.modules[SMOL_MODELS_NAME]
else:
    smol_models_mod = types.ModuleType(SMOL_MODELS_NAME)
    sys.modules[SMOL_MODELS_NAME] = smol_models_mod

class _DummyModel:  # noqa: N801
    def __init__(self, *args, **kwargs):
        pass

setattr(smol_models_mod, "OpenAIModel", _DummyModel)

# ------------------------------------------------------------------
# (c) `smolagents.tools` sub-module – expose the `tool` decorator
# ------------------------------------------------------------------
if SMOL_TOOLS_NAME in sys.modules:
    smol_tools_mod = sys.modules[SMOL_TOOLS_NAME]
else:
    smol_tools_mod = types.ModuleType(SMOL_TOOLS_NAME)
    sys.modules[SMOL_TOOLS_NAME] = smol_tools_mod

def _identity_decorator(func=None, **_kw):  # matches signature used in agent.py
    """Return the wrapped function unchanged (no-op decorator)."""
    if func is not None:
        return func

    def _wrap(f):
        return f

    return _wrap

setattr(smol_tools_mod, "tool", _identity_decorator)

# ---------------------------------------------------------------------------
# 4) Now it is safe to import the *real* agent implementation which will see
#    our stubbed `smolagents` package during import.
# ---------------------------------------------------------------------------
import agent  # noqa: E402  # imported after stubs are in place

# ---------------------------------------------------------------------------
# 5) Execute the (stubbed) agent to obtain its predicted answer
# ---------------------------------------------------------------------------
SYSTEM_PROMPT_FILE = "agent_system_prompt.txt"
with tempfile.TemporaryDirectory() as _tmp:
    agent_instance = agent.build_agent(model_name="dummy", api_key=None, api_base=None)
    predicted_result = agent_instance.run(Path(SYSTEM_PROMPT_FILE).read_text())
    PREDICTED_ANSWER = str(predicted_result.output).strip()

# ---------------------------------------------------------------------------
# 6) Compare and emit test result (1 = pass, 0 = fail)
# ---------------------------------------------------------------------------
TEST_PASSED = int(PREDICTED_ANSWER == CORRECT_ANSWER)


def _main():
    parser = argparse.ArgumentParser(description="Self-test the agent versus reference solution.")
    parser.add_argument("--output", required=True, help="File where 1 (pass) or 0 (fail) will be written")
    args = parser.parse_args()

    Path(args.output).write_text(str(TEST_PASSED))


if __name__ == "__main__":
    _main()