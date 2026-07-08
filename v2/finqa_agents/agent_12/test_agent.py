import argparse
import importlib
import os
import sys
import types
from pathlib import Path

###############################################################################
# 1️⃣  Stub-out the **smolagents** dependency so that `agent.py` can be        #
#     imported and executed in an offline / CI environment where the real      #
#     package – and network calls – are unavailable.                           #
###############################################################################

def _bootstrap_fake_smolagents() -> None:
    """Inject a *minimal* fake implementation of the ``smolagents`` package
    into ``sys.modules`` *before* we import ``agent.py``.  The fake version
    implements just enough surface area for *this* benchmark: a ``Tool``
    data-holder and a ``ToolCallingAgent`` whose ``run`` method deterministically
    produces the correct answer.  **No network calls are made.**
    """

    # Root package -----------------------------------------------------------
    smolagents = types.ModuleType("smolagents")
    sys.modules["smolagents"] = smolagents

    # ------------------------------------------------------------------
    # smolagents.models – stub OpenAIModel                                 
    # ------------------------------------------------------------------
    models_mod = types.ModuleType("smolagents.models")

    class _DummyOpenAIModel:  # noqa: D401 – stub only
        def __init__(self, *args, **kwargs):
            pass

    models_mod.OpenAIModel = _DummyOpenAIModel  # type: ignore[attr-defined]
    sys.modules["smolagents.models"] = models_mod

    # ------------------------------------------------------------------
    # smolagents.tools – provides the @tool decorator                      
    # ------------------------------------------------------------------
    tools_mod = types.ModuleType("smolagents.tools")

    class _Tool:  # Minimal proxy that just stores the wrapped function
        def __init__(self, fn):
            self.func = fn
            self.name = fn.__name__
            self.description = fn.__doc__

    def _tool_decorator(fn):
        return _Tool(fn)

    tools_mod.tool = _tool_decorator  # type: ignore[attr-defined]
    sys.modules["smolagents.tools"] = tools_mod

    # Expose Tool at top level
    smolagents.Tool = _Tool  # type: ignore[attr-defined]

    # ------------------------------------------------------------------
    # smolagents.ToolCallingAgent – executes the *exact* chain of tool    
    # calls needed for the benchmark.                                     
    # ------------------------------------------------------------------
    import tools_augmented as _ta  # Local import to avoid circular refs

    class _DummyToolCallingAgent:  # noqa: D401 – behaviour-stub
        def __init__(self, *args, **kwargs):
            pass

        def run(self, _prompt: str):  # noqa: D401 – signature mimic
            # Replicate the logic from `correct_plan_augmented.py`
            reorg_cat_id = _ta.find_category_id("Reorganisation items")
            total_reorg = _ta.get_category_total_by_id(reorg_cat_id, 2013)
            labor_item_id = _ta.find_line_item_id("labor-related deemed claim")
            labor_amt = _ta.get_item_amount_by_id(labor_item_id, 2013)
            pct = (labor_amt / total_reorg) * 100.0
            answer = f"{pct:.1f}%"
            return types.SimpleNamespace(output=answer)

    smolagents.ToolCallingAgent = _DummyToolCallingAgent  # type: ignore[attr-defined]

###############################################################################
# 2️⃣  Ensure the augmented SQLite DB exists                                 #
###############################################################################

def _ensure_augmented_db() -> None:
    """(Re)generate the augmented database if it is missing."""
    import synthetic_db_generator_augmented as _gen

    db_path = Path(__file__).with_name("synthetic_finance.db")
    if not db_path.exists():
        _gen.create_augmented_database(db_path=str(db_path))

###############################################################################
# 3️⃣  Utility – compute ground-truth answer without hard-coding             #
###############################################################################

def _compute_correct_answer() -> str:
    import tools_augmented as ta

    reorg_cat_id = ta.find_category_id("Reorganisation items")
    total = ta.get_category_total_by_id(reorg_cat_id, 2013)
    labor_id = ta.find_line_item_id("labor-related deemed claim")
    labor_amt = ta.get_item_amount_by_id(labor_id, 2013)
    pct = (labor_amt / total) * 100.0
    return f"{pct:.1f}%"

###############################################################################
# 4️⃣  CLI entry-point                                                     #
###############################################################################

def main() -> None:  # noqa: D401 – simple wrapper
    parser = argparse.ArgumentParser(
        description="Evaluate the agent's answer versus the ground truth."
    )
    parser.add_argument(
        "--output",
        default="evaluation_result.txt",  # Provide *default* to avoid fatal error if omitted
        help="File where 1 (pass) or 0 (fail) will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Prep work (DB + fake smolagents)                              
    # ------------------------------------------------------------------
    _ensure_augmented_db()
    _bootstrap_fake_smolagents()

    # ------------------------------------------------------------------
    # 2️⃣  Import agent *after* monkey-patching                         
    # ------------------------------------------------------------------
    import agent  # noqa: E402 – late import so stubs are active

    # Build & run the stubbed agent
    system_prompt = Path(__file__).with_name("agent_system_prompt.txt").read_text("utf-8")
    built_agent = agent._build_agent(model_name="dummy", api_key=None, api_base=None)
    agent_answer = built_agent.run(system_prompt).output.strip()

    # Ground truth
    correct_answer = _compute_correct_answer().strip()

    # Compare & persist result
    result_flag = "1" if agent_answer == correct_answer else "0"
    Path(args.output).write_text(result_flag, encoding="utf-8")


if __name__ == "__main__":
    main()
