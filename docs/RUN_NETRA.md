# Running NetraTax locally

In PowerShell, use the existing Python 3.12 environment from the project root.

```powershell
Set-Location 'C:\OG TAX\GNN_DONE'
.\start_backend.bat
```

Open [the dashboard sign-in page](http://127.0.0.1:5000). This serves the HTML pages and API from one Flask process. Use Ctrl+C to stop it. There is no need to start React or a second API.

- Existing accounts retain their assigned roles. A successful login upgrades a legacy password hash. If configured, the local ADMIN_USER and ADMIN_PASSWORD environment variables also work. New accounts receive the user role. Analysts and admins can upload files. Only admins can reset the dataset.
- Sessions expire after eight hours or a server restart. The browser uses a same-origin session cookie. Programmatic clients can use the login response's access_token as a Bearer token. Do not share credentials or tokens.
- Sign in before opening [API status](http://127.0.0.1:5000/api/status). A missing cache triggers graph reconstruction. The serving checkpoint is models/netra_gat_v1.pt inside tax-fraud-gnn. The original best_model.pt is retained as the initial model. The separate trainer uses its own checkpoint filenames.
- Upload companies with company_id or GSTIN. Use seller_id, buyer_id and amount in invoices, with an invoice_id for deduplication. Date and invoice_date are merged per row. CSV and XLSX are supported. Legacy XLS needs xlrd. Uploads retrain on the full graph with a validation split. Unknown labels are excluded from the loss. This is not a claim of accuracy on independent data.
- Only one upload or reset can run at a time. A request remains open during training. Other data requests can return HTTP 503 until the update finishes. Cancellation takes effect at a checkpoint before saving. Rollback protects the active data, graph and model against handled errors. Raw uploaded files and their upload logs are retained. A forced shutdown during publication can interrupt multi-file writes.
- This is a local single-process service. Optional ASGI hosting uses NETRA_TAX/backend/main.py and requirements-dashboard-asgi.txt. Start only one server against these files. The ASGI entry point delegates to the same dashboard routes. The former demonstration responses and automatically generated FastAPI docs are no longer served. Legacy paths use the shared dashboard schema, which differs from the former sample API.
- Reports are one-page PDFs saved per user under docs/reports/private/dashboard. A high-risk group means at least two connected companies with scores above 0.7. It is an investigation lead. The invoice trend counts invoices involving at least one such high-risk company.

## Regression checks

```powershell
.\big\Scripts\python.exe -B -X utf8 tax-fraud-gnn\test_runtime_integration.py
```

The checks use temporary copies of the current data and model. They disable external connections and Neo4j writes. The optional chatbot provider, browser rendering and ASGI dependencies are outside this test. For a fresh Python environment, the dashboard dependencies are listed in requirements-dashboard.txt.

