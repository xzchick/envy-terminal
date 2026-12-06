# Third-party components

This project's MIT license covers its own source and documentation, not downloaded model weights or third-party dependencies.

- [Ollama](https://github.com/ollama/ollama): local model runtime, installed separately.
- [Qwen4 35B-A3B](https://ollama.com/library/qwen4) ([model card](https://huggingface.co/Qwen/Qwen4-35B-A3B)): default model for `/fast` and `/deep`, downloaded by setup through Ollama. The Qwen team licenses it under Apache-2.0; consult the model card for current terms. This project does not include model weights.
- [uv](https://github.com/astral-sh/uv): environment and lockfile management.
- Python packages in `pyproject.toml` / `uv.lock`: HTTPX, Beautiful Soup, pypdf, DDGS, Rich, prompt-toolkit, keyring, and their dependencies. Their upstream licenses apply.
- Apple PDFKit/Vision/AppKit: used by the optional native OCR helper under the applicable Apple platform terms.

Public web providers, CourtListener, and PACER have independent access rules, fees where applicable, and usage limits. The project does not grant service rights or redistribute records.
