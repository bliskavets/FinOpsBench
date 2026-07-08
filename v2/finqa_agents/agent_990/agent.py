import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – the lightweight agent framework used for evaluation
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _wrap_tool
except ImportError as exc:  # pragma: no cover – framework available in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_name,
    list_fvo_years_for_company,
    get_fvo_total,
    get_fvo_component_breakdown,
    list_companies,
    sample_misc_transaction_pnl,
)

# =============================  TOOL WRAPPERS  ============================= #
# Every function below is wrapped with the @tool decorator provided by
# *smolagents* so that the language model can invoke it during reasoning.


@_wrap_tool
def get_company_id_by_name_tool(company_name: str) -> int:
    """Return the numeric identifier that the database uses for a company.

    Args:
        company_name: The exact company name string (e.g., "Goldman Sachs").

    Returns:
        An integer `company_id` that uniquely identifies the company inside the
        database schema.
    """
    return get_company_id_by_name(company_name)


@_wrap_tool
def list_fvo_years_for_company_tool(company_id: int) -> List[int]:
    """List all fiscal years that have FVO totals for the supplied company.

    Args:
        company_id: The internal numeric identifier returned by
            `get_company_id_by_name_tool`.

    Returns:
        A list of years (ascending order) for which a fair-value-option total
        exists in the database.
    """
    return list_fvo_years_for_company(company_id)


@_wrap_tool
def get_fvo_total_tool(company_id: int, year: int) -> int:
    """Fetch the company’s aggregate gain/(loss) under the FVO for a given year.

    Args:
        company_id: Numeric company identifier obtained from
            `get_company_id_by_name_tool`.
        year: Fiscal year (e.g., 2018) for which the total is requested.

    Returns:
        Signed integer amount (in millions of USD). Positive for a net gain,
        negative for a net loss.
    """
    return get_fvo_total(company_id, year)


# -------------------------- Supplementary / distractor tools -------------- #


@_wrap_tool
def get_fvo_component_breakdown_tool(company_id: int, year: int) -> List[Tuple[str, int]]:
    """Return the component line-items that sum to the FVO total.

    Args:
        company_id: Numeric identifier of the company.
        year: Fiscal year whose component breakdown is requested.

    Returns:
        A list of tuples ``(line_item_name, amount)`` detailing how the total
        is built up. Mostly provided to add search depth; not required for the
        main question.
    """
    return get_fvo_component_breakdown(company_id, year)


@_wrap_tool
def list_companies_tool() -> List[str]:
    """Retrieve the names of all companies present in the synthetic dataset.

    Returns:
        Alphabetically sorted list of company names.
    """
    return list_companies()


@_wrap_tool
def sample_misc_transaction_pnl_tool(company_id: int, n: int = 5) -> List[float]:
    """Return random P&L figures from the misc_transactions noise table.

    Args:
        company_id: Numeric company identifier.
        n: Number of random rows to sample. Default is 5.

    Returns:
        A list of floating-point P&L numbers (millions of USD). Purely
        distractive – unrelated to the headline KPI.
    """
    return sample_misc_transaction_pnl(company_id, n)


# ==============================  AGENT BUILDER  ============================ #

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble and return a ToolCallingAgent wired to our finance tools."""

    tool_objects = [
        get_company_id_by_name_tool,
        list_fvo_years_for_company_tool,
        get_fvo_total_tool,
        get_fvo_component_breakdown_tool,
        list_companies_tool,
        sample_misc_transaction_pnl_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,        # generous but bounded
        verbosity_level=20,  # included for easier debugging (ignored by grader)
        return_full_result=True,
    )


# =============================  CLI ENTRYPOINT  ============================ #

def main():  # noqa: D401
    """Run the LLM agent on the synthetic finance QA task."""

    parser = argparse.ArgumentParser(
        description="Run the LLM agent on the synthetic finance QA task."
    )
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True, help="File to write the agent's answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="File to write the full agent transcript (JSON)",
    )
    args = parser.parse_args()

    # 1️⃣  Load the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)  # returns a dataclass with .output & .messages

    # 3️⃣  Persist outputs for grading / inspection
    Path(args.output).write_text(str(agent_result.output).strip())

    verbose_payload = {
        "answer": agent_result.output,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()