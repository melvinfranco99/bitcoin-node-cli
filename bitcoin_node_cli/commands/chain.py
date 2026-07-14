"""Blocks and chain state: lookups by height or hash, chain tips, difficulty."""

from __future__ import annotations

from typing import Optional

import typer

from ..context import get_ctx, handle_errors
from ..formatting import print_json, print_kv, print_rows

app = typer.Typer(help="Inspect blocks and the chain state.")


def _hash_for_height(rpc, height: int) -> str:
    return rpc.call("getblockhash", height)


@app.command("best-hash")
@handle_errors
def best_hash(ctx: typer.Context) -> None:
    """Hash of the current best (tip) block."""
    print_kv("Best block", {"hash": get_ctx(ctx).rpc().call("getbestblockhash")})


@app.command("block")
@handle_errors
def block(
    ctx: typer.Context,
    identifier: str = typer.Argument(..., help="Block height (e.g. 800000) or block hash."),
    verbosity: int = typer.Option(1, "--verbosity", "-v", min=0, max=2, help="0=hex, 1=summary, 2=full tx data."),
) -> None:
    """Show a block by height or hash."""
    rpc = get_ctx(ctx).rpc()
    block_hash = _hash_for_height(rpc, int(identifier)) if identifier.isdigit() else identifier
    print_json(rpc.call("getblock", block_hash, verbosity))


@app.command("block-header")
@handle_errors
def block_header(
    ctx: typer.Context,
    identifier: str = typer.Argument(..., help="Block height or block hash."),
) -> None:
    """Show only a block's header."""
    rpc = get_ctx(ctx).rpc()
    block_hash = _hash_for_height(rpc, int(identifier)) if identifier.isdigit() else identifier
    print_json(rpc.call("getblockheader", block_hash))


@app.command("block-stats")
@handle_errors
def block_stats(
    ctx: typer.Context,
    identifier: str = typer.Argument(..., help="Block height or block hash."),
) -> None:
    """Aggregate stats for a block: fees, weight, subsidy, tx count..."""
    rpc = get_ctx(ctx).rpc()
    target = int(identifier) if identifier.isdigit() else identifier
    print_json(rpc.call("getblockstats", target))


@app.command("difficulty")
@handle_errors
def difficulty(ctx: typer.Context) -> None:
    """Current proof-of-work difficulty."""
    print_kv("Difficulty", {"value": get_ctx(ctx).rpc().call("getdifficulty")})


@app.command("tips")
@handle_errors
def chain_tips(ctx: typer.Context) -> None:
    """All known chain tips, including stale/forked branches."""
    tips = get_ctx(ctx).rpc().call("getchaintips")
    print_rows(
        "Chain tips",
        ["height", "hash", "branchlen", "status"],
        [[t["height"], t["hash"], t["branchlen"], t["status"]] for t in tips],
    )
