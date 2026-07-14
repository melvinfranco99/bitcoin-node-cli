"""Mempool inspection and fee estimation."""

from __future__ import annotations

import typer

from ..context import get_ctx, handle_errors
from ..formatting import print_json, print_kv, print_rows

app = typer.Typer(help="Inspect the mempool and estimate fees.")


@app.command("list")
@handle_errors
def list_mempool(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show fee/size/time detail per transaction."),
    limit: int = typer.Option(50, help="Max transactions to display when verbose."),
) -> None:
    """List transaction IDs currently in the mempool."""
    rpc = get_ctx(ctx).rpc()
    result = rpc.call("getrawmempool", verbose)
    if not verbose:
        print_json(result)
        return
    rows = list(result.items())[:limit]
    print_rows(
        f"Mempool ({len(result)} total, showing {len(rows)})",
        ["txid", "vsize", "fee (BTC)", "time", "ancestors"],
        [[txid, e["vsize"], e["fees"]["base"], e["time"], e["ancestorcount"]] for txid, e in rows],
    )


@app.command("entry")
@handle_errors
def entry(ctx: typer.Context, txid: str = typer.Argument(..., help="Transaction ID.")) -> None:
    """Detailed mempool entry for one transaction."""
    print_json(get_ctx(ctx).rpc().call("getmempoolentry", txid))


@app.command("ancestors")
@handle_errors
def ancestors(ctx: typer.Context, txid: str = typer.Argument(...)) -> None:
    """Unconfirmed transactions this transaction depends on."""
    print_json(get_ctx(ctx).rpc().call("getmempoolancestors", txid))


@app.command("descendants")
@handle_errors
def descendants(ctx: typer.Context, txid: str = typer.Argument(...)) -> None:
    """Unconfirmed transactions that depend on this transaction."""
    print_json(get_ctx(ctx).rpc().call("getmempooldescendants", txid))


@app.command("fee-estimate")
@handle_errors
def fee_estimate(
    ctx: typer.Context,
    target_blocks: int = typer.Option(6, "--blocks", "-b", help="Target confirmation window, in blocks."),
    mode: str = typer.Option("CONSERVATIVE", help="ECONOMICAL or CONSERVATIVE."),
) -> None:
    """Estimate the fee rate (BTC/kvB) needed to confirm within N blocks."""
    result = get_ctx(ctx).rpc().call("estimatesmartfee", target_blocks, mode.upper())
    if "feerate" in result:
        print_kv(
            f"Fee estimate ({target_blocks} blocks, {mode.upper()})",
            {"Fee rate": f"{result['feerate']} BTC/kvB", "Blocks": result.get("blocks")},
        )
    else:
        print_json(result)
