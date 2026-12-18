<p align="center">
  <img src="assets/banner.svg" alt="GDE Banner" width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img alt="AGPL-3.0-only" src="https://img.shields.io/badge/license-AGPL--3.0--only-0e7490?style=flat-square"></a>
  <img alt="Linux and macOS" src="https://img.shields.io/badge/platform-Linux%20%7C%20macOS-334155?style=flat-square">
  <img alt="Python 3" src="https://img.shields.io/badge/Python-3-2563eb?style=flat-square">
  <img alt="MCP stdio" src="https://img.shields.io/badge/MCP-stdio-047857?style=flat-square">
</p>

<p align="center"><a href="README.md">Bahasa Indonesia</a> &nbsp; / &nbsp; <strong>English</strong></p>

<p align="center"><a href="#local-installation">Install</a> &nbsp; · &nbsp; <a href="#test-recovery-without-google">Test restore</a> &nbsp; · &nbsp; <a href="#keys-and-migration">Keys</a> &nbsp; · &nbsp; <a href="#google-drive-optional">Drive</a> &nbsp; · &nbsp; <a href="#agent-mcp-optional">MCP</a> &nbsp; · &nbsp; <a href="#updates-and-troubleshooting">Update</a></p>

# Encrypt on your device. Save locally or to Drive.

GDE creates a new key for each backup and keeps it in a local vault. When you choose Google Drive, GDE uploads the encrypted archive under a random label. The original name stays on your device.

| Destination | Command | Result |
|---|---|---|
| **Local** | `gde --local demo.txt` | `./demo.txt.enc` |
| **Google Drive** | `gde demo.txt` | `gde_<label>.enc` |

> [!IMPORTANT]
> **Before deleting originals**, test recovery and store a separate key backup. The `.enc` file alone cannot recover your data without its matching key.

## Local installation

Use Git and Python 3 with `venv` and pip (examples tested on Python 3.12). Only Drive needs Node.js and a Google account. Run as your regular user.

```bash
git clone https://github.com/ZanderoDev/gde.git
cd gde
bash install.sh --lang=en
export PATH="$HOME/.local/bin:$PATH"
gde --version
```

The installer runs tests before replacing `gde` and `egd` in `~/.local/bin`. GDE uses its own environment in `~/.local/share/gde/venv`. Add the `export PATH` line to `~/.bashrc` or `~/.zshrc` if a new terminal cannot find `gde`.

## Test recovery without Google

```bash
(
  set -e
  cd "$(mktemp -d)"
  printf 'GDE test\n' > demo.txt
  gde --local demo.txt
  mkdir restore
  cd restore
  gde decrypt ../demo.txt.enc
  cmp ../demo.txt demo.txt && echo OK
)
```

![Example local encryption output](assets/terminal-en.svg)

`OK` means the bytes match. This adds one vault entry. CLI encryption and restore output go to the **current working directory**. Work outside the source folder to avoid including previous backups in the next one.

## Keys and migration

- `~/.config/gde/vault.db` stores keys, names, source paths, sizes and Drive IDs in SQLite without additional encryption. Protect your account and local disk.
- `gde export-keys` writes `~/.config/gde/vault-backup-*.json` (0600). **The JSON contains plaintext keys.** Move it to separate encrypted storage after each new backup. Keep it out of Git and sync folders.
- On a new machine run `gde import-keys /path/keys.json` from a trusted backup. Existing labels are skipped. Use `gde decrypt /path/data.enc` or authenticate Drive again and run `gde download LABEL`.
- Overwriting an `.enc` keeps its old key in the vault. Keep a separate copy of the old file if you need its contents.

## Google Drive (optional)

