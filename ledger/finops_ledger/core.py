import asyncio
import contextlib
import sys
import functools
import time
import atexit
import json
import os
from pathlib import Path
from typing import Optional, Type, Callable, Any, Awaitable, TypeVar, Tuple
from pydantic import Field
from pydantic_settings import BaseSettings

T = TypeVar('T')
U = TypeVar('U')
ConfigT = TypeVar('ConfigT', bound='BaseConfig')

def retry(_func=None, *, max_retries=3, delay=1):
    def decorator(func):
        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                last_exception = None
                for i in range(max_retries):
                    try:
                        return await func(*args, **kwargs)
                    except Exception as e:
                        last_exception = e
                        print(f"Error[{i+1}], retrying: {e}")
                        await asyncio.sleep(delay)
                import traceback
                traceback.print_exception(type(last_exception), last_exception, last_exception.__traceback__)
                raise last_exception
            return async_wrapper
        else:
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                last_exception = None
                for i in range(max_retries):
                    try:
                        return func(*args, **kwargs)
                    except Exception as e:
                        last_exception = e
                        print(f"Error[{i+1}], retrying: {e}")
                        time.sleep(delay)
                import traceback
                traceback.print_exception(type(last_exception), last_exception, last_exception.__traceback__)
                raise last_exception
            return sync_wrapper
    if _func is not None:
        return decorator(_func)
    return decorator


class Instrumentation:
    exp_name: str
    current_span: Optional["InstrSpan"] = None

    def __init__(self, stage_name: str, exp_name: str):
        self.exp_name = exp_name
        self.enabled = bool(os.environ.get("MLFLOW_TRACKING_URI"))
        if not self.enabled:  # tracing is optional: set MLFLOW_TRACKING_URI to turn it on
            return
        import mlflow

        mlflow.set_experiment(exp_name)
        mlflow.autolog()
        run = mlflow.start_run(run_name=stage_name)
        run.__enter__()
        atexit.register(lambda: run.__exit__(None, None, None))

    def start_span(self, name: str) -> "InstrSpan":
        return InstrSpan(self, name)


class InstrSpan:
    instr: Instrumentation
    name: str
    outer_span: Optional["InstrSpan"]
    span: Optional[Any]
    span_ctx: Optional[contextlib.AbstractContextManager]

    def __init__(self, instr: Instrumentation, name: str):
        self.outer_span = instr.current_span
        self.instr = instr
        self.name = name
        self.span = None

    def __enter__(self):
        if not self.instr.enabled:
            self.span_ctx = None
            return self
        import mlflow

        self.span_ctx = mlflow.start_span(name=self.name)
        self.span = self.span_ctx.__enter__()
        self.instr.current_span = self
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if self.span_ctx is not None:
            self.span_ctx.__exit__(exc_type, exc_value, traceback)
        self.instr.current_span = self.outer_span

    def tag_with_query(self, query: str):
        if self.span is not None:
            self.span.set_inputs(query)

    def tag_with_output(self, output: any):
        if self.span is not None:
            self.span.set_outputs(output)


class BaseConfig(BaseSettings, cli_parse_args=True, cli_enforce_required=True):
    exp_name: str = Field("", description="Experiment name")
    model: str  = Field("gpt-4.1-mini", description="Model to use")

    input_fname: Optional[str] = None
    output_fname: Optional[str] = None
    rewrite_output: bool = False

    override_stage_name: Optional[str] = None

    # Additional common fields not exposed to CLI
    _input_path: Path
    _output_path: Path
    _instr: Instrumentation

    @property
    def input_path(self) -> Path:
        return self._input_path

    @property
    def output_path(self) -> Path:
        return self._output_path

    @property
    def instr(self) -> Instrumentation:
        return self._instr


def get_config(stage_name: str, input_fname: str, output_fname: str, config_class: Type[ConfigT] = BaseConfig) -> Tuple[ConfigT, set]:
    config = config_class()
    if not config.exp_name:
        print("Experiment name is required")
        sys.exit(1)

    # Allow overriding input and output file names from the command line
    if config.input_fname is None:
        config.input_fname = input_fname
    if config.output_fname is None:
        config.output_fname = output_fname

    if config.input_fname is None:
        print("Input file name is required")
        sys.exit(1)

    if config.output_fname is None:
        print("Output file name is required")
        sys.exit(1)

    if config.override_stage_name is not None:
        stage_name = config.override_stage_name

    root = Path("exp") / config.exp_name
    root.mkdir(parents=True, exist_ok=True)
    config._instr = Instrumentation(stage_name=stage_name, exp_name=config.exp_name)
    config._input_path = root / config.input_fname
    config._output_path = root / config.output_fname

    done_queries = set()
    if config.output_path.exists():
        if config.rewrite_output:
            print(f"Rewriting output file: {config.output_path}")
            config.output_path.unlink()
        else:
            done_queries = set(json.loads(line)["query"] for line in config.output_path.open())
            print(f"Found {len(done_queries)} completed tasks")

    return config, done_queries


async def parallel_process_and_write(
    items: list[T],
    process_fn: Callable[[T], Awaitable[U]],
    output_file: Any,
    serialize_fn: Callable[[U], str] = lambda x: x.model_dump_json(exclude_none=True),
    on_complete: Optional[Callable[[U], None]] = None,
    max_workers: int = 8
) -> None:
    """
    Process items in parallel and write results immediately as they complete.

    Args:
        items: List of items to process
        process_fn: Async function to process each item
        output_file: File handle to write results to (must be opened)
        serialize_fn: Function to serialize result to string (default: model_dump_json)
        on_complete: Optional callback(result) called after each completion, called under write lock
        max_workers: Number of parallel workers (default: 8)

    Returns:
        None

    Example:
        async def process(task):
            return await run_task(task, llm)

        with output_path.open("a") as f_out:
            stats = await parallel_process_and_write(
                tasks,
                process,
                f_out,
                on_complete=lambda result: print(f"Completed task for role {result.user_role}")
            )
    """
    semaphore = asyncio.Semaphore(max_workers)
    write_lock = asyncio.Lock()

    async def _process_one(item: T) -> None:
        async with semaphore:
            result = await process_fn(item)

        async with write_lock:
            output_file.write(serialize_fn(result) + "\n")
            output_file.flush()

            if on_complete:
                on_complete(result)

    await asyncio.gather(*[_process_one(item) for item in items])


