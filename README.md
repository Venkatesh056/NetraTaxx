# NetraTax

Open `C:\OG TAX\GNN_DONE` as the project root in your editor. Start the website and its API together from PowerShell.

```powershell
Set-Location 'C:\OG TAX\GNN_DONE'
.\start_backend.bat
```

Open [NetraTax](http://127.0.0.1:5000/) when Flask is ready. Press **Ctrl+C** to stop it.

| Folder | What belongs here |
| --- | --- |
| [frontend](frontend/) | Dashboard pages, JavaScript, styles, images, motion clips and shared static files |
| [backend](backend/) | Flask app, model code, tests, optional ASGI entry point and local Python environment |
| [models](models/) | Serving and fallback model weights |
| [data](data/) | Raw, processed and accumulated records, graph cache and private runtime state |
| [datasets](datasets/) | Shared sample CSVs and ten upload batches |
| [scripts](scripts/) | Additional launchers, dataset generators, checks and graph demo |
| [docs](docs/README.md) | Setup instructions, file reference, reports and historical documentation |
| [archive](archive/README.md) | Earlier clients, diagnostics, graph exports and local recovery files |

Use [the setup guide](docs/RUN_NETRA.md) for a fresh environment and [the file reference](docs/PROJECT_GUIDE.md) to find individual files. The [cleanup report](docs/reports/PROJECT_FOLDER_AUDIT.md) explains which uploaded files now share storage.
