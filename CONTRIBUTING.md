# Contributing

Use Python 3.11+ and a clean virtual environment. Install with `python -m pip install -e .`. Run `python -m unittest discover -s tests -v` and follow [validation](docs/VALIDATION.md).

Keep pull requests focused. Include a minimal synthetic regression and its expected timeline. Test simultaneous events, missing evidence and UTC offsets. Explain any change in status or rule semantics. Preserve redaction, local-only operation and explicit unknown coverage. Regenerate the illustration with `python scripts/timeline.py`. Never share live access data. See [SECURITY.md](SECURITY.md).
