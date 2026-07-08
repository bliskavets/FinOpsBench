import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – the smolagents package is expected in the eval env
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_companies,
    get_company_id,
    fetch_maturity_components,
    compute_bucket_total,
    compute_company_total_maturities,
    compute_percentage,
    fetch_random_company_maturity,  # distractor – intentionally exposed
)

# ---------------------------------------------------------------------------
# Wrap each domain function with @tool so the agent can call it.
# IMPORTANT:  smolagents parses the docstrings to build JSON-schemas, therefore
# each parameter MUST be documented under an "Args:" / "Returns:" section.
# ---------------------------------------------------------------------------


@_make_tool
def list_available_companies_tool() -> List[str]:
    """Return the names of all companies present in the database.

    Args:
        None – the tool does not accept any arguments.

    Returns:
        A list of company names (strings).
    """

    return list_available_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate *company_name* into its internal numeric identifier.

    Args:
        company_name: The official name of the company exactly as it appears
            in the database (case-insensitive).

    Returns:
        The primary-key integer corresponding to *company_name*.
    """

    return get_company_id(company_name)


@_make_tool
def fetch_maturity_components_tool(company_id: int, bucket_label: str) -> Dict[str, float]:
    """Return the component-level maturity amounts for a bucket.

    Args:
        company_id: Numeric identifier of the company (see `get_company_id`).
        bucket_label: Maturity bucket label such as "2019", "2020", or
            "total" (case-insensitive).

    Returns:
        A mapping where keys are component types (e.g., "debt", "lease") and
        values are amounts in **millions of U.S. dollars**.
    """

    return fetch_maturity_components(company_id, bucket_label)


@_make_tool
def compute_bucket_total_tool(company_id: int, bucket_label: str) -> float:
    """Return the **total** amount for the specified maturity bucket.

    Args:
        company_id: Numeric identifier of the company.
        bucket_label: Bucket label (e.g., "2019", "total").

    Returns:
        The sum of all maturity components for the bucket (float, millions USD).
    """

    return compute_bucket_total(company_id, bucket_label)


@_make_tool
def compute_company_total_maturities_tool(company_id: int) -> float:
    """Return the grand-total future maturities for the selected company.

    Args:
        company_id: Numeric company identifier.

    Returns:
        Grand-total amount of future maturities (float, millions USD).
    """

    return compute_company_total_maturities(company_id)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Format *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        decimals: Number of decimal places to appear in the formatted string.

    Returns:
        Percentage string, e.g., "16.2%".
    """

    return compute_percentage(part, whole, decimals)


# ────────────────────────────────────────────────────────────────────────────
# Distractor tool – not necessary for the optimal reasoning path.
# ────────────────────────────────────────────────────────────────────────────


@_make_tool
def fetch_random_company_maturity_tool(bucket_label: str) -> float:
    """Return the bucket total for **a random company** (potentially irrelevant).

    Args:
        bucket_label: Maturity bucket label (e.g., "2019").

    Returns:
        Total amount for the requested bucket, for a randomly selected company.
    """

    return fetch_random_company_maturity(bucket_label)


# ---------------------------------------------------------------------------
# Helper – construct the ToolCallingAgent wired up to the above tools.
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure the LLM agent instance.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key: OpenAI API key.
        api_base: Optional custom API base URL.

    Returns:
        A ready-to-use *ToolCallingAgent* capable of invoking the wrapped tools.
    """

    tool_objects = [
        list_available_companies_tool,
        get_company_id_tool,
        fetch_maturity_components_tool,
        compute_bucket_total_tool,
        compute_company_total_maturities_tool,
        compute_percentage_tool,
        fetch_random_company_maturity_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with the supplied system prompt and store outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAI")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer: str = str(result.output).strip()
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()