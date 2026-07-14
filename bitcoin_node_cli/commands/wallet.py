"""Wallet management: create/load wallets, addresses, balances, sending, signing, PSBTs."""

from __future__ import annotations

import json
from typing import List, Optional

import typer

from ..context import AppContext, get_ctx, handle_errors
from ..formatting import confirm, print_json, print_kv, print_rows, print_success, prompt_secret
from ..rpc_client import BitcoinRPC

app = typer.Typer(help="Create and manage wallets: addresses, balances, sending, signing.")


def _resolve_wallet_rpc(app_ctx: AppContext, wallet_option: Optional[str]) -> BitcoinRPC:
    name = wallet_option or app_ctx.config.wallet
    if name:
        return app_ctx.rpc(wallet=name)
    loaded = app_ctx.rpc().call("listwallets")
    if len(loaded) == 1:
        return app_ctx.rpc(wallet=loaded[0])
    if not loaded:
        raise typer.BadParameter(
            "No wallet is loaded. Create one with `wallet create <name>` or pass --wallet."
        )
    raise typer.BadParameter(
        f"Multiple wallets are loaded ({', '.join(loaded)}); pass --wallet <name> to pick one."
    )


WalletOption = typer.Option(None, "--wallet", "-w", help="Wallet name. Defaults to the only loaded wallet, if there's exactly one.")


# --- Wallet lifecycle -----------------------------------------------------


@app.command("list")
@handle_errors
def list_wallets(ctx: typer.Context) -> None:
    """List currently loaded wallets."""
    result = get_ctx(ctx).rpc().call("listwallets")
    print_kv("Loaded wallets", {str(i): name for i, name in enumerate(result)} or {"": "(none loaded)"})


@app.command("list-dir")
@handle_errors
def list_wallet_dir(ctx: typer.Context) -> None:
    """List all wallets that exist on disk, loaded or not."""
    result = get_ctx(ctx).rpc().call("listwalletdir")
    print_rows("Wallets on disk", ["name"], [[w["name"]] for w in result.get("wallets", [])])


@app.command("create")
@handle_errors
def create_wallet(
    ctx: typer.Context,
    name: str = typer.Argument(..., help="Name for the new wallet."),
    watch_only: bool = typer.Option(False, "--watch-only", help="No private keys; addresses/watching only."),
    blank: bool = typer.Option(False, help="Create with no keys/seed at all (advanced)."),
    encrypt: bool = typer.Option(False, help="Encrypt the wallet with a passphrase you'll be prompted for."),
    avoid_reuse: bool = typer.Option(False, help="Track and avoid reusing addresses."),
    descriptors: bool = typer.Option(True, help="Use modern descriptor wallets (recommended)."),
) -> None:
    """Create a brand-new wallet on this node."""
    passphrase = ""
    if encrypt:
        passphrase = prompt_secret("New wallet passphrase")
        confirm_pass = prompt_secret("Confirm passphrase")
        if passphrase != confirm_pass:
            raise typer.BadParameter("Passphrases did not match.")
    rpc = get_ctx(ctx).rpc()
    result = rpc.call(
        "createwallet", name, watch_only, blank, passphrase, avoid_reuse, descriptors
    )
    print_success(f"Wallet '{result['name']}' created.")
    if result.get("warning"):
        typer.echo(f"Warning: {result['warning']}")


@app.command("load")
@handle_errors
def load_wallet(ctx: typer.Context, name: str = typer.Argument(...)) -> None:
    """Load an existing wallet from disk."""
    result = get_ctx(ctx).rpc().call("loadwallet", name)
    print_success(f"Wallet '{result['name']}' loaded.")


@app.command("unload")
@handle_errors
def unload_wallet(ctx: typer.Context, name: str = typer.Argument(...)) -> None:
    """Unload a wallet."""
    get_ctx(ctx).rpc().call("unloadwallet", name)
    print_success(f"Wallet '{name}' unloaded.")


