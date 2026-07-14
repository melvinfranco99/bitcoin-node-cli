# bitcoin-node-cli

An interactive, open-source command-line client for a **Bitcoin Core** node (`bitcoind`). It talks to your already-running node over its standard JSON-RPC API, so you can inspect the chain, the mempool, and your peers, and create/manage wallets — receive, send, sign, build PSBTs — all from one terminal tool. Works on **Windows** and **Linux**.

> **This tool does not implement a Bitcoin node, wallet cryptography, or consensus rules itself.** It is a client for [Bitcoin Core](https://bitcoincore.org/), the reference implementation. You need `bitcoind` (or `bitcoin-qt`) installed and running — this project gives you a fast, scriptable, and interactive way to use everything it exposes.

## Features

- **Interactive menu** — run `bitcoin-node-cli` with no arguments to get a guided, menu-driven interface. No need to memorize commands.
- **Scriptable subcommands** — every menu action is also a direct command (`bitcoin-node-cli wallet balance`, `bitcoin-node-cli node summary`, ...) for scripting and automation.
- **Full node visibility**: chain sync status, blocks, mempool, fee estimation, peers, ban list, network totals.
- **Wallet management**: create/load/unload wallets, generate addresses, check balances, view UTXOs and transaction history, send BTC (single or batch), replace-by-fee, sign/verify messages, encrypt/backup wallets, import descriptors, build and sign PSBTs.
- **Raw RPC console** — run any RPC method the node supports, for anything not covered by a dedicated command.
- **Zero-config on a default install** — autodetects `bitcoin.conf` and cookie-file authentication on both Windows and Linux; override anything with flags or environment variables.
- **Multi-network** — mainnet, testnet, regtest, signet.

## Installation

Requires Python 3.9+ and an already-installed, running Bitcoin Core node.

### Linux / macOS

```bash
git clone https://github.com/melvinfranco99/bitcoin-node-cli.git
cd bitcoin-node-cli
./scripts/install_linux.sh
source .venv/bin/activate
bitcoin-node-cli
```

### Windows (PowerShell)

```powershell
git clone https://github.com/melvinfranco99/bitcoin-node-cli.git
cd bitcoin-node-cli
.\scripts\install_windows.ps1
.\.venv\Scripts\Activate.ps1
bitcoin-node-cli
```

### Manual install (either OS)

```bash
pip install .
bitcoin-node-cli
```

## Quick start

Start `bitcoind` first (Bitcoin Core must already be installed and running — see [bitcoin.org/en/download](https://bitcoin.org/en/download)). Then:

```bash
# Launch the interactive menu
bitcoin-node-cli

# Or use direct commands:
bitcoin-node-cli node summary
bitcoin-node-cli chain block 800000
bitcoin-node-cli mempool fee-estimate --blocks 6
bitcoin-node-cli network peers

bitcoin-node-cli wallet create my-wallet
bitcoin-node-cli wallet new-address --wallet my-wallet
bitcoin-node-cli wallet balance --wallet my-wallet
bitcoin-node-cli wallet send bc1q... 0.001 --wallet my-wallet

# Anything not covered by a dedicated command:
bitcoin-node-cli rpc call getblockcount
bitcoin-node-cli rpc call getblock <hash> 2
```

Run `bitcoin-node-cli --help` or `bitcoin-node-cli <group> --help` (e.g. `wallet --help`) to see every available command.

## Connecting to your node

By default, `bitcoin-node-cli` autodetects your node the same way `bitcoin-cli` does:

1. Looks for `bitcoin.conf` in the default datadir (`%APPDATA%\Bitcoin` on Windows, `~/.bitcoin` on Linux/macOS).
2. Reads `rpcuser`/`rpcpassword` from it if present, respecting `[main]`/`[test]`/`[regtest]`/`[signet]` sections.
3. If no password is configured, falls back to **cookie authentication** (the `.cookie` file Bitcoin Core generates automatically) — this is the default and recommended setup, and needs no configuration at all.

You can override any of this:

```bash
bitcoin-node-cli --chain regtest --rpcuser myuser --rpcpassword mypass node summary
bitcoin-node-cli --rpcconnect 192.168.1.50 --rpcport 8332 node summary
bitcoin-node-cli --datadir /custom/bitcoin-datadir node summary
```

Or via environment variables: `BITCOIN_RPC_HOST`, `BITCOIN_RPC_PORT`, `BITCOIN_RPC_USER`, `BITCOIN_RPC_PASSWORD`, `BITCOIN_RPC_COOKIE_FILE`, `BITCOIN_DATADIR`, `BITCOIN_CHAIN`, `BITCOIN_RPC_WALLET`.

## Command groups

| Group | Covers |
|---|---|
| `node` | `summary`, `blockchain-info`, `network-info`, `mining-info`, `mempool-info`, `uptime`, `net-totals`, `index-info` |
| `chain` | `best-hash`, `block`, `block-header`, `block-stats`, `difficulty`, `tips` |
| `mempool` | `list`, `entry`, `ancestors`, `descendants`, `fee-estimate` |
| `network` | `peers`, `connection-count`, `add-node`, `disconnect-node`, `banned`, `ban`, `unban` |
| `wallet` | lifecycle (`list`, `create`, `load`, `unload`, `info`), addresses, balances/UTXOs, sending, transaction history, locking/encryption/backup, message signing, PSBTs |
| `tx` | `get`, `decode`, `utxo`, `proof`, `verify-proof`, `validate-address`, `create-multisig` |
| `rpc` | `call <method> [params...]`, `help [method]` — raw access to anything the node supports |

## Security notes

- **Never expose your node's RPC port to the internet.** This tool, like `bitcoin-cli`, is meant to talk to `127.0.0.1` or a trusted LAN address only.
- Prefer **cookie authentication** (the default when no `rpcpassword` is set) over a hardcoded `rpcuser`/`rpcpassword`, since the cookie rotates on every node restart and isn't stored in your shell history or config files.
- Wallet passphrases are always read through a masked prompt — they are never accepted as a plain command-line argument or written to any log.
- Commands that move funds or expose secrets (sending, fee bumping, signing) always ask for explicit confirmation before calling the node, unless you pass `--yes`.
- Treat this tool like you would `bitcoin-cli` or any other wallet software: anyone with access to your terminal and a running, unlocked wallet can spend from it.

## Development

```bash
pip install -e ".[dev]"
pytest
```

Unit tests cover config resolution and the RPC client with mocks — no live node required. To test against a real node without risking funds, run Bitcoin Core in regtest mode:

```bash
bitcoind -regtest -daemon -rpcuser=test -rpcpassword=test
bitcoin-node-cli --chain regtest --rpcuser test --rpcpassword test node summary
bitcoin-node-cli --chain regtest --rpcuser test --rpcpassword test wallet create test-wallet
bitcoin-node-cli --chain regtest --rpcuser test --rpcpassword test rpc call generatetoaddress 101 "$(bitcoin-node-cli --chain regtest --rpcuser test --rpcpassword test wallet new-address --wallet test-wallet | grep -oE '[a-z0-9]{20,}')"
```

## License

[MIT](LICENSE)

## Contributing

Issues and pull requests are welcome. This project intentionally stays a thin, well-tested client over Bitcoin Core's own RPC API rather than reimplementing wallet or consensus logic.