1. Install Node.js LTS (runner documents 18+) and check `node -v` and `npx -v`. Follow the [runner setup guide](https://github.com/piotr-agier/google-drive-mcp/blob/master/docs/setup.md) for OAuth configuration and scopes.
2. In [Google Cloud](https://console.cloud.google.com/), create a project and enable the Drive, Docs, Sheets, Slides and Calendar APIs per the runner guide. Configure consent and add your test account if required.
3. Create a **Desktop app** OAuth client. Download the JSON, replace the example path below and complete browser login.

```bash
mkdir -p "$HOME/.config/google-drive-mcp"
install -m 600 /path/client.json "$HOME/.config/google-drive-mcp/gcp-oauth.keys.json"
npx -y @piotr-agier/google-drive-mcp@2.15.0 auth
```

Test with disposable data. After upload, choose the local ID or label from `gde list` and restore in an empty directory.

```bash
printf 'Drive test\n' > drive-test.txt
gde drive-test.txt
gde list
```

`gde download 1` uses vault ID 1 as an example. Without a Drive ID the CLI looks for a local copy by name or label. For other locations use `gde decrypt` with the full path.

## Everyday use

| Command | Behavior |
|---|---|
| `gde --local ~/Documents --time 12h` | Starts immediately and repeats while running. Stop with Ctrl+C. |
| `gde ~/Documents -t 7d` | Periodic Drive backup. Interval units are `s m h d y`. |
| `gde set-lang en` | Persist `en` or `id` in config.json. `gde --lang id --help` applies once. |
| `--force`, `-f` | Skip overwrite confirmation. Restore into an empty directory first. |

Each local cycle creates `name.YYYYMMDD_HHMMSS.random.enc`. The `name.enc` link tracks the latest successful cycle. If a regular file or an unrelated link occupies that name, GDE warns and leaves it intact. Prune old versions manually.

## Architecture and limits

```mermaid
flowchart TD
    A["File or folder"] --> B["Local encryption"]
    B -->|"Key and metadata"| V[("vault.db")]
    B -->|"Encrypted archive"| C["GDE1 · .enc"]
    C -->|"--local"| D["Local disk"]
    C -->|"MCP"| G["Google Drive"]
```

Single files are processed directly. Folders become temporary ZIPs preserving symlinks, empty directories and Unix modes. The installer includes PyCryptodomex for 1 MiB chunks. Recovery requires disk space for temporary plaintext. GDE verifies the tag before writing to the destination. Legacy installs with only `cryptography` still load the full payload into RAM.

Each output uses ChaCha20-Poly1305 with a random 32-byte key and the label as AAD. Sizes below are bytes. The reader also accepts `EGD1`.

`GDE1 (4) | N (1) | label (N) | nonce (12) | ciphertext | tag (16)`

New labels use `gde_` + 16 hex digits (20 bytes). Drive receives `<label>.enc` via `uploadFile` and returns it via `downloadFile`. Size, timing and label remain visible. GDE launches npm runner version 2.15.0 with local user privileges.

## Agent MCP (optional)

This stdio server is separate from the Drive runner. Replace the absolute path with the result of `command -v gde`.

```json
{
  "mcpServers": {
    "gde": {
      "command": "/home/user/.local/bin/gde",
      "args": ["mcp", "--readonly"]
    }
  }
}
```

With `--readonly`, only `gde_list` and `gde_status` are available. Both can expose metadata. Normal mode adds `gde_encrypt`, `gde_decrypt`, `gde_download` and `gde_import_keys`. Key export via `gde_export_keys` requires normal mode and `GDE_MCP_ALLOW_EXPORT=1`. Restrict paths with `GDE_ALLOWED_ROOTS` (colon-separated) and use a trusted client.

## Updates and troubleshooting

Back up keys and stop schedules and MCP servers. Run these commands from the checkout and restart processes after tests pass.

```bash
git pull --ff-only
bash install.sh
gde test
```

### Troubleshooting

- **Exit 2** · A one-shot backup skipped items. Inspect warnings. `--allow-partial` changes the status to 0 without recovering missing items.
- **Upload failure** · The CLI attempts to save a local `.enc` and exits with code 1. Check both disk and Drive before retrying. A present `tokens.json` only indicates a token file exists. `gde test` does not verify OAuth.
- **Missing key** · Check the OS user and import your latest export. Local decryption can also prompt for a 64-character hex key.

Copyright © 2026 Zandero · [AGPL-3.0-only](LICENSE)