@app.command("info")
@handle_errors
def wallet_info(ctx: typer.Context, wallet: Optional[str] = WalletOption) -> None:
    """Show detailed info about a wallet: balance, tx count, keypool, encryption state."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    print_json(rpc.call("getwalletinfo"))


# --- Addresses --------------------------------------------------------


@app.command("new-address")
@handle_errors
def new_address(
    ctx: typer.Context,
    label: str = typer.Option("", help="Optional label for the address."),
    address_type: str = typer.Option("bech32", "--type", help="legacy | p2sh-segwit | bech32 | bech32m"),
    wallet: Optional[str] = WalletOption,
) -> None:
    """Generate a new receiving address."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    address = rpc.call("getnewaddress", label, address_type)
    print_kv("New address", {"address": address, "type": address_type, "label": label or "(none)"})


@app.command("address-info")
@handle_errors
def address_info(
    ctx: typer.Context,
    address: str = typer.Argument(...),
    wallet: Optional[str] = WalletOption,
) -> None:
    """Show what the wallet knows about an address (ownership, script, keys)."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    print_json(rpc.call("getaddressinfo", address))


@app.command("address-groupings")
@handle_errors
def address_groupings(ctx: typer.Context, wallet: Optional[str] = WalletOption) -> None:
    """Group addresses that share ownership by transaction history."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    print_json(rpc.call("listaddressgroupings"))


# --- Balances and UTXOs -------------------------------------------------


@app.command("balance")
@handle_errors
def balance(
    ctx: typer.Context,
    min_conf: int = typer.Option(0, "--min-conf", help="Minimum confirmations to count a tx."),
    wallet: Optional[str] = WalletOption,
) -> None:
    """Total spendable balance."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    result = rpc.call("getbalance", "*", min_conf)
    print_kv("Balance", {"BTC": result})


@app.command("balances")
@handle_errors
def balances(ctx: typer.Context, wallet: Optional[str] = WalletOption) -> None:
    """Detailed balance breakdown: trusted, untrusted pending, immature."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    print_json(rpc.call("getbalances"))


@app.command("unspent")
@handle_errors
def unspent(
    ctx: typer.Context,
    min_conf: int = typer.Option(1, "--min-conf"),
    wallet: Optional[str] = WalletOption,
) -> None:
    """List unspent transaction outputs (UTXOs) owned by this wallet."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    result = rpc.call("listunspent", min_conf)
    print_rows(
        f"Unspent outputs ({len(result)})",
        ["txid", "vout", "address", "amount (BTC)", "confirmations", "spendable"],
        [[u["txid"], u["vout"], u.get("address", ""), u["amount"], u["confirmations"], u["spendable"]] for u in result],
    )


# --- Sending ------------------------------------------------------------


@app.command("send")
@handle_errors
def send(
    ctx: typer.Context,
    address: str = typer.Argument(..., help="Destination address."),
    amount: float = typer.Argument(..., help="Amount in BTC."),
    comment: str = typer.Option("", help="Private note stored locally with the transaction."),
    subtract_fee: bool = typer.Option(False, "--subtract-fee-from-amount", help="Take the network fee out of the sent amount."),
    wallet: Optional[str] = WalletOption,
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation prompt."),
) -> None:
    """Send BTC to a single address."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    print_kv("About to send", {"To": address, "Amount": f"{amount} BTC", "Subtract fee from amount": subtract_fee})
    if not yes and not confirm("Confirm sending this transaction?"):
        typer.echo("Cancelled.")
        raise typer.Exit()
    txid = rpc.call("sendtoaddress", address, amount, comment, "", subtract_fee)
    print_success(f"Sent. txid: {txid}")


