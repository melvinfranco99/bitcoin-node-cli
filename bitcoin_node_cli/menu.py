"""Interactive rich-based menu, launched when the CLI is run with no subcommand.

This mirrors the subcommand groups in `commands/` but talks to the RPC client
directly (rather than reusing the Typer command functions) since those are
wired for Click's non-interactive argument parsing, not for a prompt loop.
For anything not covered by a menu option, the "Raw RPC console" entry can
run any RPC method by name.
"""

from __future__ import annotations

import json
from typing import Callable

from rich.prompt import IntPrompt, Prompt

from .context import AppContext
from .formatting import (
    confirm,
    console,
    format_duration,
    print_error,
    print_json,
    print_kv,
    print_rows,
    print_success,
    prompt_secret,
)
from .rpc_client import BitcoinRPCConnectionError, BitcoinRPCError


def _safe(fn: Callable[[], None]) -> None:
    try:
        fn()
    except (BitcoinRPCError, BitcoinRPCConnectionError) as exc:
        print_error(str(exc))
    except (ValueError, json.JSONDecodeError) as exc:
        print_error(f"Invalid input: {exc}")
    console.print()
    Prompt.ask("[dim]Press Enter to continue[/dim]", default="")


def _choose(title: str, options: list[tuple[str, str]]) -> str:
    """options: list of (key, label). Returns the chosen key, or '0' for back/exit."""
    console.rule(f"[bold]{title}")
    for key, label in options:
        console.print(f"  [cyan]{key}[/cyan]. {label}")
    console.print("  [cyan]0[/cyan]. Back")
    return Prompt.ask("Choose an option", default="0")


def run_menu(app_ctx: AppContext) -> None:
    console.print(
        f"[bold green]bitcoin-node-cli[/bold green] - connected to "
        f"[cyan]{app_ctx.config.host}:{app_ctx.config.resolved_port()}[/cyan] "
        f"([yellow]{app_ctx.config.chain}[/yellow])\n"
    )
    menus = {
        "1": ("Node status", _node_menu),
        "2": ("Blockchain / blocks", _chain_menu),
        "3": ("Mempool", _mempool_menu),
        "4": ("Network / peers", _network_menu),
        "5": ("Wallets", _wallet_menu),
        "6": ("Raw RPC console", _console_menu),
    }
    while True:
        choice = _choose("bitcoin-node-cli", [(k, v[0]) for k, v in menus.items()])
        if choice == "0":
            console.print("Goodbye.")
            return
        entry = menus.get(choice)
        if entry:
            entry[1](app_ctx)


# --- Node -------------------------------------------------------------


def _node_menu(app_ctx: AppContext) -> None:
    while True:
        choice = _choose(
            "Node status",
            [
                ("1", "Summary dashboard"),
                ("2", "Full blockchain info"),
                ("3", "Full network info"),
                ("4", "Mempool info"),
                ("5", "Uptime"),
            ],
        )
        rpc = app_ctx.rpc()
        if choice == "0":
            return
        if choice == "1":
            _safe(lambda: _node_summary(rpc))
        elif choice == "2":
            _safe(lambda: print_json(rpc.call("getblockchaininfo")))
        elif choice == "3":
            _safe(lambda: print_json(rpc.call("getnetworkinfo")))
        elif choice == "4":
            _safe(lambda: print_json(rpc.call("getmempoolinfo")))
        elif choice == "5":
            _safe(lambda: print_kv("Uptime", {"seconds": rpc.call("uptime")}))


def _node_summary(rpc) -> None:
    chain_info = rpc.call("getblockchaininfo")
    net_info = rpc.call("getnetworkinfo")
    mempool_info = rpc.call("getmempoolinfo")
    uptime_s = rpc.call("uptime")
    print_kv(
        "Node summary",
        {
            "Chain": chain_info["chain"],
            "Blocks": chain_info["blocks"],
            "Headers": chain_info["headers"],
            "Sync progress": f"{chain_info['verificationprogress'] * 100:.4f}%",
            "Connections": net_info.get("connections"),
            "Mempool transactions": mempool_info.get("size"),
            "Uptime": format_duration(int(uptime_s)),
        },
    )


