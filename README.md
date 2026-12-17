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

Run the program (it processes the sample
orders and prints the results and the sales report):

```bash
python ecommerce.py
```

Run the test script:

```bash
python test.py
```

Each check prints `PASS` or `FAIL`, followed by a summary such as `50/50 tests passed`.
The script exits with an error code if any check fails.

## Duplicate Orders

Within one call, a repeated ID of an already paid order is rejected. To also reject it
across batches, pass the same `processed_ids` set to every `process_all_orders` call
that uses the same inventory. The IDs are kept in memory only, so they are lost when
the program closes.Data is kept in memory only; this is a known limitation for this learning project.