@app.command("send-many")
@handle_errors
def send_many(
    ctx: typer.Context,
    outputs_json: str = typer.Argument(..., help='JSON object of {"address": amount, ...}.'),
    wallet: Optional[str] = WalletOption,
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation prompt."),
) -> None:
    """Send BTC to multiple addresses in a single transaction."""
    outputs = json.loads(outputs_json)
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    print_kv("About to send (batch)", {addr: f"{amt} BTC" for addr, amt in outputs.items()})
    if not yes and not confirm("Confirm sending this batch transaction?"):
        typer.echo("Cancelled.")
        raise typer.Exit()
    txid = rpc.call("sendmany", "", outputs)
    print_success(f"Sent. txid: {txid}")


@app.command("bump-fee")
@handle_errors
def bump_fee(
    ctx: typer.Context,
    txid: str = typer.Argument(..., help="txid of an unconfirmed wallet transaction (must be RBF-signaled)."),
    wallet: Optional[str] = WalletOption,
    yes: bool = typer.Option(False, "--yes", "-y"),
) -> None:
    """Replace-by-fee: rebroadcast an unconfirmed transaction with a higher fee."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    if not yes and not confirm(f"Bump the fee for {txid}?"):
        raise typer.Exit()
    print_json(rpc.call("bumpfee", txid))


@app.command("abandon-tx")
@handle_errors
def abandon_tx(
    ctx: typer.Context,
    txid: str = typer.Argument(...),
    wallet: Optional[str] = WalletOption,
    yes: bool = typer.Option(False, "--yes", "-y"),
) -> None:
    """Mark a stuck unconfirmed transaction as abandoned so its inputs become spendable again."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    if not yes and not confirm(f"Abandon transaction {txid}? This cannot be undone."):
        raise typer.Exit()
    rpc.call("abandontransaction", txid)
    print_success(f"Transaction {txid} marked abandoned.")


# --- Transaction history -------------------------------------------------


@app.command("transactions")
@handle_errors
def transactions(
    ctx: typer.Context,
    count: int = typer.Option(20, "--count", "-n"),
    wallet: Optional[str] = WalletOption,
) -> None:
    """Recent wallet transactions."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    result = rpc.call("listtransactions", "*", count)
    print_rows(
        "Recent transactions",
        ["txid", "category", "amount (BTC)", "confirmations", "time"],
        [[t["txid"], t["category"], t["amount"], t["confirmations"], t["time"]] for t in result],
    )


@app.command("tx")
@handle_errors
def get_wallet_tx(
    ctx: typer.Context,
    txid: str = typer.Argument(...),
    wallet: Optional[str] = WalletOption,
) -> None:
    """Full detail for one wallet transaction."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    print_json(rpc.call("gettransaction", txid))


# --- Locking, encryption, backup -----------------------------------------


@app.command("unlock")
@handle_errors
def unlock(
    ctx: typer.Context,
    timeout: int = typer.Option(60, help="Seconds before the wallet re-locks."),
    wallet: Optional[str] = WalletOption,
) -> None:
    """Decrypt the wallet in memory for `timeout` seconds so it can sign/send."""
    passphrase = prompt_secret("Wallet passphrase")
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    rpc.call("walletpassphrase", passphrase, timeout)
    print_success(f"Wallet unlocked for {timeout}s.")


@app.command("lock")
@handle_errors
def lock(ctx: typer.Context, wallet: Optional[str] = WalletOption) -> None:
    """Re-lock a wallet immediately."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    rpc.call("walletlock")
    print_success("Wallet locked.")


@app.command("encrypt")
@handle_errors
def encrypt(ctx: typer.Context, wallet: Optional[str] = WalletOption) -> None:
    """Encrypt an unencrypted wallet with a new passphrase (the node will shut down afterward)."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    typer.echo("This will encrypt the wallet and requires restarting bitcoind afterward.")
    if not confirm("Continue?"):
        raise typer.Exit()
    passphrase = prompt_secret("New passphrase")
    confirm_pass = prompt_secret("Confirm passphrase")
    if passphrase != confirm_pass:
        raise typer.BadParameter("Passphrases did not match.")
    result = rpc.call("encryptwallet", passphrase)
    print_success(str(result))


