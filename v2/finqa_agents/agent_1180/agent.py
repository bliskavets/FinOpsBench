import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# third-party dependency (provided by the evaluation harness)
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – handled by test harness
    raise ImportError(
        "The `smolagents` package is required for the agent to run. Install "
        "it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# domain-specific helpers (already implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_commitment_categories,
    get_commitment_amount,
    get_yearly_total,
    get_grand_total_commitments,
    get_credit_rating,
    get_liquidity_component,
)

###############################################################################
# Wrapper functions – decorate **thin shims** so smolagents can introspect the
# signature & docstring and expose them as JSON-callable tools.
###############################################################################

@_tool
def list_all_commitment_categories_tool() -> List[str]:
    """Return the complete set of commitment categories stored in the DB.

    Returns:
        List[str]: A list such as ["operating leases", "capital leases", ...].
    """
    return list_all_commitment_categories()


@_tool
def get_commitment_amount_tool(category: str, year: str) -> float:
    """Return the contractual amount (in millions) for *category* in *year*.

    Args:
        category (str): Commitment category — must be one value returned by
            ``list_all_commitment_categories_tool``.
        year (str): Fiscal-year bucket ("2015", "2016", "2017", "2018", "2019",
            or "thereafter").

    Returns:
        float: Dollar amount (in millions).  If no obligation exists for the
            given pair the function returns 0.0.
    """
    return get_commitment_amount(category, year)


@_tool
def get_yearly_total_tool(year: str) -> float:
    """Return the *aggregate* commitment amount (all categories) for *year*.

    Args:
        year (str): Fiscal-year bucket (e.g. "2017").

    Returns:
        float: Total commitments (in millions) for the specified year.
    """
    return get_yearly_total(year)


@_tool
def get_grand_total_commitments_tool() -> float:
    """Return the grand-total contractual commitments for all years combined.

    Returns:
        float: Grand total (in millions) across every category and period.
    """
    return get_grand_total_commitments()

###############################################################################
# Distraction / background tools – kept to mirror the system prompt, **not**
# necessary for the optimal reasoning chain.
###############################################################################

@_tool
def get_credit_rating_tool(agency: str, term: str = "long") -> str:
    """Return the credit-rating symbol assigned by *agency*.

    Args:
        agency (str): Rating agency name, e.g. "Moody's".
        term (str, optional): "long" for the long-term rating, "short" for the
            short-term rating. Defaults to "long".

    Returns:
        str: The requested rating symbol.
    """
    return get_credit_rating(agency, term)


@_tool
def get_liquidity_component_tool(component: str) -> float:
    """Return the amount (in millions) held in a liquidity *component*.

    Args:
        component (str): Liquidity component name, e.g. "cash" or
            "short_term_investments".

    Returns:
        float: Dollar amount (in millions).
    """
    return get_liquidity_component(component)

###############################################################################
# Helper – build the smolagents.ToolCallingAgent wired to our wrappers
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent with all available tool wrappers."""

    tool_registry = [
        list_all_commitment_categories_tool,
        get_commitment_amount_tool,
        get_yearly_total_tool,
        get_grand_total_commitments_tool,
        # distraction tools
        get_credit_rating_tool,
        get_liquidity_component_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,          # plenty for the optimal 3-call strategy
        verbosity_level=0,     # silence stdout noise during evaluation
        return_full_result=True,
    )

###############################################################################
# CLI entry-point – invoked by the evaluation harness
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent, save both the terse answer and full reasoning trace."""

    parser = argparse.ArgumentParser(description="Execute the contractual-obligation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-completion model")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer (plain text)")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning & tool-call trace")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # smolagents >=0.4 returns a ToolAgentResult with `.output`
    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip(), encoding="utf-8")

    # reasoning trace (best-effort JSON serialisation)
    try:
        verbose_json = result.model_dump_json()  # smolagents >=0.6
    except AttributeError:
        # fall-back – let `json.dumps` attempt best-effort serialisation
        verbose_json = json.dumps(result, default=str)

    Path(args.output_verbose).write_text(verbose_json, encoding="utf-8")


if __name__ == "__main__":
    main()
