# Agent guide: capability-oriented-dsa

For coding agents and new contributors. This file is a map. It links to the authoritative documents and does not repeat them.

## What this repository is
Data-structure algorithms behind one governed entry point, with no runtime dependency. Source is `src/`; `standalone/` is generated from it.

## Where the truth lives
| Question | Authoritative document |
|---|---|
| What is it and how is it designed? | [README](README.md), [architecture](docs/architecture.md) |
| Names of concepts and settings | [Vocabulary](docs/vocabulary.md), [configuration](docs/configuration.md) |
| Why was it built this way? | [Decision records](docs/adr/) |
| How do I change it? | [CONTRIBUTING](CONTRIBUTING.md) |
| How is code written? | The [coding standard](https://github.com/subhamviky/e2a-framework/blob/main/docs/coding-standard.md) |

If documents disagree, say so in your change and fix the documentation; do not pick silently.

## How code is written here
Full standard: [coding standard](https://github.com/subhamviky/e2a-framework/blob/main/docs/coding-standard.md).

State
- Pass request data through parameters: `ctx` (read-only) and a typed state. Never store it on `self`.
- `self` holds only what belongs to the class for its whole life: clients, stores, limits, settings, locks.
- Return one result. If a method handles several items, return `data`, `failed_keys` and `messages`.
- At most five parameters besides `self` and `ctx`. Above that, use a typed state or a frozen dataclass.
- Never rename an E2A hook parameter, a state field, or a stored or public name.

Names
- keys: `order_keys` | table: `order_list` | table by key: `orders_by_key`
- structure: `order_state` or `order` | changed by the method: `order_draft` | context: `ctx`
- output: `result.data`, `result.failed_keys`, `result.messages`
- local: `total_amount` | class-wide: `self._limits` | constant: `MAX_ITEMS`
- No single letters or generic names such as `data`, `raw` or `item` for parameters.

Working order
1. Read the requirement or design. If behaviour changes, change that text first and get it agreed.
2. Write the code and the test.
3. Update the README, design documents and changelog.
4. Run the verify commands below.

Existing code: apply this to what you add or change. Do not rename other code on the way.

## Verify before you finish
```bash
python -m pip install -e ".[dev]"
ruff check . && ruff format --check .
mypy
python tools/build_standalone.py --check
pytest --cov
```

## Rules for changes
- The [rules of the codebase](CONTRIBUTING.md#rules-of-the-codebase) apply in full: layers, direct kernels, atomic mutations, descriptors.
- Where they and the coding standard differ, those rules win here: kernels return plain data, for example.
- The public API is not renamed to fit the standard.
- Never weaken a test to make it pass. A person creates tags and releases.
