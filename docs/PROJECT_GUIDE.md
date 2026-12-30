# NetraTax • Run guide and file reference

## Start the dashboard on Windows

Open PowerShell and run these commands using the existing Python 3.12 environment.

```powershell
Set-Location 'C:\OG TAX\GNN_DONE'
.\start_backend.bat
```

1. Keep the terminal open. The first launch may rebuild the transaction graph. Wait for Flask to show the server address.
2. Open [NetraTax](http://127.0.0.1:5000) and sign in. You can register a read-only account. Analysts and admins can upload datasets. Only admins can reset data.
3. Open [API status](http://127.0.0.1:5000/api/status) in the same browser. Look for `"ready": true` and the company and invoice counts.
4. Use the [dashboard](http://127.0.0.1:5000/dashboard) to explore the data. Press **Ctrl+C** in PowerShell to stop the server.

**One server is enough.** The launcher runs `tax-fraud-gnn/app.py`, which serves both the API and the pages in `NETRA_TAX/frontend/`. React, Streamlit and FastAPI are optional. Run only one backend against the live dataset.

### Troubleshooting and tests

- If the launcher closes before you can read an error, run `.\big\Scripts\python.exe -X utf8 .\tax-fraud-gnn\app.py` directly from the project root.
- If `big\Scripts\python.exe` is missing, create the environment with `py -3.12 -m venv big`, then run `.\big\Scripts\python.exe -m pip install -r requirements-dashboard.txt`. Installation requires internet access.
- If the API returns 401, sign in again at the same address. Restarting the server ends the previous session.
- To check the application without changing live data, run the following from the project root. The test copies data into a temporary folder and disables external connections.

```powershell
.\big\Scripts\python.exe -B -X utf8 .\tax-fraud-gnn\test_runtime_integration.py
```

## Find a file

[Main backend](#main-backend) · [Dashboard](#dashboard) · [Data and models](#data-and-models) · [Samples](#samples) · [Tools](#tools) · [Optional interfaces](#optional-interfaces) · [Older web assets](#older-web-assets) · [Documentation](#documentation) · [Workspace](#workspace)

Each heading gives a folder relative to the project root. Each row describes one file. Use **Ctrl+F** to find a filename. The inventory covers 294 files including this guide. It excludes Git internals, the `big/` environment, installed Node packages and Python bytecode caches. Private files are named without exposing their contents.

### Files created during use

| Path | Purpose |
| --- | --- |
| `tax-fraud-gnn/models/netra_gat_v1.pt` | Stores the serving model weights after initialization or training. |
| `tax-fraud-gnn/data/processed/graphs/graph_data.pt` | Caches the normalized graph tensors for faster startup. |
| `tax-fraud-gnn/data/processed/graphs/node_mappings.pkl` | Connects company IDs to graph rows and records the source fingerprint. |
| `docs/reports/private/dashboard/<user>/` | Holds each user's generated PDF reports and JSON metadata. |
| `docs/reports/evaluation/EVALUATION_REPORT.md` | Summarizes evaluation results when an evaluation runner is used. |

## Main backend

Start with the root launcher and the Flask app. Training and setup scripts are separate utilities.

### Project root

| File | What it contains |
| --- | --- |
| [`.env`](../.env) | Local settings and credentials for the dashboard. Keep private. |
| [`.gitignore`](../.gitignore) | Lists files Git should ignore. |
| [`README.md`](../README.md) | Introduces NetraTax and its main folders. |
| [`companies.csv`](../companies.csv) | Sample companies for standalone loaders. |
| [`invoices.csv`](../invoices.csv) | Sample transactions for standalone loaders. |
| [`requirements-dashboard.txt`](../requirements-dashboard.txt) | Lists Python packages for the Flask dashboard. |
| [`start_backend.bat`](../start_backend.bat) | Starts the dashboard using the Windows big environment. |
| [`start_backend.sh`](../start_backend.sh) | Starts the dashboard with a Unix-style big environment. |

### `tax-fraud-gnn/`

| File | What it contains |
| --- | --- |
| [`accuracy_model.py`](../tax-fraud-gnn/accuracy_model.py) | Evaluates model accuracy and loss. |
| [`analyze_datasets.py`](../tax-fraud-gnn/analyze_datasets.py) | Profiles input CSVs using legacy local paths. |
| [`app.py`](../tax-fraud-gnn/app.py) | Runs Flask routes, login, graph scoring, uploads and reports. |
| [`chatbot.py`](../tax-fraud-gnn/chatbot.py) | Runs the Streamlit assistant for the GNN data. |
| [`chatbot_requirements.txt`](../tax-fraud-gnn/chatbot_requirements.txt) | Lists packages for the GNN chatbot. |
| [`check_model_accuracy.py`](../tax-fraud-gnn/check_model_accuracy.py) | Runs a quick model accuracy check. |
| [`config.py`](../tax-fraud-gnn/config.py) | Defines shared project settings. |
| [`gds_analytics.py`](../tax-fraud-gnn/gds_analytics.py) | Runs NetworkX analysis and optional Neo4j synchronization. |
| [`init_project.py`](../tax-fraud-gnn/init_project.py) | Creates Python package marker files. |
| [`neo4j_client.py`](../tax-fraud-gnn/neo4j_client.py) | Manages the Neo4j driver. |
| [`neo4j_queries.py`](../tax-fraud-gnn/neo4j_queries.py) | Defines reusable Neo4j queries. |
| [`pipeline.py`](../tax-fraud-gnn/pipeline.py) | Exports a graph from an invoice CSV using legacy paths. |
| [`prepare_real_data.py`](../tax-fraud-gnn/prepare_real_data.py) | Prepares company and invoice data from older local paths. |
| [`requirements.txt`](../tax-fraud-gnn/requirements.txt) | Lists the wider training and research dependencies. |
| [`run_everything.bat`](../tax-fraud-gnn/run_everything.bat) | Runs an older Windows training and deployment sequence. |
| [`run_pipeline.py`](../tax-fraud-gnn/run_pipeline.py) | Coordinates the data preparation and training pipeline. |
| [`scores.py`](../tax-fraud-gnn/scores.py) | Calculates evaluation scores and feature importance. |
| [`setup.bat`](../tax-fraud-gnn/setup.bat) | Runs Windows setup steps. |
| [`setup.py`](../tax-fraud-gnn/setup.py) | Defines the installable Python package. |
| [`setup.sh`](../tax-fraud-gnn/setup.sh) | Runs Unix setup steps. |
| [`start_all.bat`](../tax-fraud-gnn/start_all.bat) | Launches the older combined Flask and React workflow. |
| [`start_backend.ps1`](../tax-fraud-gnn/start_backend.ps1) | Starts Flask with the project Python interpreter in PowerShell. |
| [`start_chatbot.bat`](../tax-fraud-gnn/start_chatbot.bat) | Launches the Streamlit chatbot on Windows. |
| [`start_chatbot.sh`](../tax-fraud-gnn/start_chatbot.sh) | Launches the Streamlit chatbot on Unix. |
| [`start_react_dev.bat`](../tax-fraud-gnn/start_react_dev.bat) | Starts the Vite development server on Windows. |
| [`test_backend.py`](../tax-fraud-gnn/test_backend.py) | Checks basic backend endpoints. |
| [`test_incremental_learning.py`](../tax-fraud-gnn/test_incremental_learning.py) | Tests incremental learning functions on sample data. |
| [`test_incremental_process.py`](../tax-fraud-gnn/test_incremental_process.py) | Exercises processing of a temporary upload. |
| [`test_runtime_integration.py`](../tax-fraud-gnn/test_runtime_integration.py) | Tests dashboard workflows on isolated copies of project data. |
| [`test_upload_integration.py`](../tax-fraud-gnn/test_upload_integration.py) | Checks upload integration with model updates. |
| [`train_from_uploads.py`](../tax-fraud-gnn/train_from_uploads.py) | Trains a model using saved upload files. |
| [`train_gnn_model.py`](../tax-fraud-gnn/train_gnn_model.py) | Builds graph data and trains a GNN. |
| [`venv_run.bat`](../tax-fraud-gnn/venv_run.bat) | Runs Python commands using an older Windows environment path. |
| [`venv_run.ps1`](../tax-fraud-gnn/venv_run.ps1) | Wraps Python commands in a PowerShell environment launcher. |
| [`verify_incremental_learning.py`](../tax-fraud-gnn/verify_incremental_learning.py) | Checks imports, signatures and data structures for learning. |
| [`verify_setup.py`](../tax-fraud-gnn/verify_setup.py) | Checks folders, files and installed dependencies. |

### `tax-fraud-gnn/src/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../tax-fraud-gnn/src/__init__.py) | Marks the shared Python source package. |
| [`crypto.py`](../tax-fraud-gnn/src/crypto.py) | Provides file encryption, decryption and key handling. |
| [`db.py`](../tax-fraud-gnn/src/db.py) | Creates and queries the SQLite upload log. |

### `tax-fraud-gnn/src/gnn_models/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../tax-fraud-gnn/src/gnn_models/__init__.py) | Marks the model package. |
| [`train_gnn.py`](../tax-fraud-gnn/src/gnn_models/train_gnn.py) | Defines the GNN detector and model training classes. |

### `tax-fraud-gnn/src/graph_construction/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../tax-fraud-gnn/src/graph_construction/__init__.py) | Marks the graph construction package. |
| [`build_graph.py`](../tax-fraud-gnn/src/graph_construction/build_graph.py) | Builds NetworkX and PyTorch Geometric graphs. |

### `tax-fraud-gnn/src/data_processing/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../tax-fraud-gnn/src/data_processing/__init__.py) | Marks the data preparation package. |
| [`clean_data.py`](../tax-fraud-gnn/src/data_processing/clean_data.py) | Cleans input data and creates features. |
| [`generate_sample_data.py`](../tax-fraud-gnn/src/data_processing/generate_sample_data.py) | Generates example company and invoice CSVs. |

### `tax-fraud-gnn/src/utils/`

| File | What it contains |
| --- | --- |
| [`hetero_graph_utils.py`](../tax-fraud-gnn/src/utils/hetero_graph_utils.py) | Converts graph formats for heterogeneous GNN training. |

## Dashboard

These are the HTML pages and browser assets served by Flask.

### `NETRA_TAX/frontend/`

| File | What it contains |
| --- | --- |
| [`admin.html`](../NETRA_TAX/frontend/admin.html) | Shows the administrator interface. |
| [`chatbot.html`](../NETRA_TAX/frontend/chatbot.html) | Provides the chat interface for investigation questions. |
| [`fraud-analysis.html`](../NETRA_TAX/frontend/fraud-analysis.html) | Lists companies and filters their risk scores. |
| [`graph-visualizer.html`](../NETRA_TAX/frontend/graph-visualizer.html) | Displays interactive company networks. |
| [`index.html`](../NETRA_TAX/frontend/index.html) | Displays dashboard metrics, charts and alerts. |
| [`invoices.html`](../NETRA_TAX/frontend/invoices.html) | Searches invoices and shows counterparty risk. |
| [`login.html`](../NETRA_TAX/frontend/login.html) | Provides sign-in and account registration. |
| [`register.html`](../NETRA_TAX/frontend/register.html) | Older signup page whose route now opens the login form. |
| [`reports.html`](../NETRA_TAX/frontend/reports.html) | Creates, lists, opens and deletes PDF reports. |
| [`upload.html`](../NETRA_TAX/frontend/upload.html) | Submits datasets and tracks or cancels processing. |

### `NETRA_TAX/frontend/js/`

| File | What it contains |
| --- | --- |
| [`api-client.js`](../NETRA_TAX/frontend/js/api-client.js) | Alternative client for search and risk requests. |
| [`api.js`](../NETRA_TAX/frontend/js/api.js) | Shared API client for sessions, analytics, uploads and reports. |
| [`dashboard.js`](../NETRA_TAX/frontend/js/dashboard.js) | Loads dashboard charts, tables and chat actions. |
| [`fraud-analysis.js`](../NETRA_TAX/frontend/js/fraud-analysis.js) | Fetches, filters and displays company risk details. |
| [`interactions.js`](../NETRA_TAX/frontend/js/interactions.js) | Handles interactive page behavior. |
| [`premium-effects.js`](../NETRA_TAX/frontend/js/premium-effects.js) | Adds visual interactions and transitions. |
| [`utils.js`](../NETRA_TAX/frontend/js/utils.js) | Provides formatting, notification and theme helpers. |

### `NETRA_TAX/frontend/css/`

| File | What it contains |
| --- | --- |
| [`animations.css`](../NETRA_TAX/frontend/css/animations.css) | Defines interface animations. |
| [`dashboard.css`](../NETRA_TAX/frontend/css/dashboard.css) | Styles dashboard charts and layout. |
| [`effects.css`](../NETRA_TAX/frontend/css/effects.css) | Adds visual effects to interface elements. |
| [`premium.css`](../NETRA_TAX/frontend/css/premium.css) | Adds enhanced page and component styles. |
| [`style.css`](../NETRA_TAX/frontend/css/style.css) | Defines common page styles. |

### `NETRA_TAX/frontend/images/`

| File | What it contains |
| --- | --- |
| [`netra-logo.svg`](../NETRA_TAX/frontend/images/netra-logo.svg) | Vector logo used by the dashboard. |

## Data and models

Startup prefers accumulated records, then processed files, then raw inputs. The archived exports are separate.

### `tax-fraud-gnn/models/`

| File | What it contains |
| --- | --- |
| [`best_model.pt`](../tax-fraud-gnn/models/best_model.pt) | Initial GNN weights used when the serving checkpoint is absent. |

### `tax-fraud-gnn/data/`

| File | What it contains |
| --- | --- |
| [`users.json`](../tax-fraud-gnn/data/users.json) | Stores local user profiles, roles and password hashes. Keep private. |

### `tax-fraud-gnn/data/accumulated/`

| File | What it contains |
| --- | --- |
| [`companies_accumulated.csv`](../tax-fraud-gnn/data/accumulated/companies_accumulated.csv) | Merged company records used at startup. |
| [`invoices_accumulated.csv`](../tax-fraud-gnn/data/accumulated/invoices_accumulated.csv) | Merged invoice records used at startup. |
| [`upload_history.json`](../tax-fraud-gnn/data/accumulated/upload_history.json) | Records dataset updates and available validation results. |

### `tax-fraud-gnn/data/processed/`

| File | What it contains |
| --- | --- |
| [`companies_processed.csv`](../tax-fraud-gnn/data/processed/companies_processed.csv) | Cleaned company data for fallback and reset. |
| [`company_features.csv`](../tax-fraud-gnn/data/processed/company_features.csv) | Stores engineered company features. |
| [`invoices_processed.csv`](../tax-fraud-gnn/data/processed/invoices_processed.csv) | Cleaned invoice data for fallback and reset. |
| [`model_predictions.csv`](../tax-fraud-gnn/data/processed/model_predictions.csv) | Contains previously exported model scores. |

### `tax-fraud-gnn/data/processed/graphs/`

| File | What it contains |
| --- | --- |
| [`networkx_graph.gpickle`](../tax-fraud-gnn/data/processed/graphs/networkx_graph.gpickle) | Caches the NetworkX transaction graph. |

### `tax-fraud-gnn/data/raw/`

| File | What it contains |
| --- | --- |
| [`companies.csv`](../tax-fraud-gnn/data/raw/companies.csv) | Original company inputs for data preparation. |
| [`invoices.csv`](../tax-fraud-gnn/data/raw/invoices.csv) | Original invoice inputs for data preparation. |

### `tax-fraud-gnn/data/secure/`

| File | What it contains |
| --- | --- |
| [`key.key`](../tax-fraud-gnn/data/secure/key.key) | Local encryption key for file utilities. Keep private. |

### `tax-fraud-gnn/data/uploads/`

| File | What it contains |
| --- | --- |
| [`db.sqlite3`](../tax-fraud-gnn/data/uploads/db.sqlite3) | SQLite database of uploaded files and metadata. |

### `tax-fraud-gnn/data/uploads/20251210/`

| File | What it contains |
| --- | --- |
| [`dataset_01_companies_complete.csv`](../tax-fraud-gnn/data/uploads/20251210/dataset_01_companies_complete.csv) | Uploaded company records and features for batch 01. |
| [`dataset_01_invoices.csv`](../tax-fraud-gnn/data/uploads/20251210/dataset_01_invoices.csv) | Uploaded invoice transactions for batch 01. |
| [`dataset_02_companies_complete.csv`](../tax-fraud-gnn/data/uploads/20251210/dataset_02_companies_complete.csv) | Uploaded company records and features for batch 02. |
| [`dataset_02_invoices.csv`](../tax-fraud-gnn/data/uploads/20251210/dataset_02_invoices.csv) | Uploaded invoice transactions for batch 02. |

### `tax-fraud-gnn/data/uploads/20260124/`

| File | What it contains |
| --- | --- |
| [`dataset_03_companies_complete.csv`](../tax-fraud-gnn/data/uploads/20260124/dataset_03_companies_complete.csv) | Uploaded company records and features for batch 03. |
| [`dataset_03_invoices.csv`](../tax-fraud-gnn/data/uploads/20260124/dataset_03_invoices.csv) | Uploaded invoice transactions for batch 03. |
| [`dataset_04_companies_complete.csv`](../tax-fraud-gnn/data/uploads/20260124/dataset_04_companies_complete.csv) | Uploaded company records and features for batch 04. |
| [`dataset_04_invoices.csv`](../tax-fraud-gnn/data/uploads/20260124/dataset_04_invoices.csv) | Uploaded invoice transactions for batch 04. |

### `tax-fraud-gnn/evaluation/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../tax-fraud-gnn/evaluation/__init__.py) | Introduces the evaluation package. |
| [`collect_predictions.py`](../tax-fraud-gnn/evaluation/collect_predictions.py) | Collects model predictions across datasets. |
| [`evaluators.py`](../tax-fraud-gnn/evaluation/evaluators.py) | Computes classification metrics such as F1 and ROC AUC. |
| [`run_evaluation.py`](../tax-fraud-gnn/evaluation/run_evaluation.py) | Evaluates saved predictions and writes reports. |
| [`run_standalone_evaluation.py`](../tax-fraud-gnn/evaluation/run_standalone_evaluation.py) | Runs standalone evaluation with a synthetic fallback. |

### `tax-fraud-gnn/evaluation/data/`

| File | What it contains |
| --- | --- |
| [`predictions.csv`](../tax-fraud-gnn/evaluation/data/predictions.csv) | Tabular prediction export. |
| [`predictions.jsonl`](../tax-fraud-gnn/evaluation/data/predictions.jsonl) | One prediction record per line for evaluation. |

### `artifacts/legacy-graph/`

| File | What it contains |
| --- | --- |
| [`company_nodes.csv`](../artifacts/legacy-graph/company_nodes.csv) | Archived company nodes and their features. |
| [`graph_data.pt`](../artifacts/legacy-graph/graph_data.pt) | Earlier PyTorch Geometric graph export. |
| [`invoice_edges.csv`](../artifacts/legacy-graph/invoice_edges.csv) | Archived transaction links between companies. |
| [`node_mapping.pkl`](../artifacts/legacy-graph/node_mapping.pkl) | Maps archived company identifiers to graph indices. |
| [`raw_tensors.pt`](../artifacts/legacy-graph/raw_tensors.pt) | Stores earlier feature, edge and label tensors. |

## Samples

Match the company and invoice files by batch number. Uploading them to the dashboard changes the active dataset.

### `new_datasets/`

| File | What it contains |
| --- | --- |
| [`dataset_01_companies_complete.csv`](../new_datasets/dataset_01_companies_complete.csv) | Sample company records and features for batch 01. |
| [`dataset_01_invoices.csv`](../new_datasets/dataset_01_invoices.csv) | Sample invoice transactions for batch 01. |
| [`dataset_02_companies_complete.csv`](../new_datasets/dataset_02_companies_complete.csv) | Sample company records and features for batch 02. |
| [`dataset_02_invoices.csv`](../new_datasets/dataset_02_invoices.csv) | Sample invoice transactions for batch 02. |
| [`dataset_03_companies_complete.csv`](../new_datasets/dataset_03_companies_complete.csv) | Sample company records and features for batch 03. |
| [`dataset_03_invoices.csv`](../new_datasets/dataset_03_invoices.csv) | Sample invoice transactions for batch 03. |
| [`dataset_04_companies_complete.csv`](../new_datasets/dataset_04_companies_complete.csv) | Sample company records and features for batch 04. |
| [`dataset_04_invoices.csv`](../new_datasets/dataset_04_invoices.csv) | Sample invoice transactions for batch 04. |
| [`dataset_05_companies_complete.csv`](../new_datasets/dataset_05_companies_complete.csv) | Sample company records and features for batch 05. |
| [`dataset_05_invoices.csv`](../new_datasets/dataset_05_invoices.csv) | Sample invoice transactions for batch 05. |
| [`dataset_06_companies_complete.csv`](../new_datasets/dataset_06_companies_complete.csv) | Sample company records and features for batch 06. |
| [`dataset_06_invoices.csv`](../new_datasets/dataset_06_invoices.csv) | Sample invoice transactions for batch 06. |
| [`dataset_07_companies_complete.csv`](../new_datasets/dataset_07_companies_complete.csv) | Sample company records and features for batch 07. |
| [`dataset_07_invoices.csv`](../new_datasets/dataset_07_invoices.csv) | Sample invoice transactions for batch 07. |
| [`dataset_08_companies_complete.csv`](../new_datasets/dataset_08_companies_complete.csv) | Sample company records and features for batch 08. |
| [`dataset_08_invoices.csv`](../new_datasets/dataset_08_invoices.csv) | Sample invoice transactions for batch 08. |
| [`dataset_09_companies_complete.csv`](../new_datasets/dataset_09_companies_complete.csv) | Sample company records and features for batch 09. |
| [`dataset_09_invoices.csv`](../new_datasets/dataset_09_invoices.csv) | Sample invoice transactions for batch 09. |
| [`dataset_10_companies_complete.csv`](../new_datasets/dataset_10_companies_complete.csv) | Sample company records and features for batch 10. |
| [`dataset_10_invoices.csv`](../new_datasets/dataset_10_invoices.csv) | Sample invoice transactions for batch 10. |
| [`generate_complete_datasets.py`](../new_datasets/generate_complete_datasets.py) | Generates ten batches of company data with engineered features. |
| [`generate_datasets.py`](../new_datasets/generate_datasets.py) | Creates synthetic transaction datasets. |
| [`graph_builder.py`](../new_datasets/graph_builder.py) | Builds a graph of companies and invoices from input files. |
| [`test_graph_builder.py`](../new_datasets/test_graph_builder.py) | Tests graph construction with sample inputs. |
| [`verify_datasets.py`](../new_datasets/verify_datasets.py) | Checks the generated datasets. |

## Tools

Some older checks expect different ports. Use the regression command above for the current dashboard.

### `scripts/`

| File | What it contains |
| --- | --- |
| [`demo_graph_integration.py`](../scripts/demo_graph_integration.py) | Demonstrates graph building with the sample batches. |
| [`incremental_learning_status_report.py`](../scripts/incremental_learning_status_report.py) | Writes a historical description of the learning workflow. |
| [`startup_check.py`](../scripts/startup_check.py) | Checks ports and pages for an older deployment. |
| [`test_flask.py`](../scripts/test_flask.py) | Starts a small mock Flask server on port 5001. |
| [`verify_incremental_learning_system.py`](../scripts/verify_incremental_learning_system.py) | Checks the earlier incremental learning implementation. |
| [`verify_system.py`](../scripts/verify_system.py) | Checks directories, dependencies and older API endpoints. |

### `logs/`

| File | What it contains |
| --- | --- |
| [`server.log`](../logs/server.log) | Contains historical server output and request logs. |

## Optional interfaces

Only NETRA_TAX/backend/main.py wraps the current dashboard for ASGI. The other API modules and clients include earlier implementations.

### `NETRA_TAX/`

| File | What it contains |
| --- | --- |
| [`test_backend_connection.html`](../NETRA_TAX/test_backend_connection.html) | Provides a manual browser test for earlier API connections. |

### `NETRA_TAX/backend/`

| File | What it contains |
| --- | --- |
| [`main.py`](../NETRA_TAX/backend/main.py) | Mounts the Flask dashboard inside an optional FastAPI server. |
| [`requirements-dashboard-asgi.txt`](../NETRA_TAX/backend/requirements-dashboard-asgi.txt) | Lists dependencies for optional ASGI hosting. |
| [`requirements.txt`](../NETRA_TAX/backend/requirements.txt) | Lists dependencies for the older FastAPI implementation. |

### `NETRA_TAX/backend/app/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../NETRA_TAX/backend/app/__init__.py) | Marks the older API application package. |
| [`main.py`](../NETRA_TAX/backend/app/main.py) | Initializes the separate versioned FastAPI application. |

### `NETRA_TAX/backend/app/core/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../NETRA_TAX/backend/app/core/__init__.py) | Marks the configuration package. |
| [`config.py`](../NETRA_TAX/backend/app/core/config.py) | Defines API settings and paths. |
| [`security.py`](../NETRA_TAX/backend/app/core/security.py) | Handles authentication tokens and password checks. |

### `NETRA_TAX/backend/app/fraud/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../NETRA_TAX/backend/app/fraud/__init__.py) | Marks the fraud detection package. |
| [`detection_engine.py`](../NETRA_TAX/backend/app/fraud/detection_engine.py) | Calculates entity risk and returns fraud analysis results. |

### `NETRA_TAX/backend/app/models/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../NETRA_TAX/backend/app/models/__init__.py) | Marks the API models package. |
| [`schemas.py`](../NETRA_TAX/backend/app/models/schemas.py) | Defines Pydantic request and response formats. |

### `NETRA_TAX/backend/app/routers/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../NETRA_TAX/backend/app/routers/__init__.py) | Marks the versioned route package. |
| [`auth.py`](../NETRA_TAX/backend/app/routers/auth.py) | Handles sign-in, registration and token refresh. |
| [`files.py`](../NETRA_TAX/backend/app/routers/files.py) | Handles uploads, graph building and batch jobs. |
| [`fraud.py`](../NETRA_TAX/backend/app/routers/fraud.py) | Exposes company and invoice risk searches. |
| [`system.py`](../NETRA_TAX/backend/app/routers/system.py) | Returns health, configuration and system statistics. |

### `NETRA_TAX/backend/app/services/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../NETRA_TAX/backend/app/services/__init__.py) | Marks the versioned services package. |
| [`upload_service.py`](../NETRA_TAX/backend/app/services/upload_service.py) | Validates uploaded CSVs and builds transaction graphs. |

### `NETRA_TAX/backend/routers/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../NETRA_TAX/backend/routers/__init__.py) | Marks the older router package. |
| [`auth.py`](../NETRA_TAX/backend/routers/auth.py) | Implements JWT authentication routes. |
| [`file.py`](../NETRA_TAX/backend/routers/file.py) | Accepts and validates CSV uploads. |
| [`fraud.py`](../NETRA_TAX/backend/routers/fraud.py) | Provides company and invoice risk endpoints. |
| [`report.py`](../NETRA_TAX/backend/routers/report.py) | Generates PDF audit summaries. |
| [`system.py`](../NETRA_TAX/backend/routers/system.py) | Exposes health and model information. |
| [`visualize.py`](../NETRA_TAX/backend/routers/visualize.py) | Supplies network and group visualization data. |

### `NETRA_TAX/backend/services/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../NETRA_TAX/backend/services/__init__.py) | Marks the older services package. |
| [`inference.py`](../NETRA_TAX/backend/services/inference.py) | Runs fraud predictions with the loaded model. |
| [`model_loader.py`](../NETRA_TAX/backend/services/model_loader.py) | Loads model weights, datasets and graph mappings. |
| [`pattern_detection.py`](../NETRA_TAX/backend/services/pattern_detection.py) | Looks for suspicious transaction patterns. |

### `NETRA_TAX/backend/utils/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../NETRA_TAX/backend/utils/__init__.py) | Marks the backend utility package. |
| [`logging_config.py`](../NETRA_TAX/backend/utils/logging_config.py) | Configures application logging. |

### `tax-fraud-gnn/src/api/`

| File | What it contains |
| --- | --- |
| [`__init__.py`](../tax-fraud-gnn/src/api/__init__.py) | Marks the standalone API package. |
| [`app.py`](../tax-fraud-gnn/src/api/app.py) | Provides an earlier Flask prediction API. |

### `tax-fraud-gnn/dashboard/`

| File | What it contains |
| --- | --- |
| [`app.py`](../tax-fraud-gnn/dashboard/app.py) | Provides the separate Streamlit fraud dashboard. |

### `chatbot/`

| File | What it contains |
| --- | --- |
| [`chatbot.py`](../chatbot/chatbot.py) | Runs the standalone chatbot against its local CSVs. |
| [`requirements.txt`](../chatbot/requirements.txt) | Lists dependencies for the standalone chatbot. |

### `chatbot/.streamlit/`

| File | What it contains |
| --- | --- |
| [`secrets.toml`](../chatbot/.streamlit/secrets.toml) | Stores local Streamlit credentials. Keep private. |
| [`secrets.toml.example`](../chatbot/.streamlit/secrets.toml.example) | Shows the expected Streamlit secrets format. |

### `chatbot/data/`

| File | What it contains |
| --- | --- |
| [`companies.csv`](../chatbot/data/companies.csv) | Sample company records for the standalone chatbot. |
| [`invoices.csv`](../chatbot/data/invoices.csv) | Sample invoices for the standalone chatbot. |

### `tax-fraud-gnn/frontend/`

| File | What it contains |
| --- | --- |
| [`.gitignore`](../tax-fraud-gnn/frontend/.gitignore) | Lists ignored React build and dependency files. |
| [`build.bat`](../tax-fraud-gnn/frontend/build.bat) | Builds the React client on Windows. |
| [`build.sh`](../tax-fraud-gnn/frontend/build.sh) | Builds the React client on Unix. |
| [`index.html`](../tax-fraud-gnn/frontend/index.html) | Hosts the React application root. |
| [`package.json`](../tax-fraud-gnn/frontend/package.json) | Defines frontend dependencies and npm commands. |
| [`vite.config.js`](../tax-fraud-gnn/frontend/vite.config.js) | Configures Vite and proxies API calls to Flask. |

### `tax-fraud-gnn/frontend/src/`

| File | What it contains |
| --- | --- |
| [`App.css`](../tax-fraud-gnn/frontend/src/App.css) | Styles the application shell. |
| [`App.jsx`](../tax-fraud-gnn/frontend/src/App.jsx) | Defines navigation and the dashboard and company routes. |
| [`index.css`](../tax-fraud-gnn/frontend/src/index.css) | Sets global React page styles. |
| [`main.jsx`](../tax-fraud-gnn/frontend/src/main.jsx) | Mounts React and redirects unauthenticated requests to login. |
| [`theme.css`](../tax-fraud-gnn/frontend/src/theme.css) | Defines theme colors and shared appearance. |

### `tax-fraud-gnn/frontend/src/components/`

| File | What it contains |
| --- | --- |
| [`ChartCard.css`](../tax-fraud-gnn/frontend/src/components/ChartCard.css) | Styles graph cards. |
| [`ChartCard.jsx`](../tax-fraud-gnn/frontend/src/components/ChartCard.jsx) | Loads Plotly charts from API endpoints. |
| [`CompanyModal.css`](../tax-fraud-gnn/frontend/src/components/CompanyModal.css) | Styles company detail dialogs. |
| [`CompanyModal.jsx`](../tax-fraud-gnn/frontend/src/components/CompanyModal.jsx) | Displays a selected company in a dialog. |
| [`CompanyTable.css`](../tax-fraud-gnn/frontend/src/components/CompanyTable.css) | Styles the company results table. |
| [`CompanyTable.jsx`](../tax-fraud-gnn/frontend/src/components/CompanyTable.jsx) | Lists companies and requests individual details. |
| [`FilterPanel.css`](../tax-fraud-gnn/frontend/src/components/FilterPanel.css) | Styles search and filter controls. |
| [`FilterPanel.jsx`](../tax-fraud-gnn/frontend/src/components/FilterPanel.jsx) | Collects company filters. |
| [`MetricCard.css`](../tax-fraud-gnn/frontend/src/components/MetricCard.css) | Styles summary metrics. |
| [`MetricCard.jsx`](../tax-fraud-gnn/frontend/src/components/MetricCard.jsx) | Displays a single dashboard metric. |
| [`Navbar.css`](../tax-fraud-gnn/frontend/src/components/Navbar.css) | Styles the navigation bar. |
| [`Navbar.jsx`](../tax-fraud-gnn/frontend/src/components/Navbar.jsx) | Provides React navigation links. |

### `tax-fraud-gnn/frontend/src/pages/`

| File | What it contains |
| --- | --- |
| [`Analytics.css`](../tax-fraud-gnn/frontend/src/pages/Analytics.css) | Styles the analytics view. |
| [`Analytics.jsx`](../tax-fraud-gnn/frontend/src/pages/Analytics.jsx) | Defines an analytics view outside the current route list. |
| [`Companies.css`](../tax-fraud-gnn/frontend/src/pages/Companies.css) | Styles the company listing page. |
| [`Companies.jsx`](../tax-fraud-gnn/frontend/src/pages/Companies.jsx) | Loads companies and applies search filters. |
| [`Dashboard.css`](../tax-fraud-gnn/frontend/src/pages/Dashboard.css) | Styles the React dashboard. |
| [`Dashboard.jsx`](../tax-fraud-gnn/frontend/src/pages/Dashboard.jsx) | Displays overview statistics and charts. |

## Older web assets

These assets belong to earlier templates. For the current interface, start in NETRA_TAX/frontend.

### `tax-fraud-gnn/templates/`

| File | What it contains |
| --- | --- |
| [`404.html`](../tax-fraud-gnn/templates/404.html) | Earlier page for missing routes. |
| [`500.html`](../tax-fraud-gnn/templates/500.html) | Earlier page for server errors. |
| [`advanced_analytics.html`](../tax-fraud-gnn/templates/advanced_analytics.html) | Displays advanced analysis tools. |
| [`analytics.html`](../tax-fraud-gnn/templates/analytics.html) | Displays basic analytics charts. |
| [`chatbot.html`](../tax-fraud-gnn/templates/chatbot.html) | Provides the earlier chat page. |
| [`companies.html`](../tax-fraud-gnn/templates/companies.html) | Displays the earlier company list. |
| [`index.html`](../tax-fraud-gnn/templates/index.html) | Earlier dashboard template. |
| [`landing.html`](../tax-fraud-gnn/templates/landing.html) | Provides the earlier welcome page. |
| [`logo.png`](../tax-fraud-gnn/templates/logo.png) | Logo image for template pages. |
| [`upload.html`](../tax-fraud-gnn/templates/upload.html) | Provides the earlier dataset upload form. |

### `tax-fraud-gnn/static/css/`

| File | What it contains |
| --- | --- |
| [`animations.css`](../tax-fraud-gnn/static/css/animations.css) | Defines animation sequences. |
| [`base.css`](../tax-fraud-gnn/static/css/base.css) | Sets shared page styles. |
| [`chart-loading-states.css`](../tax-fraud-gnn/static/css/chart-loading-states.css) | Styles loading indicators for charts. |
| [`colors.css`](../tax-fraud-gnn/static/css/colors.css) | Defines the color palette. |
| [`company-tooltips.css`](../tax-fraud-gnn/static/css/company-tooltips.css) | Styles company information popups. |
| [`gradients.css`](../tax-fraud-gnn/static/css/gradients.css) | Defines gradient backgrounds. |
| [`landing-effects.css`](../tax-fraud-gnn/static/css/landing-effects.css) | Adds visual effects to the landing page. |
| [`landing.css`](../tax-fraud-gnn/static/css/landing.css) | Styles the landing page layout. |
| [`microinteractions.css`](../tax-fraud-gnn/static/css/microinteractions.css) | Defines hover and click feedback. |
| [`navy-override.css`](../tax-fraud-gnn/static/css/navy-override.css) | Overrides colors with a navy palette. |
| [`reset.css`](../tax-fraud-gnn/static/css/reset.css) | Normalizes default browser styling. |
| [`responsive.css`](../tax-fraud-gnn/static/css/responsive.css) | Adapts layouts to different screen sizes. |
| [`style.css`](../tax-fraud-gnn/static/css/style.css) | Provides general template styling. |
| [`themes.css`](../tax-fraud-gnn/static/css/themes.css) | Defines alternative themes. |
| [`typography.css`](../tax-fraud-gnn/static/css/typography.css) | Sets fonts and text sizes. |

### `tax-fraud-gnn/static/css/components/`

| File | What it contains |
| --- | --- |
| [`buttons.css`](../tax-fraud-gnn/static/css/components/buttons.css) | Styles buttons. |
| [`cards.css`](../tax-fraud-gnn/static/css/components/cards.css) | Styles content cards. |
| [`charts.css`](../tax-fraud-gnn/static/css/components/charts.css) | Styles chart containers. |
| [`modals.css`](../tax-fraud-gnn/static/css/components/modals.css) | Styles popup dialogs. |
| [`navigation.css`](../tax-fraud-gnn/static/css/components/navigation.css) | Styles navigation controls. |
| [`tables.css`](../tax-fraud-gnn/static/css/components/tables.css) | Styles data tables. |

### `tax-fraud-gnn/static/images/`

| File | What it contains |
| --- | --- |
| [`logo.png`](../tax-fraud-gnn/static/images/logo.png) | Raster logo for older pages. |
| [`netra-logo.svg`](../tax-fraud-gnn/static/images/netra-logo.svg) | Vector logo for older pages. |

### `tax-fraud-gnn/static/js/`

| File | What it contains |
| --- | --- |
| [`alertsFeed.js`](../tax-fraud-gnn/static/js/alertsFeed.js) | Updates the alerts list. |
| [`analytics.js`](../tax-fraud-gnn/static/js/analytics.js) | Loads analytics charts. |
| [`backend-status-checker.js`](../tax-fraud-gnn/static/js/backend-status-checker.js) | Checks backend availability. |
| [`chart-fallbacks.js`](../tax-fraud-gnn/static/js/chart-fallbacks.js) | Provides fallback chart rendering. |
| [`chartConfig.js`](../tax-fraud-gnn/static/js/chartConfig.js) | Defines shared chart settings. |
| [`companies.js`](../tax-fraud-gnn/static/js/companies.js) | Handles company searches and tables. |
| [`custom-chart-tooltips.js`](../tax-fraud-gnn/static/js/custom-chart-tooltips.js) | Customizes chart hover details. |
| [`dashboard.js`](../tax-fraud-gnn/static/js/dashboard.js) | Controls the earlier dashboard. |
| [`heatmap.js`](../tax-fraud-gnn/static/js/heatmap.js) | Renders heatmap data. |
| [`landing.js`](../tax-fraud-gnn/static/js/landing.js) | Handles landing page interactions. |
| [`networkGraph.js`](../tax-fraud-gnn/static/js/networkGraph.js) | Renders company network links. |
| [`scroll-effects.js`](../tax-fraud-gnn/static/js/scroll-effects.js) | Adds scrolling effects. |
| [`theme.js`](../tax-fraud-gnn/static/js/theme.js) | Switches display themes. |
| [`timeline.js`](../tax-fraud-gnn/static/js/timeline.js) | Renders time-based charts. |
| [`ui-enhancements.js`](../tax-fraud-gnn/static/js/ui-enhancements.js) | Adds interface interactions. |

## Documentation

The history folder and earlier reports describe past versions. Use the run instructions above for this checkout.

### `docs/`

| File | What it contains |
| --- | --- |
| [`README.md`](README.md) | Indexes documentation and reports. |
| [`RUN_NETRA.md`](RUN_NETRA.md) | Explains startup, roles, data updates and testing. |
| [`PROJECT_GUIDE.md`](PROJECT_GUIDE.md) | Combines launch instructions with this file inventory. |

### `docs/guides/`

| File | What it contains |
| --- | --- |
| [`CANCEL_PROCESSING_FEATURE.md`](../docs/guides/CANCEL_PROCESSING_FEATURE.md) | Describes the earlier upload cancellation feature. |
| [`GRAPH_VISUALIZATION_AUTO_REFRESH.txt`](../docs/guides/GRAPH_VISUALIZATION_AUTO_REFRESH.txt) | Explains the graph refresh behavior. |
| [`GRAPH_VISUALIZATION_GUIDE.md`](../docs/guides/GRAPH_VISUALIZATION_GUIDE.md) | Walks through the graph viewer. |
| [`QUICK_REFERENCE_CARD.txt`](../docs/guides/QUICK_REFERENCE_CARD.txt) | Summarizes earlier commands and workflows. |
| [`QUICK_START.md`](../docs/guides/QUICK_START.md) | Gives the original fraud analysis setup steps. |

### `docs/history/incremental-learning/`

| File | What it contains |
| --- | --- |
| [`FINAL_ANSWER_INCREMENTAL_LEARNING.txt`](../docs/history/incremental-learning/FINAL_ANSWER_INCREMENTAL_LEARNING.txt) | Summarizes the earlier incremental learning implementation. |
| [`INCREMENTAL_LEARNING_CODE_REFERENCE.txt`](../docs/history/incremental-learning/INCREMENTAL_LEARNING_CODE_REFERENCE.txt) | Lists code examples for the earlier upload pipeline. |
| [`INCREMENTAL_LEARNING_COMPLETE_VERIFICATION_CHECKLIST.txt`](../docs/history/incremental-learning/INCREMENTAL_LEARNING_COMPLETE_VERIFICATION_CHECKLIST.txt) | Provides a detailed verification checklist. |
| [`INCREMENTAL_LEARNING_COMPREHENSIVE_GUIDE.txt`](../docs/history/incremental-learning/INCREMENTAL_LEARNING_COMPREHENSIVE_GUIDE.txt) | Explains the earlier training and data merge process. |
| [`INCREMENTAL_LEARNING_EXECUTIVE_SUMMARY.txt`](../docs/history/incremental-learning/INCREMENTAL_LEARNING_EXECUTIVE_SUMMARY.txt) | Summarizes the original learning workflow for reviewers. |
| [`INCREMENTAL_LEARNING_OPTIMIZATION.md`](../docs/history/incremental-learning/INCREMENTAL_LEARNING_OPTIMIZATION.md) | Records training performance improvements. |
| [`INCREMENTAL_LEARNING_QUICK_CHECKLIST.txt`](../docs/history/incremental-learning/INCREMENTAL_LEARNING_QUICK_CHECKLIST.txt) | Lists short checks for testing uploads. |
| [`INCREMENTAL_LEARNING_SYSTEM_DOCUMENTATION_INDEX.txt`](../docs/history/incremental-learning/INCREMENTAL_LEARNING_SYSTEM_DOCUMENTATION_INDEX.txt) | Indexes the historical learning documents. |
| [`INCREMENTAL_LEARNING_VERIFICATION.txt`](../docs/history/incremental-learning/INCREMENTAL_LEARNING_VERIFICATION.txt) | Records previous verification findings. |
| [`INCREMENTAL_LEARNING_VISUAL_GUIDE.txt`](../docs/history/incremental-learning/INCREMENTAL_LEARNING_VISUAL_GUIDE.txt) | Illustrates the earlier pipeline with diagrams. |

### `docs/reports/`

| File | What it contains |
| --- | --- |
| [`BACKEND_AUDIT.md`](../docs/reports/BACKEND_AUDIT.md) | Records backend findings before repairs. |
| [`FRAUD_ANALYSIS_COMPLETE_FIX.md`](../docs/reports/FRAUD_ANALYSIS_COMPLETE_FIX.md) | Documents earlier fraud analysis fixes. |
| [`FRAUD_ANALYSIS_FIX_SUMMARY.md`](../docs/reports/FRAUD_ANALYSIS_FIX_SUMMARY.md) | Summarizes changes to the analysis page. |
| [`LOCATION_RISK_THRESHOLD_FIX.md`](../docs/reports/LOCATION_RISK_THRESHOLD_FIX.md) | Describes fixes to location and risk filtering. |

### `docs/reports/evaluation/`

| File | What it contains |
| --- | --- |
| [`evaluation_metrics.json`](../docs/reports/evaluation/evaluation_metrics.json) | Stores evaluation scores grouped by dataset. |

## Workspace

Editor configuration, design notes and generated package metadata.

### `.kiro/specs/ui-redesign-color-palette/`

| File | What it contains |
| --- | --- |
| [`design.md`](../.kiro/specs/ui-redesign-color-palette/design.md) | Describes the proposed interface color scheme. |
| [`requirements.md`](../.kiro/specs/ui-redesign-color-palette/requirements.md) | Defines requirements for the color redesign. |
| [`tasks.md`](../.kiro/specs/ui-redesign-color-palette/tasks.md) | Tracks implementation tasks for the redesign. |

### `.vscode/`

| File | What it contains |
| --- | --- |
| [`settings.json`](../.vscode/settings.json) | Holds VS Code workspace preferences. |

### `tax-fraud-gnn/src/tax_fraud_gnn.egg-info/`

| File | What it contains |
| --- | --- |
| [`PKG-INFO`](../tax-fraud-gnn/src/tax_fraud_gnn.egg-info/PKG-INFO) | Generated Python package metadata. |
| [`SOURCES.txt`](../tax-fraud-gnn/src/tax_fraud_gnn.egg-info/SOURCES.txt) | Lists files included in the Python package. |
| [`dependency_links.txt`](../tax-fraud-gnn/src/tax_fraud_gnn.egg-info/dependency_links.txt) | Records package dependency links. |
| [`top_level.txt`](../tax-fraud-gnn/src/tax_fraud_gnn.egg-info/top_level.txt) | Lists top-level import names. |
