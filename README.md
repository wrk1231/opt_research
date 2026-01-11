# Opt Research

Synthetic option data generation with arbitrage-free guarantees using SVI volatility surface parameterization.

## Environment Setup

This project uses the existing `mk_opt_local` conda environment:

```bash
# Activate the environment
conda activate mk_opt_local

# Install the package in editable mode
pip install -e .

# Install development dependencies (if needed)
pip install -e ".[dev]"
```

**Environment Details:**
- Python: 3.12.12
- numpy: 2.3.2
- pandas: 2.3.2
- scipy: 1.16.3
- pytest: 9.0.2
- black: 25.12.0

## Usage

Generate synthetic option data:

```bash
python -m opt_research.data_generator
```

Run tests:

```bash
pytest
```