@app.command("change-passphrase")
@handle_errors
def change_passphrase(ctx: typer.Context, wallet: Optional[str] = WalletOption) -> None:
    """Change an encrypted wallet's passphrase."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    old = prompt_secret("Current passphrase")
    new = prompt_secret("New passphrase")
    confirm_new = prompt_secret("Confirm new passphrase")
    if new != confirm_new:
        raise typer.BadParameter("New passphrases did not match.")
    rpc.call("walletpassphrasechange", old, new)
    print_success("Passphrase changed.")


@app.command("backup")
@handle_errors
def backup(
    ctx: typer.Context,
    destination: str = typer.Argument(..., help="File path to write the wallet backup to."),
    wallet: Optional[str] = WalletOption,
) -> None:
    """Back up a wallet's data file to another location."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    rpc.call("backupwallet", destination)
    print_success(f"Wallet backed up to {destination}.")


@app.command("import-descriptors")
@handle_errors
def import_descriptors(
    ctx: typer.Context,
    descriptors_json: str = typer.Argument(..., help="JSON array of descriptor import requests (see Bitcoin Core docs for importdescriptors)."),
    wallet: Optional[str] = WalletOption,
) -> None:
    """Import one or more output descriptors (e.g. to restore or watch external keys)."""
    requests_list = json.loads(descriptors_json)
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    print_json(rpc.call("importdescriptors", requests_list))


# --- Signing --------------------------------------------------------------


@app.command("sign-message")
@handle_errors
def sign_message(
    ctx: typer.Context,
    address: str = typer.Argument(..., help="A legacy (non-segwit) address owned by this wallet."),
    message: str = typer.Argument(...),
    wallet: Optional[str] = WalletOption,
) -> None:
    """Sign a message with the private key of an address, proving ownership."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    signature = rpc.call("signmessage", address, message)
    print_kv("Signature", {"value": signature})


@app.command("verify-message")
@handle_errors
def verify_message(
    ctx: typer.Context,
    address: str = typer.Argument(...),
    signature: str = typer.Argument(...),
    message: str = typer.Argument(...),
) -> None:
    """Verify a message signature against an address (does not need wallet ownership)."""
    result = get_ctx(ctx).rpc().call("verifymessage", address, signature, message)
    print_kv("Verification", {"valid": result})


# --- PSBTs (partially signed bitcoin transactions) -------------------------


@app.command("create-psbt")
@handle_errors
def create_psbt(
    ctx: typer.Context,
    outputs_json: str = typer.Argument(..., help='JSON object of {"address": amount, ...}.'),
    wallet: Optional[str] = WalletOption,
) -> None:
    """Build a funded, unsigned PSBT paying the given outputs (for offline/hardware-wallet signing)."""
    outputs = json.loads(outputs_json)
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    print_json(rpc.call("walletcreatefundedpsbt", [], outputs))


@app.command("process-psbt")
@handle_errors
def process_psbt(
    ctx: typer.Context,
    psbt: str = typer.Argument(..., help="Base64-encoded PSBT."),
    wallet: Optional[str] = WalletOption,
) -> None:
    """Sign whatever inputs of a PSBT this wallet can sign."""
    rpc = _resolve_wallet_rpc(get_ctx(ctx), wallet)
    print_json(rpc.call("walletprocesspsbt", psbt))


@app.command("decode-psbt")
@handle_errors
def decode_psbt(ctx: typer.Context, psbt: str = typer.Argument(..., help="Base64-encoded PSBT.")) -> None:
    """Decode a PSBT's contents for inspection (doesn't need a wallet)."""
    print_json(get_ctx(ctx).rpc().call("decodepsbt", psbt))


@app.command("finalize-psbt")
@handle_errors
def finalize_psbt(ctx: typer.Context, psbt: str = typer.Argument(..., help="Base64-encoded, fully-signed PSBT.")) -> None:
    """Finalize a fully-signed PSBT into a broadcastable raw transaction."""
    print_json(get_ctx(ctx).rpc().call("finalizepsbt", psbt))
