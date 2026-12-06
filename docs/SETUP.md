# Install ENVY Terminal

## Requirements

ENVY Terminal supports macOS, Windows, and Linux:

- **macOS**: Uses `~/Library/Application Support/ENVY Terminal`, macOS Keychain, and builds the optional Apple Vision PDF OCR helper (`envy-ocr`) when Xcode Command Line Tools (`xcode-select --install`) are installed.
- **Windows**: Uses `%LOCALAPPDATA%\ENVY Terminal` (protected with explicit `D:P` NTFS DACLs granting access only to the current user SID, `SYSTEM`, and `BUILTIN\Administrators`), Windows Credential Manager, and PowerShell launchers (`scripts/setup.ps1`, `scripts/start.ps1`).
- **Linux**: Uses `${XDG_DATA_HOME:-~/.local/share}/envy-terminal` (`0700`/`0600`), freedesktop Secret Service keyring, and POSIX shell launchers (`scripts/setup.sh`, `scripts/start.sh`).

Install from the official sources:

- [Ollama](https://ollama.com/download) 0.40.21 or newer, for macOS, Windows, or Linux
- [uv](https://docs.astral.sh/uv/getting-started/installation/) for managed Python and dependencies
- Git and, on macOS for scanned-PDF OCR, Apple's Command Line Tools: `xcode-select --install`

Open a new Terminal after installing these tools. `command -v ollama`, `command -v uv`, and `git --version` should work. No Homebrew or MacPorts assumption is built into the scripts.

Memory planning is approximate, not a compatibility guarantee. The default model, Qwen4 35B-A3B (`qwen4:35b-a3b`), is a download of about 37 GB, so keep about 40 GB of disk free. Plan on 48 GB or more of RAM or unified memory; 64 GB or more is comfortable. Both modes share one copy of the model. Document context and other apps increase usage, so check actual memory pressure. On a smaller machine, use a smaller model instead (see [Fast and deep mode](#fast-and-deep-mode)).

## Clone or download

Clone this repository using its GitHub **Code** button, or download and extract the source ZIP. In Terminal, change into the `envy-terminal` folder.

```sh
# macOS and Linux
sh scripts/setup.sh
sh scripts/start.sh
```

```powershell
# Windows PowerShell 5.1 or PowerShell 7
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
```

`setup.sh` creates `.venv` using locked dependencies and Python 3.12. It starts/reuses Ollama at `127.0.0.1:11435`, checks that this server is Ollama 0.40.21 or newer (`envy --check-ollama`), downloads `qwen4:35b-a3b` (~37 GB), and builds the OCR helper if the Swift compiler is available. It does not copy chats or credentials from an existing ENVY installation. The public project has a separate `ENVY Terminal` data folder and Keychain namespace.

If Ollama is already running at that address, the script reuses it; make sure it is your intended local-only service. Environment variables in this launcher cannot change a service that was started elsewhere. The launcher starts its own service with `OLLAMA_NO_CLOUD=1` and a loopback-only host. See [Ollama's FAQ](https://docs.ollama.com/faq) for server configuration.

For development against an already downloaded model, `ENVY_SKIP_PULL=1 sh scripts/setup.sh` skips the pull. If you use that option without the model installed, chat will report a missing model.

## Fast and deep mode

Both modes use `qwen4:35b-a3b` by default. Read its [model card](https://huggingface.co/Qwen/Qwen4-35B-A3B) for license and limitations.

- `/fast` sends `think: false`, so the answer starts right away.
- `/deep` sends `think: true`. The model reasons first; ENVY shows a `Thinking…` line, not the reasoning.

Both modes use the same 65,536-token context (`ENVY_NUM_CTX`), so Ollama keeps one loaded copy when you switch. Each mode uses the model card's sampling settings for that mode. Ollama older than 0.40.21 cannot download this model, so setup stops with a message if the server is older.

On a smaller machine, set `ENVY_FAST_MODEL` and `ENVY_DEEP_MODEL` to a smaller Ollama model, such as `qwen3:8b`. Run setup with `ENVY_SKIP_PULL=1` (or `-SkipModels` on Windows), then pull the model yourself with `OLLAMA_HOST=127.0.0.1:11435 ollama pull qwen3:8b`. If the deep-mode model cannot think, ENVY answers without thinking. Neither mode promises zero refusals or unlimited context.

## Launch and configure

Run `sh scripts/start.sh` from the repository. For a custom existing local Ollama endpoint:

```sh
export ENVY_OLLAMA_URL=http://127.0.0.1:11434
uv run --locked --no-editable envy
```

The Python client rejects non-loopback model endpoints. Optional variables are documented in `.env.example`; that file is not loaded automatically. Model overrides are `ENVY_FAST_MODEL` and `ENVY_DEEP_MODEL`; both default to `qwen4:35b-a3b`. The mode label shows the model in use and whether thinking is on. `ENVY_NUM_CTX` sets the context size for both modes.

## Updates and removal

Pull reviewed updates, then run `uv sync --locked --no-editable`. Keep private data outside Git. To stop a chat, use `/quit`; Ollama stays available and unloads idle models after the configured keep-alive period. Do not kill every Python or Ollama process just to stop ENVY.

To remove the project, remove its checkout and `.venv`. Separately review the `ENVY Terminal` support directory, explicitly saved exports, and ENVY Keychain entries. Use `/account-remove` before deleting the environment if you want the app to remove its own credentials. Model removal is a separate deliberate Ollama action; other apps may share those models.
