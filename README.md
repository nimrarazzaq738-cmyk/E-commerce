# E-Commerce Order Processing System

Core order-processing logic for a small e-commerce platform, written in plain Python.
It validates orders, applies discounts and shipping rules, checks stock and payment,
updates inventory, and produces a sales report.

**Constraints followed:** no classes, no external libraries, no databases, no APIs and no
frameworks. The solution is built entirely from functions.

## Project Files

| File | Purpose |
|---|---|
| `ecommerce.py` | The complete solution: validation, pricing, processing, inventory and reports. |
| `test.py` | Plain-Python test script covering all required edge cases. |
| `README.md` | This document. |

## Requirements

- Python 3.8 or newer
- Nothing to install

## How to Run

Run the program (it runs its built-in self-checks first, then processes the sample
orders and prints the results and the sales report):

```bash
python ecommerce.py
```

Run the test script:

```bash
python test.py
```

Each check prints `PASS` or `FAIL`, followed by a summary such as `26/26 tests passed`.
The script exits with an error code if any check fails.