import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (imported from tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_company_names,
    list_lease_names_for_company,
    get_total_future_minimum_lease_payments,
    get_interest_component_of_lease,
    compute_percentage,
    get_present_value_of_lease,  # decoy
)

# ---------------------------------------------------------------------------
# Tool wrappers – every function that the LLM may call **must** be decorated
# with @tool and provide full Google-style docstrings so that *smolagents* can
# derive an argument JSON-schema.  Omitting an "Args:" section will raise the
# very exception we saw previously.
# ---------------------------------------------------------------------------


@_tool
def list_all_company_names_tool() -> List[str]:
    """Return a list containing the name of every company in the database.

    Returns:
        List[str]: All company names ordered alphabetically.
    """
    return list_all_company_names()


@_tool
def list_lease_names_for_company_tool(company_name: str) -> List[str]:
    """List the lease records that belong to a particular company.

    Args:
        company_name (str): The exact or case-insensitive name of the company
            for which lease names should be returned.

    Returns:
        List[str]: All lease names for *company_name*, ordered alphabetically.
    """
    return list_lease_names_for_company(company_name)


@_tool
def get_total_future_minimum_lease_payments_tool(company_name: str, lease_name: str) -> int:
    """Fetch *total* future minimum lease payments for a given lease.

    Args:
        company_name (str): Company that owns the lease.
        lease_name   (str): Exact lease identifier / title.

    Returns:
        int: Total future minimum lease payments expressed in **thousands** of
        U.S. dollars.
    """
    return get_total_future_minimum_lease_payments(company_name, lease_name)


@_tool
def get_interest_component_of_lease_tool(company_name: str, lease_name: str) -> int:
    """Fetch the *interest* component included in the lease’s future payments.

    Args:
        company_name (str): Company that owns the lease.
        lease_name   (str): Exact lease identifier / title.

    Returns:
        int: Interest portion of the future minimum lease payments expressed in
        **thousands** of U.S. dollars.
    """
    return get_interest_component_of_lease(company_name, lease_name)


@_tool
def compute_percentage_tool(part: float, whole: float, precision: int = 1) -> str:
    """Compute *part / whole* as a formatted percentage string.

    Args:
        part (float): Numerator of the percentage calculation.
        whole (float): Denominator of the percentage calculation.
        precision (int, optional): Number of decimal places. Defaults to ``1``.

    Returns:
        str: Percentage formatted according to *precision*, suffixed with '%'.
    """
    return compute_percentage(part, whole, precision)


@_tool
def get_present_value_of_lease_tool(company_name: str, lease_name: str) -> int:
    """Return the present value of net minimum lease payments (decoy tool).

    Args:
        company_name (str): Company that owns the lease.
        lease_name   (str): Exact lease identifier / title.

    Returns:
        int: Present value expressed in **thousands** of U.S. dollars.
    """
    return get_present_value_of_lease(company_name, lease_name)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent wired to the wrappers defined above
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent with all available tools.

    Args:
        model_name (str, optional): Chat model identifier. Defaults to the
            standard OpenAI 3.5-turbo model that supports tool calling.
        api_key (str, optional): API key for the model provider.
        api_base (str, optional): Alternative base URL for on-prem / proxy
            deployments.

    Returns:
        ToolCallingAgent: A ready-to-use agent instance.
    """

    tool_registry = [
        list_all_company_names_tool,
        list_lease_names_for_company_tool,
        get_total_future_minimum_lease_payments_tool,
        get_interest_component_of_lease_tool,
        compute_percentage_tool,
        get_present_value_of_lease_tool,  # intentional decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,           # generous budget
        verbosity_level=20,     # include reasoning & tool-call traces
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – executes the agent and persists both concise and verbose
# outputs so that the evaluation harness can grade & debug.
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's full reasoning / tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & invoke model -----------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Extract outputs -----------------------------------------------------
    if hasattr(result, "output"):
        final_answer: str = str(result.output).strip()
        verbose_payload = {
            "output": result.output,
            "messages": [
                m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
            ],
        }
    else:  # pragma: no cover – legacy fallback
        final_answer = str(result).strip()
        verbose_payload = {"output": final_answer}

    # 4️⃣  Persist to filesystem ----------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()