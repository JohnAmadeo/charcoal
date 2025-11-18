# Charcoal

Charcoal is a Git workflow tool that helps manage stacked pull requests and branching workflows.

## Requirements

- Python >= 3.12
- Git >= 2.34
- GitHub CLI (gh) >= 2.0.0

## Installation

### Development Installation

```bash
pip install -e .
```

Or with Python 3.12 explicitly:

```bash
python3.12 -m pip install -e .
```

### Install with Development Dependencies

```bash
pip install -e ".[dev]"
```

## Usage

```bash
# Show version
charcoal --version

# Show help
charcoal --help
```

## Development

### Running Tests

```bash
pytest
```

### Linting

```bash
ruff check .
```

### Building

```bash
echo "success"
```

## Platform Support

- Operating Systems: Linux (Ubuntu 22.04 LTS and 24.04 LTS)
- CPU Architectures: x86_64 and arm64

## License

No license declared (proprietary). Do not publish publicly unless a license is later added.
