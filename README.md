# NetraTax

[How to run NetraTax and what each file does](docs/PROJECT_GUIDE.md)

Run `.\start_backend.bat` in PowerShell from this folder, then open [NetraTax](http://127.0.0.1:5000).

See the [run guide](docs/RUN_NETRA.md) for accounts, datasets and tests, or browse the [documentation index](docs/README.md).

| Location | Contents |
| --- | --- |
| `tax-fraud-gnn/` | Flask application, model, training, evaluation, tests and optional React client |
| `NETRA_TAX/` | Dashboard pages and optional ASGI entry point |
| `new_datasets/` | Sample upload batches and dataset generators |
| `chatbot/` | Standalone chatbot and its sample data |
| `scripts/` | Standalone demos, legacy diagnostics and status report generator |
| `artifacts/legacy-graph/` | Earlier graph exports kept separately from the active model |
| `logs/` | Local server logs |
| `big/` | Local Python environment |

The two root CSV files support standalone loaders that read from the working directory. The dashboard uses the data under `tax-fraud-gnn/data/`.