# --- Chain --------------------------------------------------------------


def _chain_menu(app_ctx: AppContext) -> None:
    while True:
        choice = _choose(
            "Blockchain / blocks",
            [
                ("1", "Best block hash"),
                ("2", "Look up block by height or hash"),
                ("3", "Chain tips"),
                ("4", "Current difficulty"),
            ],
        )
        rpc = app_ctx.rpc()
        if choice == "0":
            return
        if choice == "1":
            _safe(lambda: print_kv("Best block", {"hash": rpc.call("getbestblockhash")}))
        elif choice == "2":
            ident = Prompt.ask("Block height or hash")

            def _lookup():
                block_hash = rpc.call("getblockhash", int(ident)) if ident.isdigit() else ident
                print_json(rpc.call("getblock", block_hash, 1))

            _safe(_lookup)
        elif choice == "3":
            def _tips():
                tips = rpc.call("getchaintips")
                print_rows("Chain tips", ["height", "hash", "branchlen", "status"], [[t["height"], t["hash"], t["branchlen"], t["status"]] for t in tips])

            _safe(_tips)
        elif choice == "4":
            _safe(lambda: print_kv("Difficulty", {"value": rpc.call("getdifficulty")}))


# --- Mempool --------------------------------------------------------------


def _mempool_menu(app_ctx: AppContext) -> None:
    while True:
        choice = _choose(
            "Mempool",
            [
                ("1", "Mempool summary"),
                ("2", "Fee estimate (6 blocks)"),
                ("3", "Look up a mempool entry by txid"),
            ],
        )
        rpc = app_ctx.rpc()
        if choice == "0":
            return
        if choice == "1":
            _safe(lambda: print_json(rpc.call("getmempoolinfo")))
        elif choice == "2":
            def _fee():
                result = rpc.call("estimatesmartfee", 6, "CONSERVATIVE")
                print_json(result)

            _safe(_fee)
        elif choice == "3":
            txid = Prompt.ask("txid")
            _safe(lambda: print_json(rpc.call("getmempoolentry", txid)))


# --- Network --------------------------------------------------------------


def _network_menu(app_ctx: AppContext) -> None:
    while True:
        choice = _choose(
            "Network / peers",
            [
                ("1", "List connected peers"),
                ("2", "Connection count"),
                ("3", "Connect to a peer"),
                ("4", "List banned addresses"),
            ],
        )
        rpc = app_ctx.rpc()
        if choice == "0":
            return
        if choice == "1":
            def _peers():
                result = rpc.call("getpeerinfo")
                print_rows(
                    f"Connected peers ({len(result)})",
                    ["id", "address", "direction", "subver"],
                    [[p["id"], p["addr"], "in" if p.get("inbound") else "out", p.get("subver", "")] for p in result],
                )

            _safe(_peers)
        elif choice == "2":
            _safe(lambda: print_kv("Connections", {"count": rpc.call("getconnectioncount")}))
        elif choice == "3":
            address = Prompt.ask("Peer address (host:port)")
            _safe(lambda: (rpc.call("addnode", address, "add"), print_success(f"Added {address}.")))
        elif choice == "4":
            def _banned():
                result = rpc.call("listbanned")
                print_rows("Banned addresses", ["address", "banned_until"], [[b["address"], b["banned_until"]] for b in result])

            _safe(_banned)


# --- Wallet -----------------------------------------------------------


def _pick_wallet(app_ctx: AppContext) -> str | None:
    loaded = app_ctx.rpc().call("listwallets")
    if not loaded:
        print_error("No wallet is loaded. Create or load one first.")
        return None
    if len(loaded) == 1:
        return loaded[0]
    console.print("Loaded wallets: " + ", ".join(loaded))
    return Prompt.ask("Which wallet?", choices=loaded, default=loaded[0])


