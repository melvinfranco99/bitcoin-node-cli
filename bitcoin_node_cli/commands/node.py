"""General node status: chain sync state, network info, mempool, uptime."""

from __future__ import annotations

import typer

from ..context import get_ctx, handle_errors
from ..formatting import format_duration, print_json, print_kv

app = typer.Typer(help="General node status and diagnostics.")


@app.command()
@handle_errors
def summary(ctx: typer.Context) -> None:
    """Show a one-screen dashboard: chain, sync progress, mempool, peers, version."""
    rpc = get_ctx(ctx).rpc()
    chain_info = rpc.call("getblockchaininfo")
    net_info = rpc.call("getnetworkinfo")
    mempool_info = rpc.call("getmempoolinfo")
    uptime_s = rpc.call("uptime")

    progress_pct = f"{chain_info['verificationprogress'] * 100:.4f}%"
    data = {
        "Chain": chain_info["chain"],
        "Blocks": chain_info["blocks"],
        "Headers": chain_info["headers"],
        "Sync progress": progress_pct,
        "Initial block download": chain_info.get("initialblockdownload"),
        "Best block hash": chain_info["bestblockhash"],
        "Difficulty": chain_info["difficulty"],
        "Size on disk": f"{chain_info.get('size_on_disk', 0) / (1024**3):.2f} GB",
        "Version": net_info.get("subversion", "unknown"),
        "Protocol version": net_info.get("protocolversion"),
        "Connections": net_info.get("connections"),
        "  inbound": net_info.get("connections_in"),
        "  outbound": net_info.get("connections_out"),
        "Network active": net_info.get("networkactive"),
        "Mempool transactions": mempool_info.get("size"),
        "Mempool size": f"{mempool_info.get('bytes', 0) / (1024**2):.2f} MB",
        "Uptime": format_duration(int(uptime_s)),
    }
    print_kv("Node summary", data)


@app.command("blockchain-info")
@handle_errors
def blockchain_info(ctx: typer.Context) -> None:
    """Raw output of getblockchaininfo."""
    print_json(get_ctx(ctx).rpc().call("getblockchaininfo"))


@app.command("network-info")
@handle_errors
def network_info(ctx: typer.Context) -> None:
    """Raw output of getnetworkinfo."""
    print_json(get_ctx(ctx).rpc().call("getnetworkinfo"))


@app.command("mining-info")
@handle_errors
def mining_info(ctx: typer.Context) -> None:
    """Raw output of getmininginfo."""
    print_json(get_ctx(ctx).rpc().call("getmininginfo"))


@app.command("mempool-info")
@handle_errors
def mempool_info(ctx: typer.Context) -> None:
    """Raw output of getmempoolinfo."""
    print_json(get_ctx(ctx).rpc().call("getmempoolinfo"))


@app.command()
@handle_errors
def uptime(ctx: typer.Context) -> None:
    """How long bitcoind has been running."""
    seconds = get_ctx(ctx).rpc().call("uptime")
    print_kv("Uptime", {"Seconds": seconds, "Human readable": format_duration(int(seconds))})


@app.command("net-totals")
@handle_errors
def net_totals(ctx: typer.Context) -> None:
    """Total bytes sent/received since the node started."""
    print_json(get_ctx(ctx).rpc().call("getnettotals"))


@app.command("index-info")
@handle_errors
def index_info(ctx: typer.Context) -> None:
    """Status of optional indexes (txindex, blockfilterindex, coinstatsindex...)."""
    print_json(get_ctx(ctx).rpc().call("getindexinfo"))
