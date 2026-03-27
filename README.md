# ghbom

GitHub Actions Bill of Materials scanner — find compromised actions in your organization's repositories.

## Installation

```bash
pip install ghbom
```

Or from source:

```bash
pip install -e .
```

## Usage

```bash
ghbom --org Wrentastic --concurrency 3
```

### Options

- `--org`: GitHub organization to scan (required)
- `--concurrency`: Number of repos to scan in parallel (default: 3, max: 20)
- `--format`: Output format — `text` (default), `json`, or `sarif`
- `--output`: Write output to file instead of stdout
- `--skip-existing`: Skip repos that haven't changed since last scan

### Output Formats

**Text** (default): Human-readable output
**JSON**: Machine-readable structured output
**SARIF**: GitHub code scanning compatible format for Security tab integration

## Development

```bash
pip install -e ".[dev]"
pytest
```

## Building

```bash
pip install -e ".[build]"
bash scripts/build.sh
```

## How It Works

1. Enumerates all repositories in the target organization via the GitHub CLI
2. Shallow-clones each repository to a temporary directory
3. Parses all `.github/workflows/*.yml` files
4. Extracts actions referenced in `steps.uses`
5. Matches actions against the embedded advisory database
6. Reports findings in the requested format
