import argparse
import json
from pathlib import Path
from typing import List, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (installed in the evaluation image)                 
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions from our augmented toolset                  
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    list_obligation_categories,
    list_maturity_buckets,
    get_total_contractual_cash_obligations,
    get_contractual_cash_due_within_one_year,
    compute_percentage,
    get_long_term_debt_due_within_one_year,
)

###############################################################################
# Tool wrappers – expose JSON-schema-compatible signatures to smolagents       
###############################################################################

@make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year present in the database."""
    return list_fiscal_years()


@make_tool
def list_obligation_categories_tool() -> List[str]:
    """Return all obligation-category names present in the database."""
    return list_obligation_categories()


@make_tool
def list_maturity_buckets_tool() -> List[str]:
    """Return the maturity-bucket labels available (e.g. "<1y", "1-3y")."""
    return list_maturity_buckets()


@make_tool
def get_total_contractual_cash_obligations_tool(fiscal_year: int) -> float:
    """Return *total contractual cash obligations* for a fiscal year.

    Args:
        fiscal_year: Four-digit fiscal year (e.g. 2011).

    Returns:
        Total contractual cash obligations for *fiscal_year* expressed in
        millions of USD.
    """
    return get_total_contractual_cash_obligations(fiscal_year)


@make_tool
def get_contractual_cash_due_within_one_year_tool(fiscal_year: int) -> float:
    """Return obligations that mature within one year for a fiscal year.

    Args:
        fiscal_year: Four-digit fiscal year (e.g. 2011).

    Returns:
        Amount of contractual cash obligations that mature in less than one
        year for *fiscal_year*, expressed in millions of USD.
    """
    return get_contractual_cash_due_within_one_year(fiscal_year)


@make_tool
def compute_percentage_tool(numerator: float, denominator: float, round_to: int = 0) -> str:
    """Compute a percentage from two numbers and return a formatted string.

    Args:
        numerator: The part value.
        denominator: The whole value.
        round_to: Number of decimal places to round to (default: 0 for a whole-number percent).

    Returns:
        Percentage formatted as a string, e.g. "25%" or "33.33%".
    """
    return compute_percentage(numerator, denominator, round_to)


# ----------  Decoy tool (not required for the optimal plan) -----------------
@make_tool
def get_long_term_debt_due_within_one_year_tool(fiscal_year: int) -> float:
    """Return the portion of *long-term debt* that matures within one year.

    Args:
        fiscal_year: Four-digit fiscal year (e.g. 2011).

    Returns:
        Long-term-debt amount maturing in less than one year for *fiscal_year* (millions of USD).
    """
    return get_long_term_debt_due_within_one_year(fiscal_year)


# List of tool objects passed to the agent
TOOLS = [
    list_fiscal_years_tool,
    list_obligation_categories_tool,
    list_maturity_buckets_tool,
    get_total_contractual_cash_obligations_tool,
    get_contractual_cash_due_within_one_year_tool,
    compute_percentage_tool,
    get_long_term_debt_due_within_one_year_tool,
]

###############################################################################
# Helper – build the ToolCallingAgent                                         
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our financial-analysis tools."""
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,          # safeguard against infinite loops
        verbosity_level=20,    # capture chain-of-thought & tool calls
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[dict]:
    """Convert smolagents ChatMessage objects into JSON-serialisable dicts."""
    serialised = []
    for m in messages:
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        if role is not None and content is not None:
            serialised.append({"role": role, "content": content})
        else:
            serialised.append({"text": str(m)})
    return serialised


def main():
    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call trace will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAI-compatible API")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Load system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent -------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Serialise verbose trace -----------------------------------------
    verbose_payload = {
        "output": final_answer,
        "messages": _serialise_messages(result.messages),
    }

    # 4️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
