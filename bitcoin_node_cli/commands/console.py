"""Raw RPC escape hatch: call any method the node supports, with JSON-typed arguments."""

from __future__ import annotations

import json
from typing import List, Optional

import typer

from ..context import get_ctx, handle_errors
from ..formatting import print_json

app = typer.Typer(help="Run any raw RPC command supported by the node.")


def _parse_arg(raw: str):
    """Parse a single CLI argument as JSON when possible, else pass it through as a string.

    This mirrors bitcoin-cli's behavior: `bitcoin-node-cli rpc getblock <hash> 2` should send
    the verbosity `2` as a number, not the string "2", while addresses/hashes stay strings.
    """
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return raw


@app.command("call")
@handle_errors
def call(
    ctx: typer.Context,
    method: str = typer.Argument(..., help="RPC method name, e.g. getblockcount."),
    params: Optional[List[str]] = typer.Argument(None, help="Arguments; JSON literals are parsed (true, 2, [\"a\"]), otherwise sent as strings."),
    wallet: Optional[str] = typer.Option(None, help="Route the call to a specific loaded wallet's RPC endpoint."),
) -> None:
    """Run any RPC method with arbitrary arguments, for anything not covered by a dedicated command."""
    rpc = get_ctx(ctx).rpc(wallet=wallet)
    parsed = [_parse_arg(p) for p in (params or [])]
    result = rpc.call(method, *parsed)
    print_json(result)


@app.command("help")
@handle_errors
def rpc_help(
    ctx: typer.Context,
    method: Optional[str] = typer.Argument(None, help="Method name to get detailed help for."),
) -> None:
    """List all RPC methods the node supports, or show help for one method."""
    result = get_ctx(ctx).rpc().call("help", method or "")
    typer.echo(result)
