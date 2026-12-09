# Contributing to oss-health

Thank you for your interest in contributing to `oss-health`!

## Getting Started

1. Fork the repository and clone your fork locally.
2. Create a new branch: `git checkout -b feat/your-feature-name`
3. Make your changes while keeping the CLI zero-dependency (Python standard library only).
4. Run unit tests and self-audit before committing:
   - `python3 -m unittest discover -s tests -v`
   - `python3 oss_health.py . --min-score 100`
5. Push your branch and open a Pull Request.
