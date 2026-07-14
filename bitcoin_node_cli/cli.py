"""Typer application entry point: global RPC connection flags + subcommand groups.

Run with no subcommand to launch the interactive menu; run with a subcommand
(e.g. `bitcoin-node-cli wallet balance`) to use it non-interactively/scriptably.
"""

from __future__ import annotations

from typing import Optional

import typer

from . import __version__
from .commands import chain, console, mempool, network, node, tx, wallet
from .config import ConfigError, load_config
from .context import AppContext
from .formatting import print_error

app = typer.Typer(
    name="bitcoin-node-cli",
    help="Query and manage a Bitcoin Core node and its wallets over JSON-RPC.",
    no_args_is_help=False,
)

app.add_typer(node.app, name="node")
app.add_typer(chain.app, name="chain")
app.add_typer(mempool.app, name="mempool")
app.add_typer(network.app, name="network")
app.add_typer(wallet.app, name="wallet")
app.add_typer(tx.app, name="tx")
app.add_typer(console.app, name="rpc")


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"bitcoin-node-cli {__version__}")
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def main_callback(
    ctx: typer.Context,
    rpcconnect: Optional[str] = typer.Option(None, help="RPC host. Default: from bitcoin.conf or 127.0.0.1."),
    rpcport: Optional[int] = typer.Option(None, help="RPC port. Default: from bitcoin.conf or the network's standard port."),
    rpcuser: Optional[str] = typer.Option(None, help="RPC username (if not using cookie auth)."),
    rpcpassword: Optional[str] = typer.Option(None, help="RPC password (if not using cookie auth)."),
    rpccookiefile: Optional[str] = typer.Option(None, help="Path to the node's .cookie file."),
    chain_name: str = typer.Option("main", "--chain", help="main | test | regtest | signet"),
    datadir: Optional[str] = typer.Option(None, help="Bitcoin Core datadir to autodetect bitcoin.conf/.cookie from."),
    wallet: Optional[str] = typer.Option(None, "--wallet", help="Default wallet name for wallet subcommands."),
    version: bool = typer.Option(False, "--version", callback=_version_callback, is_eager=True, help="Show version and exit."),
) -> None:
    try:
        config = load_config(
            host=rpcconnect,
            port=rpcport,
            user=rpcuser,
            password=rpcpassword,
            cookie_file=rpccookiefile,
            chain=chain_name,
            datadir=datadir,
            wallet=wallet,
        )
    except ConfigError as exc:
        print_error(str(exc))
        raise typer.Exit(code=1)

    ctx.obj = AppContext(config=config)

    if ctx.invoked_subcommand is None:
        from .menu import run_menu

        run_menu(ctx.obj)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
