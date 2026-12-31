# Running NetraTax locally

## Start the existing Windows installation

```powershell
Set-Location 'C:\OG TAX\GNN_DONE'
.\start_backend.bat
```

Open [NetraTax](http://127.0.0.1:5000/) after Flask prints its address. The [launcher](../start_backend.bat) runs [backend/app.py](../backend/app.py) with the Python 3.12 environment in `backend\.venv`. One process serves the HTML, static files and API. Keep it open during use and press **Ctrl+C** to stop it.

Sign in at [login](http://127.0.0.1:5000/login), then check [API status](http://127.0.0.1:5000/api/status) in that browser. Look for `"ready": true` and the company and invoice counts. If startup fails, run `.\backend\.venv\Scripts\python.exe -B -X utf8 backend\app.py` from the root to see the error.

## Set up a fresh checkout

Only run these commands if the local environment is missing. Installation requires Python 3.12 and access to the Python package index.

```powershell
py -3.12 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\start_backend.bat
```

The local `.env`, user accounts, encryption keys, private reports and upload database are excluded from Git. Preserve them separately when moving a working installation. A clean checkout will not include those records.

## Accounts and operation

- New accounts have the user role. Analysts and admins can upload files. Only admins can reset the dataset. Existing accounts retain their roles. A successful login upgrades legacy password hashes. If configured, `ADMIN_USER` and `ADMIN_PASSWORD` also work.
- Sessions expire after eight hours or a server restart. The browser uses a same-origin cookie. Programmatic clients can use the login response's `access_token` as a bearer token. Keep credentials and session tokens private.
- The app reads `data/accumulated/` first. When necessary it rebuilds the graph from the source records. Keep both the serving checkpoint `models/netra_gat_v1.pt` and the initial and reset checkpoint `models/best_model.pt`.
- Run a single server against the live files. The optional ASGI wrapper in [backend/main.py](../backend/main.py) uses [backend/requirements-asgi.txt](../backend/requirements-asgi.txt) and delegates to the dashboard routes.
- User PDFs go under `docs/reports/private/dashboard/`. A high-risk group contains at least two connected companies scoring above 0.7. Treat this as an investigation lead. Invoice trends count invoices involving at least one such company.

## Data and uploads

Upload companies with `company_id` or `GSTIN`. Invoices need `seller_id`, `buyer_id` and `amount`. Include `invoice_id` for deduplication. The loader combines `date` and `invoice_date` per row. CSV and XLSX are supported. Legacy XLS uses `xlrd`.

The upload index in `data/uploads/db.sqlite3` can refer to the shared CSVs in [datasets](../datasets/). A CSV with a matching filename and identical contents reuses that file. Different contents are stored separately. Keep the shared originals unchanged to preserve upload history. Generators write to `datasets/generated/`.

Uploads retrain on the full graph with a validation split and exclude unknown labels from the loss. Only one upload or reset can run at a time. The request remains open during training and other data requests may return HTTP 503. Cancellation takes effect at a checkpoint before saving. Handled errors roll back the active data, graph and model. A forced shutdown can interrupt multi-file writes.

## Offline checks

```powershell
.\backend\.venv\Scripts\python.exe -B -X utf8 scripts\datasets\verify_datasets.py
.\backend\.venv\Scripts\python.exe -B -X utf8 backend\test_runtime_integration.py
```

The integration test uses temporary copies of the data and model. External connections and Neo4j writes are disabled. Browser rendering, live chatbot responses and optional ASGI hosting are outside this test.

See the [file reference](PROJECT_GUIDE.md) and [folder audit](reports/PROJECT_FOLDER_AUDIT.md) for storage details.
