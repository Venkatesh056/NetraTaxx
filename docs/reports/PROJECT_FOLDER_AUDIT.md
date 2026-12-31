# NetraTax folder and duplicate cleanup

Open `C:\OG TAX\GNN_DONE` in your editor. Run [start_backend.bat](../../start_backend.bat) from that folder. The [run guide](../RUN_NETRA.md) covers setup and tests, and the [file reference](../PROJECT_GUIDE.md) lists the current files.

## What moved

| Previous location | Current location |
| --- | --- |
| `NETRA_TAX/frontend/` and `tax-fraud-gnn/static/` | [frontend](../../frontend/) and [frontend/static](../../frontend/static/) |
| `tax-fraud-gnn/app.py` and its model code | [backend/app.py](../../backend/app.py) and [backend/src](../../backend/src/) |
| `NETRA_TAX/backend/main.py` | [Optional ASGI entry point](../../backend/main.py) |
| `tax-fraud-gnn/models/` and `tax-fraud-gnn/data/` | [models](../../models/) and [data](../../data/) |
| `new_datasets/` and the root sample CSVs | [datasets](../../datasets/) for sample files and [scripts/datasets](../../scripts/datasets/) for generators and checks |
| `big/` and `requirements-dashboard.txt` | Local `backend/.venv/` and [requirements.txt](../../requirements.txt) |
| Older interfaces, graph exports and standalone diagnostics | [Archive](../../archive/README.md) |

The dashboard reads accumulated records, graph files and weights from their respective folders. Keep both model checkpoints. The fallback model is used for reset and the current model serves predictions.

## Duplicate removal

For each of the 11 pairs, one file was retained with the original bytes. The 11 removed copies accounted for 3,174,132 bytes, about 3.03 MiB. The check used file sizes, SHA-256 digests and direct byte comparison. A follow-up scan found no remaining exact duplicates among nonempty project files.

| Removed copies | Files retained | How they are used |
| ---: | --- | --- |
| 1 | [Shared PNG logo](../../frontend/static/images/logo.png) | Sign-in and navigation load this asset. |
| 2 | [Companies](../../datasets/companies.csv) and [invoices](../../datasets/invoices.csv) | Sample tools and the standalone chatbot share these data files. |
| 4 | Company and invoice files for batches 01 and 02 in `datasets/` | The upload index now points here for the copies previously under `20251210/`. |
| 4 | Company and invoice files for batches 03 and 04 in `datasets/` | The upload index now points here for the copies previously under `20260124/`. |

The two SVG logo versions differed by a final newline. The [vector logo](../../frontend/images/netra-logo.svg) is now shared. The unused API client, empty interaction script, standalone registration page and generated package metadata were removed separately. The existing registration URLs redirect to the signup view. Empty Python package markers were retained.

The duplicate check excludes installed dependencies, version control metadata, editor state, caches, private runtime files, logs and backups. The eight duplicate upload files were checked separately against their shared originals. The byte count measures repeated file contents removed, before the space used by local recovery files.

## Upload history

The local SQLite index in `data/uploads/db.sqlite3` retained all **42** upload records. The migration changed only the file path in **14** records associated with the **eight** consolidated CSV files. The database passed its integrity check and the other fields matched the pre-migration copy.

The remaining **28** records referred to missing files before the reorganization. Their original entries are preserved. Some names and row counts resemble existing datasets, but those details cannot establish that the contents were identical.

New CSV uploads reuse a shared sample when both its filename and bytes match. The application saves other content separately, even if the filename matches. The trainer reads the saved upload history to keep the two files in a batch together. Generators write to `datasets/generated/` so they leave originals intact.

## Recovery and verification

The parent Git repository remains at the project root. Local recovery files under `archive/local-history/` include `uploads-before-layout.sqlite3` and the former nested repository metadata in `tax-fraud-gnn.git/`. Keep those files private. They are excluded from Git.

The root launcher served the landing and login pages and shared assets on port 5000. The model loaded 4,868 companies and 20,627 invoices. Offline checks exercised registration, login, page routes, prediction, reports, upload reuse, cancellation, rollback, training, restart and reset on temporary data. Dataset verification covered 11 company and invoice pairs. The tests did not call external providers or write to Neo4j.
