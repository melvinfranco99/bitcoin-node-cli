# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.0] - Unreleased

### Added
- Initial release: interactive menu and scriptable subcommands (`node`, `chain`, `mempool`, `network`, `wallet`, `tx`, `rpc`) for a Bitcoin Core node over JSON-RPC.
- Automatic `bitcoin.conf` / cookie-file discovery on Windows and Linux, with CLI flag and environment variable overrides.
- Wallet management: create/load/unload, addresses, balances, send, transaction history, message signing, PSBT basics, backups.
- Raw RPC console for any method not covered by a dedicated command.
- Install scripts for Windows (PowerShell) and Linux (bash).
