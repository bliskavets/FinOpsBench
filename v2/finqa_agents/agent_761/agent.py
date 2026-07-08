import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (expected to exist in the evaluation container)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be installed in the execution "
        "environment.  Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions coming from *our* code base
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_tax_related_captions,
    is_caption_tax_related,
    get_amount_for_caption,
    get_amounts_for_captions,
    get_prepaid_and_other_current_assets_total,
    get_overall_current_assets_total,
    calculate_percentage,
)

###############################################################################
# Wrapper helpers – expose each function to the LLM via smolagents            #
###############################################################################

@_tool
def get_tax_related_captions_tool() -> List[str]:
    """Return a list of captions that the company considers tax-related.

    Returns:
        List[str]: A list of line-item captions such as
        ``["prepaid income tax", "value added tax and other consumption tax receivables"]``.
    """

    return get_tax_related_captions()


@_tool
def is_caption_tax_related_tool(caption: str) -> bool:
    """Tell whether *caption* is tax-related.

    Args:
        caption (str): The line-item caption to check—for example,
            "prepaid income tax".

    Returns:
        bool: ``True`` if the caption is flagged as tax-related, else ``False``.
    """

    return is_caption_tax_related(caption)


@_tool
def get_amount_for_caption_tool(year: int, caption: str) -> int:
    """Return the amount (in thousands of USD) for *caption* in *year*.

    Args:
        year (int): Fiscal year (e.g., ``2011``).
        caption (str): Line-item caption whose monetary amount is requested.

    Returns:
        int: The amount expressed in **thousands** of U.S. dollars.
    """

    return get_amount_for_caption(year, caption)


@_tool
def get_amounts_for_captions_tool(year: int, captions: List[str]) -> Dict[str, int]:
    """Return a mapping from each caption to its amount for *year*.

    Args:
        year (int): Fiscal year (e.g., ``2011``).
        captions (List[str]): Collection of captions for which amounts are desired.

    Returns:
        Dict[str, int]: ``{caption: amount_kusd}`` where every amount is in
        thousands of U.S. dollars.
    """

    return get_amounts_for_captions(year, captions)


@_tool
def get_prepaid_and_other_current_assets_total_tool(year: int) -> int:
    """Return the subtotal “prepaid and other current assets” for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        int: The subtotal in thousands of U.S. dollars.
    """

    return get_prepaid_and_other_current_assets_total(year)


@_tool
def get_overall_current_assets_total_tool(year: int) -> int:
    """Return the broader subtotal “current assets total” for *year* (possible red herring).

    Args:
        year (int): Fiscal year.

    Returns:
        int: The overall current-assets subtotal in thousands of USD.
    """

    return get_overall_current_assets_total(year)


@_tool
def calculate_percentage_tool(numerator: int, denominator: int) -> str:
    """Return the rounded percentage ``numerator / denominator``.

    Args:
        numerator (int): Numerator of the fraction.
        denominator (int): Denominator of the fraction (must be non-zero).

    Returns:
        str: Percentage as a human-readable string, e.g. "45%".
    """

    return calculate_percentage(numerator, denominator)


###############################################################################
# Agent construction helper                                                   #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a ``ToolCallingAgent`` wired to our finance tools.

    Args:
        model_name (str): OpenAI chat model name.
        api_key (str, optional): OpenAI API key.
        api_base (str, optional): Alternate base URL (for proxies / Azure).

    Returns:
        ToolCallingAgent: A ready-to-use agent instance.
    """

    tool_objects = [
        get_tax_related_captions_tool,
        is_caption_tax_related_tool,
        get_amount_for_caption_tool,
        get_amounts_for_captions_tool,
        get_prepaid_and_other_current_assets_total_tool,
        get_overall_current_assets_total_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=1,  # concise stdout; full trace saved separately
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the finance QA agent using smolagents.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's short answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for agent reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Override OpenAI base URL if needed")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Instantiate and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialize the full result (messages, tool calls, etc.) for debugging
    try:
        verbose_payload = result.dict()
    except AttributeError:
        verbose_payload = {"output": result.output, "messages": str(result.messages)}
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()