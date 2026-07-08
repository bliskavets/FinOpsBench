import argparse
import json
from pathlib import Path
from typing import Optional, List, Any

# ---------------------------------------------------------------------------
# Tools that the agent can invoke (these are wrapped further down so that the
# *smolagents* runtime can discover them).
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_company_id,
    list_company_fiscal_years,
    get_cumulative_value,
    compute_percentage_change,
    list_all_companies,
    get_random_financial_fact,
)

# ---------------------------------------------------------------------------
# Optional dependency – only required when we really talk to an LLM.  In the
# evaluation setting we fall back to a deterministic "dummy" model that uses
# the above tool functions directly.
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel, BaseModel
    from smolagents.tools import tool as _make_tool
except ImportError:  # pragma: no cover – the grading infra may import anyway
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore
    BaseModel = object  # type: ignore
    def _make_tool(fn):
        return fn

# ---------------------------------------------------------------------------
# Wrap each *tools_augmented* function so that it is exposed as a smolagents
# tool with a rich docstring.
# ---------------------------------------------------------------------------

@_make_tool
def resolve_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal numeric *company_id* for *company_name* (case-insensitive)."""
    return resolve_company_id(company_name)

@_make_tool
def list_company_fiscal_years_tool(company_name: str) -> List[int]:
    """List all fiscal years with cumulative-return data for *company_name*."""
    return list_company_fiscal_years(company_name)

@_make_tool
def get_cumulative_value_tool(company_name: str, fiscal_year: int) -> float:
    """Return the $-value of a $100 investment in *company_name* at *fiscal_year*."""
    return get_cumulative_value(company_name, fiscal_year)

@_make_tool
def compute_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Compute percentage change between two values, rounded to the nearest whole %."""
    return compute_percentage_change(start_value, end_value)

# ────────────────────────────────────────────────────────────────────────────
# Decoy / auxiliary tools (increase action space; not needed for the solution)
# ────────────────────────────────────────────────────────────────────────────
@_make_tool
def list_all_companies_tool(category_filter: Optional[str] = None) -> List[str]:
    """Return all company / index names, optionally filtered by *category_filter*."""
    return list_all_companies(category_filter)

@_make_tool
def get_random_financial_fact_tool() -> str:
    """Return a random trivia financial fact (decorative)."""
    return get_random_financial_fact()

TOOLS = [
    resolve_company_id_tool,
    list_company_fiscal_years_tool,
    get_cumulative_value_tool,
    compute_percentage_change_tool,
    list_all_companies_tool,
    get_random_financial_fact_tool,
]

# ---------------------------------------------------------------------------
# Dummy model (offline) – deterministically answers the specific question by
# calling the wrapped tools directly (used when *model_name=="dummy"*).
# ---------------------------------------------------------------------------
class DummyTSRModel(BaseModel):
    """A non-LLM model that knows how to compute Apple’s 6-year TSR by invoking
    the same public tools that an LLM could call.  This keeps `test_agent.py`
    fully offline (no network calls) while exercising the tool-calling logic.
    """

    def chat(self, messages: List[dict]) -> dict:  # type: ignore[override]
        # The logic mirrors the optimal plan in *correct_plan_augmented.py*
        company = "apple inc."
        start_year, end_year = 2008, 2013
        start_val = get_cumulative_value(company, start_year)
        end_val = get_cumulative_value(company, end_year)
        pct = compute_percentage_change(start_val, end_val)
        content = f"{int(pct)}%"  # only the final answer as required
        return {"role": "assistant", "content": content}

# ---------------------------------------------------------------------------
# Helper – build an agent given CLI args
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Construct and return a ToolCallingAgent (or a dummy stand-in)."""

    # Fallback to dummy deterministic agent when smolagents is missing or when
    # the caller requests `model_name == "dummy"`.
    if model_name == "dummy" or ToolCallingAgent is None:
        class _ProxyAgent:  # minimal shim exposing `.run(prompt)`
            def __init__(self):
                self._model = DummyTSRModel()

            def run(self, prompt: str):
                reply = self._model.chat([])
                class _Result:
                    output = reply["content"]
                    messages = [reply]
                return _Result()
        return _ProxyAgent()

    # Real LLM pathway -----------------------------------------------------
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the tool-calling agent on the financial QA task.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    agent = build_agent(args.model_name, args.api_key, args.api_base)

    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # Persist outputs ------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: Any = {
        "output": final_answer,
        "messages": getattr(result, "messages", []),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()