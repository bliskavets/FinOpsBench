import argparse
import json
import os
import asyncio
from pathlib import Path

from typing import Optional

from llama_index.llms.openai import OpenAI
from llama_index.llms.openai_like import OpenAILike
from llama_index.core.agent import FunctionAgent
from llama_index.core.agent.workflow import workflow_events
from openai.types.chat import ChatCompletionMessage

# The main thing that is being imported here is the TOOLS list, which is a list of tool functions that are used by the agent.
from tool_proxy import TOOLS

if os.environ.get("MLFLOW_TRACKING_URI"):  # tracing is optional
    import mlflow
    mlflow.set_experiment("finopsbench_filings")
    mlflow.autolog()


from llama_index.llms.openai import utils
from llama_index.core.base.llms.types import ChatMessage

original_to_openai_message_dict = utils.to_openai_message_dict

def to_openai_message_dict(message: ChatMessage, drop_none: bool = False, model: Optional[str] = None) -> ChatCompletionMessage:
    message = original_to_openai_message_dict(message, drop_none, model)
    if 'tool_calls' in message:
        for tool_call in message['tool_calls']:
            if 'function' in tool_call and 'arguments' in tool_call['function']:
                args = tool_call['function']['arguments']
                if not isinstance(args, str):
                    args = json.dumps(args)
                tool_call['function']['arguments'] = args
    return message

utils.to_openai_message_dict = to_openai_message_dict

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> FunctionAgent:
    """Create and return a FunctionAgent wired to our tools."""

    tool_objs = [t.forward for t in TOOLS]

    if api_base:
        model = OpenAILike(model=model_name, api_base=api_base, api_key=api_key, is_chat_model=True, is_function_calling_model=True)
    else:
        model = OpenAI(model=model_name, api_key=api_key)

    agent = FunctionAgent(
        tools=tool_objs,
        llm=model,
        allow_parallel_tool_calls=False,
    )
    return agent


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

async def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="OpenAI chat-model name passed through to smolagents",
    )
    parser.add_argument(
        "--api_key",
        default=os.environ.get("FINOPS_API_KEY"),
        help="API key; run_eval.py passes it through FINOPS_API_KEY",
    )
    parser.add_argument(
        "--api_base",
        default=None,
        help="OpenAI base URL",
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build & invoke agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    try:
        workflow = agent.run(system_prompt + "\n\nOutput only the final answer, no other text or formatting.")
        history = []
        iterations = 0
        async for event in workflow.stream_events():
            if isinstance(event, workflow_events.AgentOutput):
                history.append(event.response)
            elif isinstance(event, workflow_events.AgentInput):
                history = event.input
                iterations += 1

            if iterations > 40:
                raise Exception("Max iterations reached")

        final_answer = await workflow
    except Exception as e:
        print(f"Error running agent: {e}")
        final_answer = str(e)

    print(final_answer)

    # final_answer = embedded_answer.output
    # embedded_answer = json.dumps({'output': embedded_answer.output, 'messages': embedded_answer.messages}, default=str)

    # ---------------------------------------------------------------------
    # 3️⃣  Persist results
    # ---------------------------------------------------------------------
    Path(args.output).write_text(str(final_answer).strip())
    Path(args.output_verbose).write_text(json.dumps([event.model_dump() for event in history], indent=4, default=str))


if __name__ == "__main__":
    asyncio.run(main())
