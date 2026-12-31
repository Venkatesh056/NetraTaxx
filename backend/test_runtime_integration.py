"""Offline regression checks. Run with python test_runtime_integration.py."""
import gc
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch


def verify(root):
    sys.path.insert(0, str(root / "backend"))
    import app as a
    a.torch.set_num_threads(2)
    a.app.testing = True
    a.sync_accumulated_data_to_neo4j = None
    a.load_model_and_data()
    ids = a.COMPANIES.company_id.tolist()
    assert ids == a.MAPPINGS["node_list"]
    old = a.FRAUD_PROBA.copy()
    keyed = a.COMPANIES.set_index("company_id").fraud_probability.sort_index()
    a.COMPANIES = a.COMPANIES.sample(frac=1, random_state=11).reset_index(drop=True)
    a.update_global_embeddings()
    assert a.np.allclose(keyed, a.COMPANIES.set_index("company_id").fraud_probability.sort_index())
    with patch.object(a, "rebuild_full_graph", side_effect=AssertionError("Cache missed")):
        a.load_model_and_data()
    assert a.np.allclose(old, a.FRAUD_PROBA)
    assert (a.COMPANIES.predicted_fraud == (old > .5)).all()
    print("PASS graph, predictions and cache reload", len(ids))
    c = a.app.test_client()
    assert a.ROOT == root.resolve()
    assert a.USERS_FILE == root / 'data/users.json'
    assert a.MODEL_FILE == root / 'models/netra_gat_v1.pt'
    for url in ['/', '/login', '/js/story.js', '/js/transaction-wave.js', '/css/workspace.css',
                '/images/motion/orbit.mp4', '/static/images/logo.png', '/static/css/reset.css']:
        with c.get(url) as response:
            assert response.status_code == 200, url
    for url in ['/register', '/register.html']:
        assert c.get(url).location == '/login#signup'
    assert c.get("/api/statistics").status_code == 401
    assert c.post("/api/upload_data").status_code == 401
    sample = dict(username="reader", password="test-only-123", email="reader@example.invalid",
                  full_name="Test Reader", role="admin")
    assert c.post("/api/register", json=sample).status_code == 200
    assert c.post("/api/login", json=sample).json["user"]["role"] == "user"
    assert c.post("/api/upload_data").status_code == 403
    assert c.post("/api/reset_accumulation").status_code == 403
    c.post("/api/logout")
    assert c.get("/api/me").status_code == 401
    with patch.dict(os.environ, ADMIN_USER="tester", ADMIN_PASSWORD="local-test"):
        login = c.post("/api/login", json=dict(username="tester", password="local-test"))
        assert login.status_code == 200
    print("PASS login, logout and roles")
    def get(path):
        result = c.get(path, follow_redirects=True)
        assert result.status_code == 200, (path, result.status_code, result.get_json(silent=True))
        if result.is_json:
            data = result.json
            json.dumps(data, allow_nan=False)
            return data
        raw = result.data
        result.close()
        return raw
    for url in ["/companies", "/invoices", "/reports", "/dashboard", "/network", "/upload",
                "/api/me", "/api/statistics", "/api/status", "/api/quick-actions", "/api/companies",
                "/api/high_risk_companies", "/api/locations", "/api/fraud_ring_sizes",
                "/api/chart/risk_distribution", "/api/alerts"]:
        get(url)
    assert len(get("/api/companies")) == len(ids)
    assert len(get("/api/search/invoices")) == 20
    for path in ["health", "files/list", "system/stats", "fraud/summary", "data-quality", "fraud-patterns",
                 "calendar_heatmap", "top_receivers", "top_senders", "geographic-risk", "sankey-flow",
                 "chart/fraud_distribution", "chart/risk_by_location", "chart/turnover_vs_risk",
                 "fraud-gauge", "quick-action/model_performance", "network-graph", "fraud/search/invoices"]:
        get("/api/" + path)
    series = get("/api/fraud-trends")
    assert sum(series["total_counts"]) == sum(r["value"] for r in get("/api/timeline-data"))
    assert sum(series["total_counts"]) + series["invalid_dates"] == len(a.INVOICES)
    assert sum(get("/api/fraud-ring-sizes")["counts"]) == get("/api/statistics")["fraud_rings"]
    row = a.COMPANIES.dropna(subset=["GSTIN"]).iloc[0]
    chart = get("/api/network-graph?center=" + row.GSTIN)
    assert row.company_id in [n["id"] for n in chart["nodes"]]
    assert c.get("/api/network-graph?center=UNKNOWN_ID").status_code == 404
    assert get("/api/network/analysis/" + row.GSTIN)["company_id"] == row.company_id
    assert get("/api/search/companies?query=" + row.GSTIN)[0]["company_id"] == row.company_id
    assert "bdata" not in json.dumps(get("/api/top_senders"))
    assert get("/api/company/" + row.GSTIN)["company_id"] == row.company_id
    for path in ["fraud/company/risk", "fraud/network/analysis", "graph/network"]:
        get("/api/" + path + "?gstin=" + row.GSTIN)
    get("/api/fraud/invoice/risk?invoice_id=" + str(a.INVOICES.invoice_id.iloc[0]))
    prediction = c.post("/api/predict", json={"company_id": row.company_id}).json
    assert abs(prediction["fraud_probability"] - row.fraud_probability) < 1e-6
    print("PASS pages, charts, JSON, GSTIN and prediction", sum(series["total_counts"]))
    report = c.post("/api/reports/generate", json=dict(entity=row.GSTIN, type="network"))
    assert report.status_code == 200, report.json
    rid = report.json["report_id"]
    assert list((root / "docs/reports/private/dashboard").glob("*/" + rid + ".pdf"))
    assert get("/api/reports/download/" + rid).startswith(b"%PDF")
    assert c.delete("/api/reports/" + rid).status_code == 200
    assert not get("/api/reports")
    print("PASS report lifecycle")
    def upload():
        return c.post("/api/upload_data", data={
            "companies_file": (io.BytesIO(b"company_id,turnover\nNEW_1,5000\n"), "companies.csv"),
            "invoices_file": (io.BytesIO(b"invoice_id,seller_id,buyer_id,amount,date\nNEW_T,NEW_1,NEW_1,55,2025-01-01\n"), "invoices.csv")})
    samples = root / "datasets"
    samples.mkdir()
    (samples / "companies.csv").write_bytes(b"company_id,turnover\nNEW_1,5000\n")
    (samples / "invoices.csv").write_bytes(b"invoice_id,seller_id,buyer_id,amount,date\nDIFFERENT,A,B,10,2025-01-01\n")
    def request_cancel(*args, **kwargs):
        other = a.app.test_client()
        headers = {"Authorization": "Bearer " + login.json["access_token"]}
        state = other.get("/api/processing_status", headers=headers).json
        assert state["is_processing"]
        assert other.post("/api/upload_data", headers=headers).status_code == 409
        assert other.post("/api/cancel_processing", headers=headers, json={"job_id":state["job_id"]}).status_code == 202
        a.checkpoint("Training", 20)
    assert c.post("/api/upload_data", data={
        "companies_file": (io.BytesIO(b"company_id,turnover\nDUP,1\nDUP,2\n"), "invalid.csv")
    }).status_code == 422
    with patch.object(a, "retrain_full_model", side_effect=request_cancel):
        assert upload().status_code == 409
    # Identical sample uploads reuse the shared CSV. A filename alone is insufficient.
    latest = {item["filename"]: Path(item["filepath"]) for item in a.list_uploads(2)}
    assert latest["companies.csv"] == samples / "companies.csv"
    assert latest["invoices.csv"].is_relative_to(root / "data/uploads")
    assert latest["invoices.csv"].is_file()
    assert b"DIFFERENT" in (samples / "invoices.csv").read_bytes()
    print("PASS sample file reuse and distinct same-name upload")
    assert len(a.COMPANIES) == len(ids)
    with patch.object(a.logger, "exception"), patch.object(a, "retrain_full_model", return_value={}), patch.object(a.torch, "save", side_effect=OSError("test failure")):
        assert upload().status_code == 500
    assert len(a.COMPANIES) == len(ids)
    original_train = a.retrain_full_model
    with patch.object(a, "retrain_full_model", lambda graph, **kw: original_train(graph, epochs=1)):
        result = upload()
        assert result.status_code == 200, result.json
    a.load_model_and_data()
    assert len(a.COMPANIES) == len(ids)+1
    from src.db import latest_csv_pair
    companies_path, invoices_path = latest_csv_pair()
    assert companies_path == samples / "companies.csv"
    assert invoices_path == Path(a.list_uploads(1)[0]["filepath"])
    assert invoices_path.is_file() and invoices_path.is_relative_to(root / "data/uploads")
    assert a.UPLOAD_HISTORY[-1]["companies_file"] == "datasets/companies.csv"
    print("PASS mixed shared and uploaded CSV pair after restart")
    assert a.COMPANIES.set_index("company_id").loc["NEW_1", "is_fraud"] == -1
    assert get("/api/quick-action/model_performance")["data"]["epochs"] == 1
    print("PASS cancellation, concurrent upload rejection, rollback, one real training epoch, persistence and restart")
    for name in ("companies_processed.csv", "invoices_processed.csv"):
        shutil.copyfile(Path(__file__).resolve().parents[1] / "data/processed" / name, a.GRAPH_DIR.parent / name)
    assert c.post("/api/reset_accumulation").status_code == 200
    a.load_model_and_data()
    assert "NEW_1" not in a.COMPANIES.company_id.values and a.TOTAL_UPLOADS == 0
    print("PASS reset on temporary dataset")


if __name__ == "__main__":
    project = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        dest = root / project.name
        dest.mkdir()
        for file in ("app.py", "gds_analytics.py"):
            shutil.copy2(project / file, dest)
        shutil.copytree(project / "src", dest / "src", ignore=shutil.ignore_patterns("__pycache__"))
        for directory in ("data/accumulated", "models", "frontend"):
            shutil.copytree(project.parent / directory, root / directory)
        with patch("socket.socket.connect", side_effect=OSError("Offline tests only")):
            try:
                verify(root)
            finally:
                gc.collect()

