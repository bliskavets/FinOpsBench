import argparse
import json
from pathlib import Path
from typing import Optional, List, Tuple

try:
    # External dependency provided in the evaluation environment
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required but was not found. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_debt_maturity_schedules,
    list_maturity_years,
    get_maturity_amount,
    list_bond_issues,          # distraction
    get_cash_flow_projection,  # distraction
)

###############################################################################
# Tool wrappers – each exposes **one** callable to the language model
###############################################################################

@_make_tool
def list_debt_maturity_schedules_tool() -> List[Tuple[int, str]]:
    """Return all debt-maturity schedules that exist in the database.

    Returns:
        A list where every element is a tuple ``(schedule_id, description)``.
    """
    return list_debt_maturity_schedules()


@_make_tool
def list_maturity_years_tool(schedule_id: int) -> List[int]:
    """List every calendar year for which *schedule_id* records a maturity.

    Args:
        schedule_id: The numeric identifier of the maturity schedule whose
            years you want to inspect.

    Returns:
        A list of years such as ``[2009, 2010, 2011]``.
    """
    return list_maturity_years(schedule_id)


@_make_tool
def get_maturity_amount_tool(schedule_id: int, year: int) -> int:
    """Return the amount of debt maturing in *year* for *schedule_id*.

    Args:
        schedule_id: Identifier of the maturity schedule.
        year: Calendar year of interest (e.g., ``2010``).

    Returns:
        Debt amount expressed in **thousands** of US dollars.
    """
    return get_maturity_amount(schedule_id, year)


# ---------------------------------------------------------------------------
# Extra / distraction tools – exposed but *not required* for the optimal plan
# ---------------------------------------------------------------------------

@_make_tool
def list_bond_issues_tool():
    """Return a list of bond issues present in the database.

    Returns:
        A list of tuples ``(bond_name, issuer, face_value)``.
    """
    return list_bond_issues()


@_make_tool
def get_cash_flow_projection_tool(year: int, scenario: str = "base") -> float:
    """Return the projected cash-flow for *year* under the given *scenario*.

    Args:
        year: Fiscal year (e.g., ``2024``).
        scenario: Projection scenario label (e.g., ``"base"`` or ``"stress"``).

    Returns:
        Projected cash-flow in US dollars.
    """
    return get_cash_flow_projection(year, scenario)

###############################################################################
# Helper – assemble a ready-to-run ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to our tools."""

    tool_objects = [
        list_debt_maturity_schedules_tool,
        list_maturity_years_tool,
        get_maturity_amount_tool,
        list_bond_issues_tool,
        get_cash_flow_projection_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=10,        # avoids infinite loops
        verbosity_level=20,  # higher == more logging in verbose artefact
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – glue everything together
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the agent on the supplied system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the Entergy debt-maturity agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name for smolagents")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (e.g., OpenAI)")
    parser.add_argument("--api_base", default=None, help="Optional non-default API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run the agent
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 4️⃣  Persist both the concise answer and the verbose reasoning trace
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": str(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
