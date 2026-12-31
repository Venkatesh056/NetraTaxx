# Documentation and reports

See the [run guide and file-by-file reference](PROJECT_GUIDE.md) for startup commands and a one-line description of each project file.

Start with the [current run guide](RUN_NETRA.md). The older guides and reports describe earlier versions and may reference retired commands or ports.

- [Current folder layout, duplicate cleanup and upload history](reports/PROJECT_FOLDER_AUDIT.md)
- [Backend review before repairs](reports/BACKEND_AUDIT.md)
- [Fraud analysis fixes](reports/FRAUD_ANALYSIS_COMPLETE_FIX.md) and [summary](reports/FRAUD_ANALYSIS_FIX_SUMMARY.md)
- [Location risk threshold fix](reports/LOCATION_RISK_THRESHOLD_FIX.md)
- [Saved evaluation metrics](reports/evaluation/evaluation_metrics.json)
- [Earlier feature guides](guides/)
- [Incremental learning history](history/incremental-learning/)

Evaluation scripts write to `docs/reports/evaluation/`. The application creates `docs/reports/private/` when a PDF is generated. This folder is excluded from Git. Omit it when sharing the documentation.
