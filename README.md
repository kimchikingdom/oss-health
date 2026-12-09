# oss-health

A zero-dependency Python CLI tool that audits local project directories or public GitHub repositories for open-source readiness. Built for **MLH Global Hack Week: Open Source Week**.

## Features

- **Zero external dependencies** — runs on Python 3.10+ using only the standard library.
- **Weighted readiness audit (0–100%)** across essential open-source standards:
  - `README` (25 pts)
  - `LICENSE` (25 pts)
  - `.gitignore` (15 pts)
  - `CONTRIBUTING` (15 pts)
  - `CODE_OF_CONDUCT` (10 pts)
  - `CI / Workflows` (10 pts)
- **Local & GitHub support** — audit any local directory or any public GitHub repo (`--github owner/repo`).
- **CI-friendly** — supports `--json` output and `--min-score <N>` exit codes for automated pipelines.

## Installation

Run directly with Python:

```bash
python3 oss_health.py --help
```

Or install locally as a CLI command:

```bash
pip install -e .
oss-health .
```

## Usage

```bash
# Audit the current directory
python3 oss_health.py

# Audit a specific local project
python3 oss_health.py /path/to/your/project

# Audit a public GitHub repository
python3 oss_health.py --github python/cpython

# Output JSON and enforce a minimum score of 80% in CI
python3 oss_health.py . --json --min-score 80
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) and our [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) before opening a pull request.

## License

This project is licensed under the [MIT License](LICENSE).
