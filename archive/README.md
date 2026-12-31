# Archived NetraTax components

Use [the root launcher](../start_backend.bat) for the current website. These directories preserve optional tools and older implementations. Historical commands may refer to the old layout.

| Location | Contents |
| --- | --- |
| `alternate-flask/`, `legacy-api/`, `templates/` | Earlier HTTP services and page templates |
| `react-client/`, `streamlit-dashboard/` | Alternative user interfaces |
| `model-chatbot/`, `sample-chatbot/` | Standalone chat clients. The sample client reads the shared files in `datasets/`. |
| `diagnostics/`, `legacy-tools/` | Earlier tests, utilities and launchers |
| `legacy-graph/` | Earlier graph exports |
| `local-history/` | Private local recovery copies of the former nested Git metadata and the upload index before migration |

Keep `local-history/` private. It is ignored by Git. The parent repository holds the active working tree. The old Git metadata preserves commit history and does not contain a complete copy of uncommitted working files.
