"""Peer-to-peer network: connected peers, manual connections, ban list."""

from __future__ import annotations

import typer

from ..context import get_ctx, handle_errors
from ..formatting import confirm, print_json, print_kv, print_rows, print_success

app = typer.Typer(help="Manage peer connections and the ban list.")


@app.command("peers")
@handle_errors
def peers(ctx: typer.Context) -> None:
    """List currently connected peers."""
    result = get_ctx(ctx).rpc().call("getpeerinfo")
    print_rows(
        f"Connected peers ({len(result)})",
        ["id", "address", "direction", "subver", "pingtime (s)", "conntime"],
        [
            [p["id"], p["addr"], "in" if p.get("inbound") else "out", p.get("subver", ""), p.get("pingtime", ""), p.get("conntime", "")]
            for p in result
        ],
    )


@app.command("connection-count")
@handle_errors
def connection_count(ctx: typer.Context) -> None:
    """Number of currently connected peers."""
    print_kv("Connections", {"count": get_ctx(ctx).rpc().call("getconnectioncount")})


@app.command("add-node")
@handle_errors
def add_node(
    ctx: typer.Context,
    address: str = typer.Argument(..., help="host:port of the peer to connect to."),
    command: str = typer.Option("add", help="add | remove | onetry"),
) -> None:
    """Add, remove, or one-shot connect to a manual peer."""
    get_ctx(ctx).rpc().call("addnode", address, command)
    print_success(f"addnode {command} {address} sent.")


@app.command("disconnect-node")
@handle_errors
def disconnect_node(
    ctx: typer.Context,
    address: str = typer.Option(None, help="host:port of the peer."),
    node_id: int = typer.Option(None, "--id", help="Peer ID from `network peers`."),
) -> None:
    """Disconnect a currently connected peer, by address or peer ID."""
    if not address and node_id is None:
        raise typer.BadParameter("Provide either --address or --id.")
    rpc = get_ctx(ctx).rpc()
    if node_id is not None:
        rpc.call("disconnectnode", "", node_id)
    else:
        rpc.call("disconnectnode", address)
    print_success("Peer disconnected.")


@app.command("banned")
@handle_errors
def banned(ctx: typer.Context) -> None:
    """List currently banned addresses."""
    result = get_ctx(ctx).rpc().call("listbanned")
    print_rows(
        "Banned addresses",
        ["address", "banned_until", "ban_created"],
        [[b["address"], b["banned_until"], b["ban_created"]] for b in result],
    )


@app.command("ban")
@handle_errors
def ban(
    ctx: typer.Context,
    address: str = typer.Argument(..., help="IP or subnet to ban."),
    seconds: int = typer.Option(86400, help="Ban duration in seconds."),
) -> None:
    """Ban an IP address or subnet."""
    if not confirm(f"Ban {address} for {seconds}s?"):
        raise typer.Exit()
    get_ctx(ctx).rpc().call("setban", address, "add", seconds)
    print_success(f"Banned {address}.")


@app.command("unban")
@handle_errors
def unban(ctx: typer.Context, address: str = typer.Argument(...)) -> None:
    """Remove an address from the ban list."""
    get_ctx(ctx).rpc().call("setban", address, "remove")
    print_success(f"Unbanned {address}.")
