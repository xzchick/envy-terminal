# ENVY Terminal v0.2.2 (2026-12-08)

The release files, checksums and install steps are the same as in v0.1.0 below, with `v0.2.2` / `0.2.2` in the file names.

- A PDF attached with `/file` under a name that doesn't end in `.pdf` can be read page by page again. In v0.2.1, asking for its later pages failed with "This attachment is a text file". ENVY now treats an attachment as a PDF when its name ends in `.pdf` or its contents start with `%PDF`, the same test `/file` uses.

# ENVY Terminal v0.2.1 (2026-12-07)

The release files, checksums and install steps are the same as in v0.1.0 below, with `v0.2.1` / `0.2.1` in the file names.

- Long attached files are read to the end in `/fast`. When `/file` shows only the first part of a file, ENVY now tells the model how much is unread and where to continue, and every section includes a `next_offset`. Before this, `/fast` often answered from the first 24,000 characters and could say a file didn't mention something it did.
- Asking for PDF pages from a text attachment now returns a clear error that points to `read_source`, instead of a PDF parsing error.
- The model is told to cite an attached file by its source ID, such as `[S1]`.

# ENVY Terminal v0.2.0 (2026-12-05)

The release files, checksums and install steps are the same as in v0.1.0 below, with `v0.2.0` / `0.2.0` in the file names.

- `/fast` and `/deep` now both use Qwen4 35B-A3B (`qwen4:35b-a3b`, Apache-2.0). `/fast` turns thinking off. `/deep` turns it on and shows a `Thinking…` line instead of the reasoning.
- Both modes share one 65,536-token context (`ENVY_NUM_CTX`), so switching modes doesn't reload the model. Each mode uses the model card's sampling settings.
- Setup now checks that the Ollama server is 0.40.21 or newer (`envy --check-ollama`), then downloads `qwen4:35b-a3b`, about 37 GB, instead of `qwen3:8b`.
- Plan on about 40 GB of free disk and 48 GB or more of memory (64 GB+ is comfortable). On a smaller machine, set `ENVY_FAST_MODEL` and `ENVY_DEEP_MODEL` to a smaller model, such as `qwen3:8b`, and pull it yourself.
- Fable is retired: `scripts/install_fable.py`, its Modelfile and the Hugging Face Hub dev dependency are removed.
- Clearer messages when the model is missing or Ollama is too old. ENVY also warns at startup if the server is older than 0.40.21.

# ENVY Terminal v0.1.0 Release Notes (early release)

## Overview
ENVY Terminal is a local-first research, document analysis, and citation-auditing assistant for **macOS, Windows, and Linux**. It runs against a dedicated local loopback Ollama server (`127.0.0.1:11435`, `OLLAMA_NO_CLOUD=1`) and stores credentials exclusively in native OS credential stores (macOS Keychain, Windows Credential Manager, or Linux Secret Service).

## Release Artifacts

Each GitHub Release provides two distinct distribution tiers:

1. **Standalone Native OS Bundles (No Python or `uv` Required):**
   - `envy-terminal-v0.1.0-macos-arm64.tar.gz` — Standalone `bin/envy/envy` binary, prebuilt `bin/envy-ocr` Apple Vision PDF OCR helper, and `setup-envy.sh` / `start-envy.sh` launchers
   - `envy-terminal-v0.1.0-windows-x86_64.zip` — Standalone `bin\envy\envy.exe` binary and `setup-envy.ps1` / `start-envy.ps1` PowerShell launchers
   - `envy-terminal-v0.1.0-linux-x86_64.tar.gz` — Standalone `bin/envy/envy` binary and `setup-envy.sh` / `start-envy.sh` launchers
2. **Universal Python Packages (For Existing Python 3.12+ / `uv` / `pip` Environments):**
   - `envy_terminal-0.1.0-py3-none-any.whl` — Pure-Python wheel (not a standalone OS installer)
   - `envy_terminal-0.1.0.tar.gz` — Source distribution
3. **Checksums:**
   - `SHA256SUMS.txt` — SHA-256 checksums for every archive, wheel, sdist and the SBOM
   - `SHA256SUMS.txt.sigstore.json` — Sigstore (keyless) signature for `SHA256SUMS.txt`
   - `sbom.cdx.json` — CycloneDX SBOM of every package inside the release

> **Privacy & Model Policy:** No Ollama model weights (`.gguf`), private databases, chat histories, or credentials are bundled in any release artifact. Install [Ollama](https://ollama.com/download) separately; the setup launcher pulls `qwen3:8b` locally when you run setup.

## Verify Checksums Before Installing

### macOS and Linux
```sh
shasum -a 256 --ignore-missing -c SHA256SUMS.txt
```
*(Note: On macOS, if Gatekeeper quarantines an unsigned downloaded archive, verify the SHA-256 digest above first, then run `xattr -dr com.apple.quarantine envy-terminal-v0.1.0-macos-*`.)*

### Windows PowerShell
```powershell
$expected = (Select-String -Path .\SHA256SUMS.txt -Pattern 'envy-terminal-v0.1.0-windows-x86_64.zip').Line.Split(' ')[0]
$actual = (Get-FileHash .\envy-terminal-v0.1.0-windows-x86_64.zip -Algorithm SHA256).Hash.ToLower()
if ($actual -ne $expected) { throw "SHA-256 mismatch: $actual != $expected" } else { "SHA-256 verified: $actual" }
```

## Quick Start (Standalone Bundle)

### macOS and Linux
```sh
tar -xzf envy-terminal-v0.1.0-<os>-<arch>.tar.gz
cd envy-terminal-v0.1.0-<os>-<arch>
sh ./setup-envy.sh
sh ./start-envy.sh
```

### Windows PowerShell
```powershell
Expand-Archive .\envy-terminal-v0.1.0-windows-x86_64.zip -DestinationPath .
cd .\envy-terminal-v0.1.0-windows-x86_64
powershell -ExecutionPolicy Bypass -File .\setup-envy.ps1
powershell -ExecutionPolicy Bypass -File .\start-envy.ps1
```