def _wallet_menu(app_ctx: AppContext) -> None:
    while True:
        choice = _choose(
            "Wallets",
            [
                ("1", "List loaded wallets"),
                ("2", "Create a new wallet"),
                ("3", "Load an existing wallet"),
                ("4", "Show balance"),
                ("5", "New receiving address"),
                ("6", "Send BTC"),
                ("7", "Recent transactions"),
                ("8", "Unlock wallet (for spending)"),
            ],
        )
        base_rpc = app_ctx.rpc()
        if choice == "0":
            return
        if choice == "1":
            def _list():
                wallets = base_rpc.call("listwallets")
                print_kv("Loaded wallets", {str(i): n for i, n in enumerate(wallets)} or {"": "(none)"})

            _safe(_list)
        elif choice == "2":
            _create_wallet_flow(base_rpc)
        elif choice == "3":
            name = Prompt.ask("Wallet name to load")
            _safe(lambda: (base_rpc.call("loadwallet", name), print_success(f"Loaded '{name}'.")))
        elif choice == "4":
            wallet = _pick_wallet(app_ctx)
            if wallet:
                rpc = app_ctx.rpc(wallet=wallet)
                _safe(lambda: print_kv(f"Balance ({wallet})", {"BTC": rpc.call("getbalance", "*", 0)}))
        elif choice == "5":
            wallet = _pick_wallet(app_ctx)
            if wallet:
                rpc = app_ctx.rpc(wallet=wallet)
                _safe(lambda: print_kv("New address", {"address": rpc.call("getnewaddress")}))
        elif choice == "6":
            _send_flow(app_ctx)
        elif choice == "7":
            wallet = _pick_wallet(app_ctx)
            if wallet:
                rpc = app_ctx.rpc(wallet=wallet)

                def _txs():
                    result = rpc.call("listtransactions", "*", 15)
                    print_rows(
                        "Recent transactions",
                        ["txid", "category", "amount", "confirmations"],
                        [[t["txid"], t["category"], t["amount"], t["confirmations"]] for t in result],
                    )

                _safe(_txs)
        elif choice == "8":
            wallet = _pick_wallet(app_ctx)
            if wallet:
                rpc = app_ctx.rpc(wallet=wallet)
                passphrase = prompt_secret("Wallet passphrase")
                timeout = IntPrompt.ask("Unlock for how many seconds?", default=60)
                _safe(lambda: (rpc.call("walletpassphrase", passphrase, timeout), print_success("Unlocked.")))


def _create_wallet_flow(base_rpc) -> None:
    name = Prompt.ask("New wallet name")
    encrypt = confirm("Encrypt this wallet with a passphrase?", default=True)
    passphrase = ""
    if encrypt:
        passphrase = prompt_secret("Passphrase")
        confirm_pass = prompt_secret("Confirm passphrase")
        if passphrase != confirm_pass:
            print_error("Passphrases did not match.")
            return

    def _create():
        result = base_rpc.call("createwallet", name, False, False, passphrase, False, True)
        print_success(f"Wallet '{result['name']}' created.")

    _safe(_create)


def _send_flow(app_ctx: AppContext) -> None:
    wallet = _pick_wallet(app_ctx)
    if not wallet:
        return
    rpc = app_ctx.rpc(wallet=wallet)
    address = Prompt.ask("Destination address")
    amount = Prompt.ask("Amount (BTC)")
    print_kv("About to send", {"From wallet": wallet, "To": address, "Amount": f"{amount} BTC"})
    if not confirm("Confirm sending this transaction?"):
        console.print("Cancelled.")
        return

    def _send():
        txid = rpc.call("sendtoaddress", address, float(amount))
        print_success(f"Sent. txid: {txid}")

    _safe(_send)


# --- Raw RPC console --------------------------------------------------


def _console_menu(app_ctx: AppContext) -> None:
    console.print("[dim]Enter an RPC method and space-separated arguments, e.g.: getblockcount[/dim]")
    console.print("[dim]JSON-typed arguments are parsed automatically (true, 2, \"str\"). Type 'back' to return.[/dim]")
    rpc = app_ctx.rpc()
    while True:
        line = Prompt.ask("[bold]rpc>[/bold]", default="back")
        if line.strip().lower() in ("back", "0", ""):
            return
        parts = line.split()
        method, raw_args = parts[0], parts[1:]

        def _parse(raw: str):
            try:
                return json.loads(raw)
            except (json.JSONDecodeError, ValueError):
                return raw

        def _run():
            args = [_parse(a) for a in raw_args]
            print_json(rpc.call(method, *args))

        _safe(_run)
