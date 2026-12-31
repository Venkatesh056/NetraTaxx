# NetraTax

**See beyond the invoice.**

GST fraud rarely sits in one row. It hides in the trail: shell companies, circular trades, and ITC claims that only make sense when you follow who sold to whom.

NetraTax turns company and invoice files into a living trading graph, scores every firm with a Graph Attention Network, and gives investigators one workspace to move from a risk score to the invoices behind it.

<p align="center">
  <img src="frontend/static/images/logo.png" alt="NetraTax" width="96">
</p>

**A score is a lead. The graph is the proof trail.**

---

## The problem in one picture

```text
A → B → C → A
```

Three invoices. Three days. Almost the same amount. In a spreadsheet they look unrelated. On a graph they form a loop. NetraTax is built to surface that loop, rank the companies inside it, and hand a reviewer the next check.

---

| Screen | What it does |
| --- | --- |
| **Landing** | Tells the story: one sale, the next buyer, a trail that circles back. Sign in or create an account. |
| **Dashboard** | System risk gauge, high-risk counts, maps, Sankey flow, heatmaps, alerts, search, and a built-in assistant. |
| **Upload** | Drop company + invoice CSV/Excel files. The graph rebuilds and the model retrains. Cancel and rollback are supported. |
| **Fraud Analysis** | Filter companies by score, location, and ID. Open a firm to see turnover, invoice volume, and risk. |
| **Network Graph** | Centre any GSTIN, walk 1–3 hops, zoom the network, and inspect a node. |
| **Invoices** | Search seller–buyer rows. Invoice risk is the average of both companies’ scores. Open `/invoices`. |
| **Reports** | One-page PDFs: comprehensive, executive, or network. View, download, or delete. |
| **AI Assistant** | Ask about high-risk firms, ITC anomalies, and live dataset stats. Grok or Groq, with graph context. |
| **Admin** | Administrator-only console. Dataset reset is admin-only. Uploads need analyst or admin. |

Roles: `user` reviews. `analyst` uploads. `admin` resets data and opens Administration.

---

## How the model sees the market

Each **company is a node**. Each **invoice is a directed edge**.

The serving model is a **4-layer GAT with 8 attention heads**. Attention lets a company weigh its trading partners differently, which is exactly what circular and shell patterns require.

Each company is described by 12 signals, including turnover, invoice volume, unique buyers and sellers, circular-trading score, round-amount ratio, and buyer concentration.

Live weights: `models/netra_gat_v1.pt`

---

**NetraTax prioritises review. It does not replace invoice verification.**

---

## Stack

**PyTorch Geometric GAT · Flask · NetworkX · Plotly · D3.js · Leaflet · pandas**

Repo: [github.com/Venkatesh056/NetraTaxx](https://github.com/Venkatesh056/NetraTaxx)
