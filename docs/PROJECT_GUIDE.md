# NetraTax run guide and file reference

## Start on Windows

Open PowerShell and run the root launcher with the existing Python 3.12 environment.

```powershell
Set-Location 'C:\OG TAX\GNN_DONE'
.\start_backend.bat
```

Open [NetraTax](http://127.0.0.1:5000/) and sign in. Check [API status](http://127.0.0.1:5000/api/status) in the same browser. Press **Ctrl+C** in PowerShell to stop the server.

[backend/app.py](../backend/app.py) serves the pages in [frontend](../frontend/) and the API. See [Running NetraTax](RUN_NETRA.md) for environment setup, permissions, upload formats and offline tests.

## Local files

Keep these local files private when sharing the project.

| Path | Purpose |
| --- | --- |
| `.env` | Local service configuration and optional provider credentials. |
| `backend/.venv/` | Python interpreter and installed dependencies. |
| `data/users.json` | Local account records and roles. |
| `data/secure/key.key` | Local encryption key for encrypted uploads. |
| `data/uploads/db.sqlite3` | Upload index, including references to shared files under `datasets/`. |
| `data/uploads/<job>/` | Uploaded files retained separately from the shared samples. |
| `data/logs/` | Local logs. |
| `docs/reports/private/dashboard/` | User-specific PDF reports. |
| `archive/local-history/` | Pre-migration upload index and former nested Git history. |
| `archive/sample-chatbot/.streamlit/secrets.toml` | Local configuration for the optional sample chatbot. |

## File reference

Use **Ctrl+F** to look up any filename. The tables cover 281 project files at the time of the reorganization. They exclude deleted files, Git internals, local settings, ignored files, installed dependencies and generated caches.

[Root](#root) / [Frontend](#frontend) / [Backend](#backend) / [Models](#models) / [Data](#data) / [Datasets](#datasets) / [Scripts](#scripts) / [Docs](#docs) / [Archive](#archive)

## Root

| File | Purpose |
| --- | --- |
| [`.gitignore`](../.gitignore) | Lists files Git should ignore. |
| [`README.md`](../README.md) | Introduces NetraTax and its main folders. |
| [`requirements.txt`](../requirements.txt) | Lists Python packages for the Flask dashboard. |
| [`start_backend.bat`](../start_backend.bat) | Starts the Flask server from the project root using the local Python environment. |

## Frontend

### `frontend/`

| File | Purpose |
| --- | --- |
| [`admin.html`](../frontend/admin.html) | Shows the administrator interface. |
| [`chatbot.html`](../frontend/chatbot.html) | Provides the chat interface for investigation questions. |
| [`fraud-analysis.html`](../frontend/fraud-analysis.html) | Lists companies and filters their risk scores. |
| [`graph-visualizer.html`](../frontend/graph-visualizer.html) | Displays interactive company networks. |
| [`index.html`](../frontend/index.html) | Displays dashboard metrics, charts and alerts. |
| [`invoices.html`](../frontend/invoices.html) | Searches invoices and shows counterparty risk. |
| [`login.html`](../frontend/login.html) | Hosts the landing, sign-in and registration views. |
| [`reports.html`](../frontend/reports.html) | Creates, lists, opens and deletes PDF reports. |
| [`upload.html`](../frontend/upload.html) | Submits datasets and tracks or cancels processing. |

### `frontend/css/`

| File | Purpose |
| --- | --- |
| [`animations.css`](../frontend/css/animations.css) | Defines interface animations. |
| [`dashboard.css`](../frontend/css/dashboard.css) | Styles dashboard charts and layout. |
| [`effects.css`](../frontend/css/effects.css) | Adds visual effects to interface elements. |
| [`premium.css`](../frontend/css/premium.css) | Adds enhanced page and component styles. |
| [`story.css`](../frontend/css/story.css) | Styles the landing and sign-in experience. |
| [`style.css`](../frontend/css/style.css) | Defines common page styles. |
| [`workspace.css`](../frontend/css/workspace.css) | Styles the signed-in workspace and shared page elements. |

### `frontend/images/`

| File | Purpose |
| --- | --- |
| [`netra-logo.svg`](../frontend/images/netra-logo.svg) | Provides the vector version of the NetraTax logo. |

### `frontend/images/motion/`

| File | Purpose |
| --- | --- |
| [`horizon.jpg`](../frontend/images/motion/horizon.jpg) | Provides the still image for the horizon background. |
| [`horizon.mp4`](../frontend/images/motion/horizon.mp4) | Provides the animated horizon background. |
| [`orbit.jpg`](../frontend/images/motion/orbit.jpg) | Provides the still image for the orbit background. |
| [`orbit.mp4`](../frontend/images/motion/orbit.mp4) | Provides the animated orbit background. |
| [`signal.jpg`](../frontend/images/motion/signal.jpg) | Provides the still image for the signal background. |
| [`signal.mp4`](../frontend/images/motion/signal.mp4) | Provides the animated signal background. |

### `frontend/js/`

| File | Purpose |
| --- | --- |
| [`api.js`](../frontend/js/api.js) | Shared API client for sessions, analytics, uploads and reports. |
| [`dashboard.js`](../frontend/js/dashboard.js) | Loads dashboard charts, tables and chat actions. |
| [`fraud-analysis.js`](../frontend/js/fraud-analysis.js) | Fetches, filters and displays company risk details. |
| [`navigation.js`](../frontend/js/navigation.js) | Controls navigation across dashboard pages. |
| [`premium-effects.js`](../frontend/js/premium-effects.js) | Adds visual interactions and transitions. |
| [`story.js`](../frontend/js/story.js) | Handles landing and sign-in transitions and background motion. |
| [`transaction-wave.js`](../frontend/js/transaction-wave.js) | Animates the transaction network behind the workspace. |
| [`utils.js`](../frontend/js/utils.js) | Provides formatting, notification and theme helpers. |

### `frontend/static/css/`

| File | Purpose |
| --- | --- |
| [`animations.css`](../frontend/static/css/animations.css) | Defines animation sequences. |
| [`base.css`](../frontend/static/css/base.css) | Sets shared page styles. |
| [`chart-loading-states.css`](../frontend/static/css/chart-loading-states.css) | Styles loading indicators for charts. |
| [`colors.css`](../frontend/static/css/colors.css) | Defines the color palette. |
| [`company-tooltips.css`](../frontend/static/css/company-tooltips.css) | Styles company information popups. |
| [`gradients.css`](../frontend/static/css/gradients.css) | Defines gradient backgrounds. |
| [`landing-effects.css`](../frontend/static/css/landing-effects.css) | Adds visual effects to the landing page. |
| [`landing.css`](../frontend/static/css/landing.css) | Styles the landing page layout. |
| [`microinteractions.css`](../frontend/static/css/microinteractions.css) | Defines hover and click feedback. |
| [`navy-override.css`](../frontend/static/css/navy-override.css) | Overrides colors with a navy palette. |
| [`reset.css`](../frontend/static/css/reset.css) | Normalizes default browser styling. |
| [`responsive.css`](../frontend/static/css/responsive.css) | Adapts layouts to different screen sizes. |
| [`style.css`](../frontend/static/css/style.css) | Provides general template styling. |
| [`themes.css`](../frontend/static/css/themes.css) | Defines alternative themes. |
| [`typography.css`](../frontend/static/css/typography.css) | Sets fonts and text sizes. |

### `frontend/static/css/components/`

| File | Purpose |
| --- | --- |
| [`buttons.css`](../frontend/static/css/components/buttons.css) | Styles buttons. |
| [`cards.css`](../frontend/static/css/components/cards.css) | Styles content cards. |
| [`charts.css`](../frontend/static/css/components/charts.css) | Styles chart containers. |
| [`modals.css`](../frontend/static/css/components/modals.css) | Styles popup dialogs. |
| [`navigation.css`](../frontend/static/css/components/navigation.css) | Styles navigation controls. |
| [`tables.css`](../frontend/static/css/components/tables.css) | Styles data tables. |

### `frontend/static/images/`

| File | Purpose |
| --- | --- |
| [`logo.png`](../frontend/static/images/logo.png) | Provides the shared logo for sign-in and navigation. |

### `frontend/static/js/`

| File | Purpose |
| --- | --- |
| [`alertsFeed.js`](../frontend/static/js/alertsFeed.js) | Updates the alerts list. |
| [`analytics.js`](../frontend/static/js/analytics.js) | Loads analytics charts. |
| [`backend-status-checker.js`](../frontend/static/js/backend-status-checker.js) | Checks backend availability. |
| [`chart-fallbacks.js`](../frontend/static/js/chart-fallbacks.js) | Provides fallback chart rendering. |
| [`chartConfig.js`](../frontend/static/js/chartConfig.js) | Defines shared chart settings. |
| [`companies.js`](../frontend/static/js/companies.js) | Handles company searches and tables. |
| [`custom-chart-tooltips.js`](../frontend/static/js/custom-chart-tooltips.js) | Customizes chart hover details. |
| [`dashboard.js`](../frontend/static/js/dashboard.js) | Controls the earlier dashboard. |
| [`heatmap.js`](../frontend/static/js/heatmap.js) | Renders heatmap data. |
| [`landing.js`](../frontend/static/js/landing.js) | Handles landing page interactions. |
| [`networkGraph.js`](../frontend/static/js/networkGraph.js) | Renders company network links. |
| [`scroll-effects.js`](../frontend/static/js/scroll-effects.js) | Adds scrolling effects. |
| [`theme.js`](../frontend/static/js/theme.js) | Switches display themes. |
| [`timeline.js`](../frontend/static/js/timeline.js) | Renders time-based charts. |
| [`ui-enhancements.js`](../frontend/static/js/ui-enhancements.js) | Adds interface interactions. |

## Backend

### `backend/`

| File | Purpose |
| --- | --- |
| [`accuracy_model.py`](../backend/accuracy_model.py) | Evaluates model accuracy and loss. |
| [`analyze_datasets.py`](../backend/analyze_datasets.py) | Profiles the shared sample CSVs in datasets/. |
| [`app.py`](../backend/app.py) | Runs Flask routes, login, graph scoring, uploads and reports. |
| [`check_model_accuracy.py`](../backend/check_model_accuracy.py) | Runs a quick model accuracy check. |
| [`config.py`](../backend/config.py) | Defines shared project settings. |
| [`gds_analytics.py`](../backend/gds_analytics.py) | Runs NetworkX analysis and optional Neo4j synchronization. |
| [`main.py`](../backend/main.py) | Mounts the Flask dashboard inside an optional FastAPI server. |
| [`neo4j_client.py`](../backend/neo4j_client.py) | Manages the Neo4j driver. |
| [`neo4j_queries.py`](../backend/neo4j_queries.py) | Defines reusable Neo4j queries. |
| [`prepare_real_data.py`](../backend/prepare_real_data.py) | Prepares company and invoice inputs from the shared sample data. |
| [`requirements-asgi.txt`](../backend/requirements-asgi.txt) | Lists dependencies for optional ASGI hosting. |
| [`requirements-research.txt`](../backend/requirements-research.txt) | Lists the wider training and research dependencies. |
| [`run_pipeline.py`](../backend/run_pipeline.py) | Coordinates the data preparation and training pipeline. |
| [`scores.py`](../backend/scores.py) | Calculates evaluation scores and feature importance. |
| [`setup.py`](../backend/setup.py) | Defines the installable Python package. |
| [`test_runtime_integration.py`](../backend/test_runtime_integration.py) | Tests dashboard workflows on isolated copies of project data. |
| [`train_from_uploads.py`](../backend/train_from_uploads.py) | Finds a complete uploaded CSV pair and trains a model. |
| [`train_gnn_model.py`](../backend/train_gnn_model.py) | Builds graph data and trains a GNN. |

### `backend/evaluation/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../backend/evaluation/__init__.py) | Introduces the evaluation package. |
| [`collect_predictions.py`](../backend/evaluation/collect_predictions.py) | Collects model predictions across datasets. |
| [`evaluators.py`](../backend/evaluation/evaluators.py) | Computes classification metrics such as F1 and ROC AUC. |
| [`run_evaluation.py`](../backend/evaluation/run_evaluation.py) | Evaluates saved predictions and writes reports. |
| [`run_standalone_evaluation.py`](../backend/evaluation/run_standalone_evaluation.py) | Runs standalone evaluation with a synthetic fallback. |

### `backend/evaluation/data/`

| File | Purpose |
| --- | --- |
| [`predictions.csv`](../backend/evaluation/data/predictions.csv) | Tabular prediction export. |
| [`predictions.jsonl`](../backend/evaluation/data/predictions.jsonl) | One prediction record per line for evaluation. |

### `backend/src/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../backend/src/__init__.py) | Marks the shared Python source package. |
| [`crypto.py`](../backend/src/crypto.py) | Provides file encryption, decryption and key handling. |
| [`db.py`](../backend/src/db.py) | Records uploads in SQLite and resolves paths relative to the project root. |

### `backend/src/data_processing/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../backend/src/data_processing/__init__.py) | Marks the data preparation package. |
| [`clean_data.py`](../backend/src/data_processing/clean_data.py) | Cleans input data and creates features. |
| [`generate_sample_data.py`](../backend/src/data_processing/generate_sample_data.py) | Generates example company and invoice CSVs. |

### `backend/src/gnn_models/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../backend/src/gnn_models/__init__.py) | Marks the model package. |
| [`train_gnn.py`](../backend/src/gnn_models/train_gnn.py) | Defines the GNN detector and model training classes. |

### `backend/src/graph_construction/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../backend/src/graph_construction/__init__.py) | Marks the graph construction package. |
| [`build_graph.py`](../backend/src/graph_construction/build_graph.py) | Builds NetworkX and PyTorch Geometric graphs. |

### `backend/src/utils/`

| File | Purpose |
| --- | --- |
| [`hetero_graph_utils.py`](../backend/src/utils/hetero_graph_utils.py) | Converts graph formats for heterogeneous GNN training. |

## Models

### `models/`

| File | Purpose |
| --- | --- |
| [`best_model.pt`](../models/best_model.pt) | Initial GNN weights used when the serving checkpoint is absent. |
| [`netra_gat_v1.pt`](../models/netra_gat_v1.pt) | Supplies the current dashboard model weights. |

## Data

### `data/accumulated/`

| File | Purpose |
| --- | --- |
| [`companies_accumulated.csv`](../data/accumulated/companies_accumulated.csv) | Merged company records used at startup. |
| [`invoices_accumulated.csv`](../data/accumulated/invoices_accumulated.csv) | Merged invoice records used at startup. |
| [`upload_history.json`](../data/accumulated/upload_history.json) | Records dataset updates and available validation results. |

### `data/processed/`

| File | Purpose |
| --- | --- |
| [`companies_processed.csv`](../data/processed/companies_processed.csv) | Cleaned company data for fallback and reset. |
| [`company_features.csv`](../data/processed/company_features.csv) | Stores engineered company features. |
| [`invoices_processed.csv`](../data/processed/invoices_processed.csv) | Cleaned invoice data for fallback and reset. |
| [`model_predictions.csv`](../data/processed/model_predictions.csv) | Contains previously exported model scores. |

### `data/processed/graphs/`

| File | Purpose |
| --- | --- |
| [`graph_data.pt`](../data/processed/graphs/graph_data.pt) | Stores the PyTorch Geometric graph used for predictions. |
| [`networkx_graph.gpickle`](../data/processed/graphs/networkx_graph.gpickle) | Caches the NetworkX transaction graph. |
| [`node_mappings.pkl`](../data/processed/graphs/node_mappings.pkl) | Maps companies to graph nodes and stores the source fingerprint. |

### `data/raw/`

| File | Purpose |
| --- | --- |
| [`companies.csv`](../data/raw/companies.csv) | Original company inputs for data preparation. |
| [`invoices.csv`](../data/raw/invoices.csv) | Original invoice inputs for data preparation. |

## Datasets

### `datasets/`

| File | Purpose |
| --- | --- |
| [`companies.csv`](../datasets/companies.csv) | Shared sample companies for the standalone chatbot and data tools. |
| [`dataset_01_companies_complete.csv`](../datasets/dataset_01_companies_complete.csv) | Sample company records and features for batch 01. |
| [`dataset_01_invoices.csv`](../datasets/dataset_01_invoices.csv) | Sample invoice transactions for batch 01. |
| [`dataset_02_companies_complete.csv`](../datasets/dataset_02_companies_complete.csv) | Sample company records and features for batch 02. |
| [`dataset_02_invoices.csv`](../datasets/dataset_02_invoices.csv) | Sample invoice transactions for batch 02. |
| [`dataset_03_companies_complete.csv`](../datasets/dataset_03_companies_complete.csv) | Sample company records and features for batch 03. |
| [`dataset_03_invoices.csv`](../datasets/dataset_03_invoices.csv) | Sample invoice transactions for batch 03. |
| [`dataset_04_companies_complete.csv`](../datasets/dataset_04_companies_complete.csv) | Sample company records and features for batch 04. |
| [`dataset_04_invoices.csv`](../datasets/dataset_04_invoices.csv) | Sample invoice transactions for batch 04. |
| [`dataset_05_companies_complete.csv`](../datasets/dataset_05_companies_complete.csv) | Sample company records and features for batch 05. |
| [`dataset_05_invoices.csv`](../datasets/dataset_05_invoices.csv) | Sample invoice transactions for batch 05. |
| [`dataset_06_companies_complete.csv`](../datasets/dataset_06_companies_complete.csv) | Sample company records and features for batch 06. |
| [`dataset_06_invoices.csv`](../datasets/dataset_06_invoices.csv) | Sample invoice transactions for batch 06. |
| [`dataset_07_companies_complete.csv`](../datasets/dataset_07_companies_complete.csv) | Sample company records and features for batch 07. |
| [`dataset_07_invoices.csv`](../datasets/dataset_07_invoices.csv) | Sample invoice transactions for batch 07. |
| [`dataset_08_companies_complete.csv`](../datasets/dataset_08_companies_complete.csv) | Sample company records and features for batch 08. |
| [`dataset_08_invoices.csv`](../datasets/dataset_08_invoices.csv) | Sample invoice transactions for batch 08. |
| [`dataset_09_companies_complete.csv`](../datasets/dataset_09_companies_complete.csv) | Sample company records and features for batch 09. |
| [`dataset_09_invoices.csv`](../datasets/dataset_09_invoices.csv) | Sample invoice transactions for batch 09. |
| [`dataset_10_companies_complete.csv`](../datasets/dataset_10_companies_complete.csv) | Sample company records and features for batch 10. |
| [`dataset_10_invoices.csv`](../datasets/dataset_10_invoices.csv) | Sample invoice transactions for batch 10. |
| [`invoices.csv`](../datasets/invoices.csv) | Shared sample invoices for the standalone chatbot and data tools. |

## Scripts

### `scripts/`

| File | Purpose |
| --- | --- |
| [`demo_graph_integration.py`](../scripts/demo_graph_integration.py) | Demonstrates graph building with the sample batches. |
| [`start_backend.ps1`](../scripts/start_backend.ps1) | Starts Flask with the project Python interpreter in PowerShell. |
| [`start_backend.sh`](../scripts/start_backend.sh) | Starts Flask with backend/.venv/bin/python on Unix. |

### `scripts/datasets/`

| File | Purpose |
| --- | --- |
| [`generate_complete_datasets.py`](../scripts/datasets/generate_complete_datasets.py) | Generates ten batches of company data with engineered features. |
| [`generate_datasets.py`](../scripts/datasets/generate_datasets.py) | Creates synthetic transaction datasets. |
| [`graph_builder.py`](../scripts/datasets/graph_builder.py) | Builds a graph of companies and invoices from input files. |
| [`test_graph_builder.py`](../scripts/datasets/test_graph_builder.py) | Tests graph construction with sample inputs. |
| [`verify_datasets.py`](../scripts/datasets/verify_datasets.py) | Validates the bundled company and invoice samples. |

## Docs

### `docs/`

| File | Purpose |
| --- | --- |
| [`PROJECT_GUIDE.md`](../docs/PROJECT_GUIDE.md) | Lists each project file and explains how to start the dashboard. |
| [`README.md`](../docs/README.md) | Indexes the guides, history and reports. |
| [`RUN_NETRA.md`](../docs/RUN_NETRA.md) | Covers installation, accounts, uploads, operation and testing. |

### `docs/guides/`

| File | Purpose |
| --- | --- |
| [`CANCEL_PROCESSING_FEATURE.md`](../docs/guides/CANCEL_PROCESSING_FEATURE.md) | Describes the earlier upload cancellation feature. |
| [`GRAPH_VISUALIZATION_AUTO_REFRESH.txt`](../docs/guides/GRAPH_VISUALIZATION_AUTO_REFRESH.txt) | Explains the graph refresh behavior. |
| [`GRAPH_VISUALIZATION_GUIDE.md`](../docs/guides/GRAPH_VISUALIZATION_GUIDE.md) | Walks through the graph viewer. |
| [`QUICK_REFERENCE_CARD.txt`](../docs/guides/QUICK_REFERENCE_CARD.txt) | Summarizes earlier commands and workflows. |
| [`QUICK_START.md`](../docs/guides/QUICK_START.md) | Gives the original fraud analysis setup steps. |

### `docs/history/incremental-learning/`

| File | Purpose |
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

| File | Purpose |
| --- | --- |
| [`BACKEND_AUDIT.md`](../docs/reports/BACKEND_AUDIT.md) | Records backend findings before repairs. |
| [`FRAUD_ANALYSIS_COMPLETE_FIX.md`](../docs/reports/FRAUD_ANALYSIS_COMPLETE_FIX.md) | Documents earlier fraud analysis fixes. |
| [`FRAUD_ANALYSIS_FIX_SUMMARY.md`](../docs/reports/FRAUD_ANALYSIS_FIX_SUMMARY.md) | Summarizes changes to the analysis page. |
| [`LOCATION_RISK_THRESHOLD_FIX.md`](../docs/reports/LOCATION_RISK_THRESHOLD_FIX.md) | Describes fixes to location and risk filtering. |
| [`PROJECT_FOLDER_AUDIT.md`](../docs/reports/PROJECT_FOLDER_AUDIT.md) | Records folder moves, duplicate removal and upload history checks. |

### `docs/reports/evaluation/`

| File | Purpose |
| --- | --- |
| [`evaluation_metrics.json`](../docs/reports/evaluation/evaluation_metrics.json) | Stores evaluation scores grouped by dataset. |

## Archive

### `archive/`

| File | Purpose |
| --- | --- |
| [`README.md`](../archive/README.md) | Identifies old software and private recovery files. |

### `archive/alternate-flask/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../archive/alternate-flask/__init__.py) | Marks the standalone API package. |
| [`app.py`](../archive/alternate-flask/app.py) | Provides an earlier Flask prediction API. |

### `archive/diagnostics/`

| File | Purpose |
| --- | --- |
| [`incremental_learning_status_report.py`](../archive/diagnostics/incremental_learning_status_report.py) | Writes a historical description of the learning workflow. |
| [`startup_check.py`](../archive/diagnostics/startup_check.py) | Checks ports and pages for an older deployment. |
| [`test_backend.py`](../archive/diagnostics/test_backend.py) | Checks basic backend endpoints. |
| [`test_backend_connection.html`](../archive/diagnostics/test_backend_connection.html) | Provides a manual browser test for earlier API connections. |
| [`test_flask.py`](../archive/diagnostics/test_flask.py) | Starts a small mock Flask server on port 5001. |
| [`test_incremental_learning.py`](../archive/diagnostics/test_incremental_learning.py) | Tests incremental learning functions on sample data. |
| [`test_incremental_process.py`](../archive/diagnostics/test_incremental_process.py) | Exercises processing of a temporary upload. |
| [`test_upload_integration.py`](../archive/diagnostics/test_upload_integration.py) | Checks upload integration with model updates. |
| [`verify_incremental_learning.py`](../archive/diagnostics/verify_incremental_learning.py) | Checks imports, signatures and data structures for learning. |
| [`verify_incremental_learning_system.py`](../archive/diagnostics/verify_incremental_learning_system.py) | Checks the earlier incremental learning implementation. |
| [`verify_setup.py`](../archive/diagnostics/verify_setup.py) | Checks folders, files and installed dependencies. |
| [`verify_system.py`](../archive/diagnostics/verify_system.py) | Checks directories, dependencies and older API endpoints. |

### `archive/legacy-api/`

| File | Purpose |
| --- | --- |
| [`requirements.txt`](../archive/legacy-api/requirements.txt) | Lists dependencies for the older FastAPI implementation. |

### `archive/legacy-api/app/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../archive/legacy-api/app/__init__.py) | Marks the older API application package. |
| [`main.py`](../archive/legacy-api/app/main.py) | Initializes the separate versioned FastAPI application. |

### `archive/legacy-api/app/core/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../archive/legacy-api/app/core/__init__.py) | Marks the configuration package. |
| [`config.py`](../archive/legacy-api/app/core/config.py) | Defines API settings and paths. |
| [`security.py`](../archive/legacy-api/app/core/security.py) | Handles authentication tokens and password checks. |

### `archive/legacy-api/app/fraud/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../archive/legacy-api/app/fraud/__init__.py) | Marks the fraud detection package. |
| [`detection_engine.py`](../archive/legacy-api/app/fraud/detection_engine.py) | Calculates entity risk and returns fraud analysis results. |

### `archive/legacy-api/app/models/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../archive/legacy-api/app/models/__init__.py) | Marks the API models package. |
| [`schemas.py`](../archive/legacy-api/app/models/schemas.py) | Defines Pydantic request and response formats. |

### `archive/legacy-api/app/routers/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../archive/legacy-api/app/routers/__init__.py) | Marks the versioned route package. |
| [`auth.py`](../archive/legacy-api/app/routers/auth.py) | Handles sign-in, registration and token refresh. |
| [`files.py`](../archive/legacy-api/app/routers/files.py) | Handles uploads, graph building and batch jobs. |
| [`fraud.py`](../archive/legacy-api/app/routers/fraud.py) | Exposes company and invoice risk searches. |
| [`system.py`](../archive/legacy-api/app/routers/system.py) | Returns health, configuration and system statistics. |

### `archive/legacy-api/app/services/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../archive/legacy-api/app/services/__init__.py) | Marks the versioned services package. |
| [`upload_service.py`](../archive/legacy-api/app/services/upload_service.py) | Validates uploaded CSVs and builds transaction graphs. |

### `archive/legacy-api/routers/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../archive/legacy-api/routers/__init__.py) | Marks the older router package. |
| [`auth.py`](../archive/legacy-api/routers/auth.py) | Implements JWT authentication routes. |
| [`file.py`](../archive/legacy-api/routers/file.py) | Accepts and validates CSV uploads. |
| [`fraud.py`](../archive/legacy-api/routers/fraud.py) | Provides company and invoice risk endpoints. |
| [`report.py`](../archive/legacy-api/routers/report.py) | Generates PDF audit summaries. |
| [`system.py`](../archive/legacy-api/routers/system.py) | Exposes health and model information. |
| [`visualize.py`](../archive/legacy-api/routers/visualize.py) | Supplies network and group visualization data. |

### `archive/legacy-api/services/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../archive/legacy-api/services/__init__.py) | Marks the older services package. |
| [`inference.py`](../archive/legacy-api/services/inference.py) | Runs fraud predictions with the loaded model. |
| [`model_loader.py`](../archive/legacy-api/services/model_loader.py) | Loads model weights, datasets and graph mappings. |
| [`pattern_detection.py`](../archive/legacy-api/services/pattern_detection.py) | Looks for suspicious transaction patterns. |

### `archive/legacy-api/utils/`

| File | Purpose |
| --- | --- |
| [`__init__.py`](../archive/legacy-api/utils/__init__.py) | Marks the backend utility package. |
| [`logging_config.py`](../archive/legacy-api/utils/logging_config.py) | Configures application logging. |

### `archive/legacy-graph/`

| File | Purpose |
| --- | --- |
| [`company_nodes.csv`](../archive/legacy-graph/company_nodes.csv) | Archived company nodes and their features. |
| [`graph_data.pt`](../archive/legacy-graph/graph_data.pt) | Earlier PyTorch Geometric graph export. |
| [`invoice_edges.csv`](../archive/legacy-graph/invoice_edges.csv) | Archived transaction links between companies. |
| [`node_mapping.pkl`](../archive/legacy-graph/node_mapping.pkl) | Maps archived company identifiers to graph indices. |
| [`raw_tensors.pt`](../archive/legacy-graph/raw_tensors.pt) | Stores earlier feature, edge and label tensors. |

### `archive/legacy-tools/`

| File | Purpose |
| --- | --- |
| [`init_project.py`](../archive/legacy-tools/init_project.py) | Creates Python package marker files. |
| [`pipeline.py`](../archive/legacy-tools/pipeline.py) | Exports a graph from an invoice CSV using legacy paths. |
| [`run_everything.bat`](../archive/legacy-tools/run_everything.bat) | Runs an older Windows training and deployment sequence. |
| [`setup.bat`](../archive/legacy-tools/setup.bat) | Runs Windows setup steps. |
| [`setup.sh`](../archive/legacy-tools/setup.sh) | Runs Unix setup steps. |
| [`start_all.bat`](../archive/legacy-tools/start_all.bat) | Launches the older combined Flask and React workflow. |
| [`venv_run.bat`](../archive/legacy-tools/venv_run.bat) | Runs Python commands using an older Windows environment path. |
| [`venv_run.ps1`](../archive/legacy-tools/venv_run.ps1) | Wraps Python commands in a PowerShell environment launcher. |

### `archive/model-chatbot/`

| File | Purpose |
| --- | --- |
| [`chatbot.py`](../archive/model-chatbot/chatbot.py) | Runs the Streamlit assistant for the GNN data. |
| [`requirements.txt`](../archive/model-chatbot/requirements.txt) | Lists packages for the GNN chatbot. |
| [`start_chatbot.bat`](../archive/model-chatbot/start_chatbot.bat) | Launches the Streamlit chatbot on Windows. |
| [`start_chatbot.sh`](../archive/model-chatbot/start_chatbot.sh) | Launches the Streamlit chatbot on Unix. |

### `archive/react-client/`

| File | Purpose |
| --- | --- |
| [`.gitignore`](../archive/react-client/.gitignore) | Lists ignored React build and dependency files. |
| [`build.bat`](../archive/react-client/build.bat) | Builds the React client on Windows. |
| [`build.sh`](../archive/react-client/build.sh) | Builds the React client on Unix. |
| [`index.html`](../archive/react-client/index.html) | Hosts the React application root. |
| [`package.json`](../archive/react-client/package.json) | Defines frontend dependencies and npm commands. |
| [`start_react_dev.bat`](../archive/react-client/start_react_dev.bat) | Starts the Vite development server on Windows. |
| [`vite.config.js`](../archive/react-client/vite.config.js) | Configures Vite and proxies API calls to Flask. |

### `archive/react-client/src/`

| File | Purpose |
| --- | --- |
| [`App.css`](../archive/react-client/src/App.css) | Styles the application shell. |
| [`App.jsx`](../archive/react-client/src/App.jsx) | Defines navigation and the dashboard and company routes. |
| [`index.css`](../archive/react-client/src/index.css) | Sets global React page styles. |
| [`main.jsx`](../archive/react-client/src/main.jsx) | Mounts React and redirects unauthenticated requests to login. |
| [`theme.css`](../archive/react-client/src/theme.css) | Defines theme colors and shared appearance. |

### `archive/react-client/src/components/`

| File | Purpose |
| --- | --- |
| [`ChartCard.css`](../archive/react-client/src/components/ChartCard.css) | Styles graph cards. |
| [`ChartCard.jsx`](../archive/react-client/src/components/ChartCard.jsx) | Loads Plotly charts from API endpoints. |
| [`CompanyModal.css`](../archive/react-client/src/components/CompanyModal.css) | Styles company detail dialogs. |
| [`CompanyModal.jsx`](../archive/react-client/src/components/CompanyModal.jsx) | Displays a selected company in a dialog. |
| [`CompanyTable.css`](../archive/react-client/src/components/CompanyTable.css) | Styles the company results table. |
| [`CompanyTable.jsx`](../archive/react-client/src/components/CompanyTable.jsx) | Lists companies and requests individual details. |
| [`FilterPanel.css`](../archive/react-client/src/components/FilterPanel.css) | Styles search and filter controls. |
| [`FilterPanel.jsx`](../archive/react-client/src/components/FilterPanel.jsx) | Collects company filters. |
| [`MetricCard.css`](../archive/react-client/src/components/MetricCard.css) | Styles summary metrics. |
| [`MetricCard.jsx`](../archive/react-client/src/components/MetricCard.jsx) | Displays a single dashboard metric. |
| [`Navbar.css`](../archive/react-client/src/components/Navbar.css) | Styles the navigation bar. |
| [`Navbar.jsx`](../archive/react-client/src/components/Navbar.jsx) | Provides React navigation links. |

### `archive/react-client/src/pages/`

| File | Purpose |
| --- | --- |
| [`Analytics.css`](../archive/react-client/src/pages/Analytics.css) | Styles the analytics view. |
| [`Analytics.jsx`](../archive/react-client/src/pages/Analytics.jsx) | Defines an analytics view outside the current route list. |
| [`Companies.css`](../archive/react-client/src/pages/Companies.css) | Styles the company listing page. |
| [`Companies.jsx`](../archive/react-client/src/pages/Companies.jsx) | Loads companies and applies search filters. |
| [`Dashboard.css`](../archive/react-client/src/pages/Dashboard.css) | Styles the React dashboard. |
| [`Dashboard.jsx`](../archive/react-client/src/pages/Dashboard.jsx) | Displays overview statistics and charts. |

### `archive/sample-chatbot/`

| File | Purpose |
| --- | --- |
| [`chatbot.py`](../archive/sample-chatbot/chatbot.py) | Runs the standalone chatbot against the shared samples in datasets/. |
| [`requirements.txt`](../archive/sample-chatbot/requirements.txt) | Lists dependencies for the standalone chatbot. |

### `archive/sample-chatbot/.streamlit/`

| File | Purpose |
| --- | --- |
| [`secrets.toml.example`](../archive/sample-chatbot/.streamlit/secrets.toml.example) | Shows the expected Streamlit secrets format. |

### `archive/streamlit-dashboard/`

| File | Purpose |
| --- | --- |
| [`app.py`](../archive/streamlit-dashboard/app.py) | Provides the separate Streamlit fraud dashboard. |

### `archive/templates/`

| File | Purpose |
| --- | --- |
| [`404.html`](../archive/templates/404.html) | Earlier page for missing routes. |
| [`500.html`](../archive/templates/500.html) | Earlier page for server errors. |
| [`advanced_analytics.html`](../archive/templates/advanced_analytics.html) | Displays advanced analysis tools. |
| [`analytics.html`](../archive/templates/analytics.html) | Displays basic analytics charts. |
| [`chatbot.html`](../archive/templates/chatbot.html) | Provides the earlier chat page. |
| [`companies.html`](../archive/templates/companies.html) | Displays the earlier company list. |
| [`index.html`](../archive/templates/index.html) | Earlier dashboard template. |
| [`landing.html`](../archive/templates/landing.html) | Provides the earlier welcome page. |
| [`upload.html`](../archive/templates/upload.html) | Provides the earlier dataset upload form. |
