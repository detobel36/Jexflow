# Getting Started

## Overview

Jexflow executes web scraping workflows defined entirely in JSON. It requires minimal dependencies and can be run programmatically in Python or via the Command Line Interface (CLI).

## Dependencies

Install Jexflow directly from its GitHub repository (Python 3.12 or newer):

```bash
python -m pip install "jexflow @ git+https://github.com/detobel36/Jexflow.git"
```

This installs Jexflow and its runtime dependencies. For local development,
the additional tools and dependencies used for tests and the preview app are
listed in [`requirements.txt`](../requirements.txt).

---

## Running Scrapers via CLI

Jexflow includes a CLI for executing and testing JSON scrapers without writing Python code.

### Usage & Example

You can run an example config from the repository:

```bash
python -m jexflow examples/getting_started.json
```

**Options:**
- `config`: Path to a JSON configuration file, or a raw JSON string.
- `-o`, `--output`: Path to write JSON results (if omitted, results print to `stdout`).
- `--indent`: JSON output indentation level (default: `2`).

Save results directly to a file:

```bash
python -m jexflow examples/getting_started.json -o results.json
```

---

## Using Jexflow in Python

Execute scrapers inside Python applications:

```python
from jexflow import Scraper

scraper = Scraper("examples/getting_started.json")
results = scraper.run()

for item in results:
    print(item)
```

---

**Next:** Proceed to [Configuration Structure](configuration-structure.md) to learn how to structure JSON configurations.
