from flask import Flask, request, jsonify, send_from_directory
import torch
import pandas as pd
import numpy as np
from pathlib import Path
import pickle
import sys
import logging
import plotly.graph_objects as go
import plotly.express as px
import json
import time
import os
import networkx as nx
from collections import deque
import torch.nn as nn
from flask import g, redirect, send_file
from flask.json.provider import DefaultJSONProvider
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from contextlib import contextmanager
from collections import Counter
import tempfile
import secrets
import threading
import copy
import shutil
import hmac
import math
from torch_geometric.data import Data  # Add this import
from dotenv import load_dotenv
import hashlib
from datetime import datetime
import os

# Simple user storage
USERS_FILE = Path(__file__).parent / 'data' / 'users.json'

def _ensure_users_file():
    USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not USERS_FILE.exists():
        with open(USERS_FILE, 'w', encoding='utf-8') as f:
            json.dump({}, f)

def _load_users():
    _ensure_users_file()
    try:
        with open(USERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        logger.exception("Cannot read users")
        raise


def _save_users(users):
    _ensure_users_file()
    tmp = USERS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(users, indent=2), encoding="utf8")
    tmp.replace(USERS_FILE)


def _hash_password(password):
    return generate_password_hash(password)


def _get_user_record(users: dict, username: str):
    """Return normalized user record or None. Supports legacy string-hash storage."""
    rec = users.get(username)
    if rec is None:
        return None
    if isinstance(rec, str):
        return {"password_hash": rec, "username": username, "role": "user"}
    return rec

# Load environment variables from .env file
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

# Import modules with error handling
GNNFraudDetector = None
init_db = None
record_upload = None
list_uploads = None
encrypt_file = None
sync_accumulated_data_to_neo4j = None

try:
    from src.gnn_models.train_gnn import GNNFraudDetector
    from src.db import init_db, record_upload, list_uploads
    from src.crypto import encrypt_file
except ImportError as e:
    logger.error(f"Import error: {e}")

# Try to import Neo4j sync function from gds_analytics
try:
    from gds_analytics import sync_accumulated_data_to_neo4j
    logger.info("✓ Neo4j sync function imported from gds_analytics")
except ImportError as e:
    logger.warning(f"⚠ Could not import Neo4j sync from gds_analytics: {e}. Incremental learning will work without Neo4j sync.")

app = Flask(__name__, static_folder='static', static_url_path='/static')
app.config['JSON_SORT_KEYS'] = False
class StrictJSON(DefaultJSONProvider):
    def dumps(self, obj, **kwargs):
        def clean(value):
            if isinstance(value, dict):
                # Plotly 6 packs numeric series in binary objects. The dashboard also supports older Plotly.js.
                if "bdata" in value and "dtype" in value:
                    import base64
                    array = np.frombuffer(base64.b64decode(value["bdata"]), dtype=value["dtype"])
                    if value.get("shape"):
                        array = array.reshape(tuple(map(int, value["shape"].split(","))))
                    return clean(array.tolist())
                return {k: clean(v) for k, v in value.items()}
            if isinstance(value, (list, tuple, np.ndarray)):
                return [clean(v) for v in value]
            if isinstance(value, np.generic):
                value = value.item()
            if value is pd.NA or value is pd.NaT or (isinstance(value, float) and not math.isfinite(value)):
                return None
            return value
        kwargs["allow_nan"] = False
        return super().dumps(clean(obj), **kwargs)


app.json = StrictJSON(app)
sessions = {}
session_lock = threading.RLock()
# A single process serves the in-memory dataset. Allow concurrent read requests.
dataset_gate = threading.Condition()
readers = 0
writing = False


@contextmanager
def dataset_write():
    global writing
    with dataset_gate:
        writing = True
        dataset_gate.wait_for(lambda: readers == 0)
    try:
        yield
    finally:
        with dataset_gate:
            writing = False
            dataset_gate.notify_all()



job_lock = threading.Lock()
job_state_lock = threading.Lock()


def issue_session(user):
    token = secrets.token_urlsafe(32)
    with session_lock:
        now = time.time()
        for key in list(sessions):
            if sessions[key][0] <= now:
                del sessions[key]
        sessions[token] = (now + 28800, user)
    response = jsonify(access_token=token, user=user, role=user["role"], token_type="bearer")
    response.set_cookie("netra_session", token, httponly=True, samesite="Strict",
                        secure=request.is_secure, max_age=28800)
    return response


@app.before_request
def authorize():
    if request.method == "OPTIONS" or request.endpoint in {
        "login_page", "home", "static", "register_page"
    } or request.path.startswith(("/js/", "/css/", "/images/", "/static/")):
        return
    if request.path in {"/api/auth/login", "/api/auth/signup", "/api/login", "/api/register", "/login.html", "/register.html", "/register"}:
        return
    g.token = request.headers.get("Authorization", "").removeprefix("Bearer ") or request.cookies.get("netra_session")
    with session_lock:
        expiry, g.user = sessions.get(g.token, (0, None))
    if not g.user or expiry <= time.time():
        if request.path.startswith("/api/"):
            return jsonify(error="Sign in required"), 401
        return redirect("/login")
    if request.path in ("/api/reset_accumulation", "/admin", "/admin.html") and g.user["role"] != "admin":
        return jsonify(error="Administrator access required"), 403
    if request.path in ("/api/upload_data", "/api/files/upload", "/api/files/list", "/api/cancel_processing", "/uploads") and g.user["role"] not in ("admin", "analyst"):
        return jsonify(error="Analyst or administrator access required"), 403
    global readers
    if request.path.startswith("/api/") and request.path not in (
        "/api/processing_status", "/api/cancel_processing", "/api/upload_data", "/api/files/upload",
        "/api/reset_accumulation", "/api/me", "/api/logout"
    ):
        with dataset_gate:
            if writing:
                return jsonify(error="Dataset is being updated. Retry shortly."), 503
            readers += 1
            g.read_lock = True


@app.teardown_request
def release_read_lock(error):
    global readers
    if g.pop("read_lock", False):
        with dataset_gate:
            readers -= 1
            dataset_gate.notify_all()


@app.get("/api/me")
def current_user():
    return jsonify(g.user)


@app.post("/api/logout")
def logout():
    with session_lock:
        sessions.pop(g.token, None)
    response = jsonify(status="ok")
    response.delete_cookie("netra_session")
    return response


# Number of features used in the GNN model (must match in_channels)
NUM_NODE_FEATURES = 12  # turnover, sent_invoices, received_invoices, total_sent_amount, total_received_amount,
                        # unique_buyers, unique_sellers, circular_trading_score, gst_compliance_rate,
                        # late_filing_count, round_amount_ratio, buyer_concentration

# Global variables for model and data
MODEL = None
GRAPH_DATA = None
DEVICE = None
COMPANIES = None
INVOICES = None
MAPPINGS = None
FRAUD_PROBA = None
NETWORKX_GRAPH = None  # Add NetworkX graph for easier manipulation

# Accumulation tracking
ACCUMULATED_DATA_PATH = Path(__file__).parent / "data" / "accumulated"
UPLOAD_HISTORY = []  # Track all uploads for audit trail
TOTAL_UPLOADS = 0
LAST_RETRAIN_TIME = None

# Processing state tracking for cancellation
PROCESSING_STATE = {
    "is_processing": False,
    "should_cancel": False,
    "current_task": None,
    "progress": 0
}


def _first_bad_param(model: nn.Module):
    """Return the first parameter name that contains NaN/Inf, else None."""
    for name, param in model.named_parameters():
        if torch.isnan(param).any() or torch.isinf(param).any():
            return name
    return None


ROOT = Path(__file__).resolve().parent
GRAPH_DIR = ROOT / "data" / "processed" / "graphs"
MODEL_FILE = ROOT / "models" / "netra_gat_v1.pt"


def normalize_companies(df):
    df = df.copy()
    if "company_id" not in df:
        for col in ("GSTIN", "gstin"):
            if col in df:
                df["company_id"] = df[col]
                break
    if "company_id" not in df or df.empty:
        raise ValueError("A nonempty company_id or GSTIN column is required")
    ids = df["company_id"].fillna("").astype(str).str.strip()
    if ids.eq("").any() or ids.duplicated().any():
        raise ValueError("Company IDs must be unique and nonempty")
    df["company_id"] = ids
    if "GSTIN" not in df and "gstin" in df:
        df["GSTIN"] = df["gstin"]
    if "location" not in df:
        df["location"] = df.get("city", "Unknown")
    df["location"] = df["location"].fillna("Unknown")
    if "is_fraud" not in df:
        df["is_fraud"] = -1
    df["is_fraud"] = pd.to_numeric(df["is_fraud"], errors="raise").fillna(-1)
    if not df.is_fraud.isin([-1, 0, 1]).all():
        raise ValueError("is_fraud must be 0, 1 or missing")
    df["is_fraud"] = df.is_fraud.astype(int)
    if "turnover" not in df:
        df["turnover"] = df.get("avg_monthly_turnover", 0)
    for col, fallback in (("sent_invoice_count", "sent_invoices"),
                          ("received_invoice_count", "received_invoices"),
                          ("total_sent_amount", "total_amount_sent"),
                          ("total_received_amount", "total_amount_received"),
                          ("turnover", "avg_monthly_turnover")):
        value = df[col] if col in df else pd.Series(np.nan, index=df.index)
        df[col] = pd.to_numeric(value, errors="coerce").fillna(
            pd.to_numeric(df.get(fallback, 0), errors="coerce")).fillna(0)
    df["sent_invoices"] = df.sent_invoice_count
    df["received_invoices"] = df.received_invoice_count
    return df.sort_values("company_id").reset_index(drop=True)


def normalize_invoices(df):
    df = df.copy()
    for col in ("seller_id", "buyer_id", "amount"):
        if col not in df or df[col].isna().any():
            raise ValueError(f"Missing invoice field: {col}")
    for col in ("seller_id", "buyer_id"):
        df[col] = df[col].astype(str).str.strip()
        if df[col].eq("").any():
            raise ValueError(f"Blank {col}")
    df["amount"] = pd.to_numeric(df.amount, errors="raise")
    if not np.isfinite(df.amount).all():
        raise ValueError("Invalid invoice amount")
    dates = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    for col in ("date", "invoice_date", "transaction_date", "created_at"):
        if col in df:
            dates = dates.fillna(pd.to_datetime(df[col], errors="coerce", format="mixed", utc=True).dt.tz_localize(None))
    df["date"] = dates.dt.strftime("%Y-%m-%d")
    if "itc_claimed" not in df:
        df["itc_claimed"] = 0
    df["itc_claimed"] = pd.to_numeric(df.itc_claimed, errors="coerce").fillna(0)
    return df.reset_index(drop=True)


def resolve_company(value):
    key = str(value).strip()
    if key in NETWORKX_GRAPH:
        return key
    if "GSTIN" in COMPANIES and key:
        matches = COMPANIES.loc[COMPANIES.GSTIN.fillna("").astype(str).str.strip().str.upper().eq(key.upper()), "company_id"]
        if len(matches) == 1:
            return matches.iloc[0]
    return None


def load_model_and_data(reset=False):
    global MODEL, GRAPH_DATA, DEVICE, COMPANIES, INVOICES, MAPPINGS, NETWORKX_GRAPH
    global UPLOAD_HISTORY, TOTAL_UPLOADS, LAST_RETRAIN_TIME
    def source(kind):
        paths = [ROOT / "data" / "processed" / f"{kind}_processed.csv", ROOT / "data" / "raw" / f"{kind}.csv"]
        if not reset:
            paths.insert(0, ACCUMULATED_DATA_PATH / f"{kind}_accumulated.csv")
        return next(path for path in paths if path.exists())

    companies_path, invoices_path = source("companies"), source("invoices")
    COMPANIES = normalize_companies(read_data_file(companies_path))
    INVOICES = normalize_invoices(read_data_file(invoices_path))
    history = ACCUMULATED_DATA_PATH / "upload_history.json"
    UPLOAD_HISTORY = json.loads(history.read_text(encoding="utf8")) if history.exists() and not reset else []
    TOTAL_UPLOADS = len(UPLOAD_HISTORY)
    LAST_RETRAIN_TIME = UPLOAD_HISTORY[-1].get("timestamp") if UPLOAD_HISTORY else None
    DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    MODEL = GNNFraudDetector(in_channels=NUM_NODE_FEATURES, hidden_channels=128, out_channels=2,
                             model_type="gat", num_heads=8, dropout=0.3, num_layers=4).to(DEVICE)
    weights = MODEL_FILE if MODEL_FILE.exists() and not reset else ROOT / "models" / "best_model.pt"
    if weights.exists():
        MODEL.load_state_dict(torch.load(weights, weights_only=True, map_location=DEVICE))
        if _first_bad_param(MODEL):
            raise ValueError("Model contains non-finite weights")
    fingerprint = source_hash(companies_path, invoices_path)
    try:
        with (GRAPH_DIR / "node_mappings.pkl").open("rb") as stream:
            MAPPINGS = pickle.load(stream)
        if reset or MAPPINGS.get("source_hash") != fingerprint:
            raise ValueError("Graph cache is stale")
        GRAPH_DATA = torch.load(GRAPH_DIR / "graph_data.pt", weights_only=False, map_location="cpu")
        with (GRAPH_DIR / "networkx_graph.gpickle").open("rb") as stream:
            NETWORKX_GRAPH = pickle.load(stream)
        validate_graph(GRAPH_DATA, MAPPINGS, NETWORKX_GRAPH)
        logger.info("Restored validated graph cache")
        rebuilt = False
    except (OSError, ValueError, KeyError, EOFError, AttributeError, RuntimeError, pickle.UnpicklingError) as exc:
        logger.info("Rebuilding graph cache: %s", exc)
        NETWORKX_GRAPH, MAPPINGS, _, _ = rebuild_full_graph(COMPANIES, INVOICES)
        GRAPH_DATA = rebuild_pyg_graph(NETWORKX_GRAPH, COMPANIES)
        rebuilt = True
    if not weights.exists():
        retrain_full_model(GRAPH_DATA, epochs=50)
    update_global_embeddings()
    if rebuilt or not MODEL_FILE.exists() or reset:
        save_updated_graph_and_model(include_csv=reset, fingerprint=fingerprint)
    logger.info("Ready with %d companies and %d invoices", len(COMPANIES), len(INVOICES))


def source_hash(*paths):
    digest = hashlib.sha256(b"netra-features-v2")
    for path in paths:
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def validate_graph(graph, mappings, network):
    ids = COMPANIES.company_id.tolist()
    if (mappings["node_list"] != ids or sorted(network.nodes) != ids or
            mappings["node_to_idx"] != {v: i for i, v in enumerate(ids)} or
            graph.x.shape != (len(ids), NUM_NODE_FEATURES) or
            graph.num_edges != network.number_of_edges() or not torch.isfinite(graph.x).all()):
        raise ValueError("Graph, company IDs and model features do not match")
    graph.validate(raise_on_error=True)


@app.route('/upload', methods=['GET'])
def upload_page():
    """Serve NETRA_TAX upload page to avoid 404"""
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend"
    return send_from_directory(str(frontend_dir), 'upload.html')


def read_data_file(file_path):
    """Read data from CSV or Excel file"""
    file_path = Path(file_path)
    ext = file_path.suffix.lower()
    if ext in ['.xlsx', '.xls']:
        return pd.read_excel(file_path, dtype={k: str for k in ("company_id","seller_id","buyer_id","invoice_id","GSTIN","gstin")})
    else:
        return pd.read_csv(file_path, dtype={k: str for k in ("company_id","seller_id","buyer_id","invoice_id","GSTIN","gstin")})


class Cancelled(Exception):
    pass


def checkpoint(task, progress):
    with job_state_lock:
        if PROCESSING_STATE["should_cancel"]:
            raise Cancelled()
        PROCESSING_STATE.update(current_task=task, progress=progress)


@contextmanager
def changing_dataset():
    # Keep the previous objects intact until the complete replacement is saved.
    names = ("MODEL", "GRAPH_DATA", "COMPANIES", "INVOICES", "MAPPINGS", "NETWORKX_GRAPH",
             "FRAUD_PROBA", "UPLOAD_HISTORY", "TOTAL_UPLOADS", "LAST_RETRAIN_TIME")
    previous = {name: globals()[name] for name in names}
    try:
        globals()["MODEL"] = copy.deepcopy(MODEL)
        globals()["UPLOAD_HISTORY"] = list(UPLOAD_HISTORY)
        yield
    except BaseException:
        globals().update(previous)
        raise


@app.post("/api/upload_data")
@app.post("/api/files/upload")
def upload_data():
    if not job_lock.acquire(blocking=False):
        return jsonify(error="Another dataset update is running"), 409
    try:
        with job_state_lock:
            PROCESSING_STATE.update(is_processing=True, should_cancel=False, progress=0,
                                    current_task="Receiving files", job_id=secrets.token_hex(12),
                                    owner=g.user["username"])
        files = {key: request.files.get(key) for key in ("companies_file", "invoices_file", "file")}
        paths = {}
        rows = 0
        folder = ROOT / "data" / "uploads" / PROCESSING_STATE["job_id"]
        for key, item in files.items():
            if not item:
                continue
            name = secure_filename(item.filename)
            ext = Path(name).suffix.lower()
            if ext not in {".csv", ".xls", ".xlsx"}:
                raise ValueError("Expected CSV or Excel files")
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / (key + ext)
            item.save(path)
            df = read_data_file(path)
            if df.empty:
                raise ValueError(f"{name} has no rows")
            kind = key
            if key == "file":
                kind = "invoices_file" if {"seller_id","buyer_id"} <= set(df) else "companies_file"
            if kind in paths:
                raise ValueError("Duplicate file type")
            paths[kind] = path
            rows += len(df)
            record_upload(name, path, uploader=g.user["username"], filetype="csv" if ext==".csv" else "excel",
                          rows=len(df), columns=len(df.columns))
        if not paths:
            raise ValueError("No files uploaded")
        checkpoint("Validating data", 5)
        with dataset_write(), changing_dataset():
            result = process_dual_file_upload(paths.get("companies_file"), paths.get("invoices_file"))
        return jsonify(**result, total_rows=rows)
    except Cancelled:
        return jsonify(status="cancelled", error="Update cancelled. Previous dataset retained."), 409
    except (ValueError, KeyError, ImportError) as exc:
        return jsonify(status="failed", error=str(exc)), 422
    except Exception:
        logger.exception("Dataset update failed")
        return jsonify(status="failed", error="Update failed. Check the server log."), 500
    finally:
        with job_state_lock:
            PROCESSING_STATE.update(is_processing=False, current_task=None, should_cancel=False)
        job_lock.release()


@app.post("/api/cancel_processing")
def cancel_processing():
    with job_state_lock:
        job = PROCESSING_STATE
        if not job["is_processing"] or job["progress"] >= 95:
            return jsonify(error="No cancellable job"), 409
        if (request.get_json(silent=True) or {}).get("job_id") != job["job_id"]:
            return jsonify(error="Job changed"), 409
        if job["owner"] != g.user["username"] and g.user["role"] != "admin":
            return jsonify(error="This job belongs to another user"), 403
        job["should_cancel"] = True
        return jsonify(status="cancelling"), 202


@app.get("/api/processing_status")
def processing_status():
    with job_state_lock:
        return jsonify({k:v for k,v in PROCESSING_STATE.items() if k != "owner"})


def process_incremental_learning(file_path, filename):
    frame = read_data_file(file_path)
    if {"seller_id", "buyer_id"} <= set(frame):
        return process_dual_file_upload(None, file_path)
    return process_dual_file_upload(file_path, None)


def process_dual_file_upload(companies_path, invoices_path):
    """
    Process dual file upload (companies + invoices) for TRUE incremental learning.

    This function:
    1. Loads both companies (nodes) and invoices (edges) data
    2. MERGES with existing accumulated data
    3. Rebuilds the FULL graph with accumulated data
    4. Retrains model on full accumulated graph
    5. Returns comprehensive stats
    """
    global COMPANIES, INVOICES, NETWORKX_GRAPH, GRAPH_DATA, MAPPINGS, FRAUD_PROBA, MODEL
    global UPLOAD_HISTORY, TOTAL_UPLOADS, LAST_RETRAIN_TIME

    import time as time_module
    start_time = time_module.time()

    logger.info(f"=" * 60)
    logger.info(f"DUAL FILE INCREMENTAL LEARNING: Processing companies and invoices")
    logger.info(f"=" * 60)

    # Track upload
    TOTAL_UPLOADS += 1
    upload_record = {
        "upload_id": TOTAL_UPLOADS,
        "companies_file": str(companies_path) if companies_path else None,
        "invoices_file": str(invoices_path) if invoices_path else None,
        "timestamp": time_module.strftime("%Y-%m-%d %H:%M:%S")
    }
    UPLOAD_HISTORY.append(upload_record)

    # Record counts BEFORE processing
    companies_before = len(COMPANIES) if COMPANIES is not None else 0
    invoices_before = len(INVOICES) if INVOICES is not None else 0

    logger.info(f"State BEFORE: {companies_before} companies, {invoices_before} invoices")

    if companies_path:
        raw = read_data_file(companies_path)
        incoming = normalize_companies(raw).set_index("company_id")
        # A partial company update must not clear fields that were omitted.
        for col, source in (("turnover", "avg_monthly_turnover"), ("location", "city")):
            if col not in raw and source not in raw:
                incoming[col] = np.nan
        old = COMPANIES.set_index("company_id")
        incoming["is_fraud"] = incoming.is_fraud.mask(incoming.is_fraud.eq(-1))
        COMPANIES = normalize_companies(incoming.combine_first(old).reset_index())
    else:
        COMPANIES = COMPANIES.copy()
    if invoices_path:
        incoming = normalize_invoices(read_data_file(invoices_path))
        unknown = (set(incoming.seller_id) | set(incoming.buyer_id)) - set(COMPANIES.company_id)
        if unknown:
            raise ValueError(f"{len(unknown)} invoice parties missing from company data")
        combined = pd.concat([INVOICES, incoming], ignore_index=True)
        if "invoice_id" in combined:
            combined = combined[combined.invoice_id.isna() | ~combined.invoice_id.duplicated(keep="last")]
        INVOICES = normalize_invoices(combined)
    else:
        INVOICES = INVOICES.copy()
    checkpoint("Building graph", 15)
    for party, other, count, amount, unique in (
        ("seller_id", "buyer_id", "sent_invoice_count", "total_sent_amount", "unique_buyers"),
        ("buyer_id", "seller_id", "received_invoice_count", "total_received_amount", "unique_sellers")
    ):
        grouped = INVOICES.groupby(party)
        for col, values in ((count, grouped.size()), (amount, grouped.amount.sum()), (unique, grouped[other].nunique())):
            COMPANIES[col] = COMPANIES.company_id.map(values).fillna(0)

    COMPANIES = normalize_companies(COMPANIES)
    # Record counts AFTER
    companies_after = len(COMPANIES) if COMPANIES is not None else 0
    invoices_after = len(INVOICES) if INVOICES is not None else 0
    new_companies_count = companies_after - companies_before
    new_invoices_count = invoices_after - invoices_before

    logger.info(f"State AFTER: {companies_after} companies (+{new_companies_count}), {invoices_after} invoices (+{new_invoices_count})")

    # =========================================================================
    # REBUILD GRAPH
    # =========================================================================
    logger.info("Rebuilding full graph...")
    NETWORKX_GRAPH, MAPPINGS, total_nodes, total_edges = rebuild_full_graph(COMPANIES, INVOICES)

    # =========================================================================
    # REBUILD PyG DATA
    # =========================================================================
    logger.info("Rebuilding PyG graph data...")
    GRAPH_DATA = rebuild_pyg_graph(NETWORKX_GRAPH, COMPANIES)

    # =========================================================================
    # RETRAIN MODEL
    # =========================================================================
    logger.info("Retraining model on full graph with advanced techniques...")
    training_stats = retrain_full_model(GRAPH_DATA, epochs=50, lr=0.003)

    # =========================================================================
    # UPDATE FRAUD SCORES
    # =========================================================================
    logger.info("Updating fraud scores...")
    update_global_embeddings()

    # =========================================================================
    # PERSIST STATE
    # =========================================================================
    logger.info("Persisting state...")
    upload_record["training"] = training_stats
    checkpoint("Committing data", 95)
    save_updated_graph_and_model()

    # =========================================================================
    # SYNC TO NEO4J DATABASE (via gds_analytics)
    # =========================================================================
    if sync_accumulated_data_to_neo4j is not None:
        logger.info("Syncing accumulated data to Neo4j...")
        try:
            sync_accumulated_data_to_neo4j(COMPANIES, INVOICES, FRAUD_PROBA, upload_id=TOTAL_UPLOADS)
        except Exception as e:
            logger.error(f"Error syncing to Neo4j: {e}")
    else:
        logger.info("Neo4j sync not available - skipping sync")

    LAST_RETRAIN_TIME = time_module.strftime("%Y-%m-%d %H:%M:%S")
    processing_time = time_module.time() - start_time

    high_risk_count = int((FRAUD_PROBA > 0.7).sum()) if FRAUD_PROBA is not None else 0
    fraud_count = int((COMPANIES["predicted_fraud"] == 1).sum()) if COMPANIES is not None and "predicted_fraud" in COMPANIES.columns else 0

    logger.info(f"=" * 60)
    logger.info(f"DUAL FILE PROCESSING COMPLETE")
    logger.info(f"Total: {companies_after} companies, {invoices_after} invoices")
    logger.info(f"Processing time: {processing_time:.2f}s")
    logger.info(f"=" * 60)

    return {
        "status": "success",
        "message": f"Successfully processed {new_companies_count} companies and {new_invoices_count} invoices",
        "new_nodes": new_companies_count,
        "new_edges": new_invoices_count,
        "total_nodes": total_nodes,
        "total_edges": total_edges,
        "datasets_uploaded": TOTAL_UPLOADS,
        "training": training_stats,
        "high_risk_count": high_risk_count,
        "fraud_count": fraud_count,
        "processing_time": round(processing_time, 2)
    }


def rebuild_full_graph(companies_df, invoices_df):
    """
    Rebuild the complete NetworkX graph from accumulated data.
    This ensures graph always represents the FULL accumulated state.
    Now with EXTENDED FEATURES for better fraud detection.
    """
    global NETWORKX_GRAPH, MAPPINGS

    logger.info("Rebuilding NetworkX graph from accumulated data with extended features...")

    # Create fresh graph
    G = nx.DiGraph()

    # Add all company nodes with EXTENDED FEATURES
    for _, row in companies_df.iterrows():
        try:
            company_id = str(row["company_id"]).strip()

            # Basic features
            turnover = float(row.get("turnover", row.get("avg_monthly_turnover", 0)))
            sent_invoices = float(row.get("sent_invoice_count", row.get("total_invoices_sent", 0)))
            received_invoices = float(row.get("received_invoice_count", row.get("total_invoices_received", 0)))
            total_sent_amount = float(row.get("total_sent_amount", row.get("total_amount_sent", 0)))
            total_received_amount = float(row.get("total_received_amount", row.get("total_amount_received", 0)))

            # Extended features from dataset (risk indicators)
            unique_buyers = float(row.get("unique_buyers", 0))
            unique_sellers = float(row.get("unique_sellers", 0))
            circular_trading_score = float(row.get("circular_trading_score", 0))
            gst_compliance_rate = float(row.get("gst_compliance_rate", 1.0))
            late_filing_count = float(row.get("late_filing_count", 0))
            round_amount_ratio = float(row.get("round_amount_ratio", 0))
            buyer_concentration = float(row.get("buyer_concentration", 0))

            G.add_node(
                company_id,
                # Basic features
                turnover=turnover,
                sent_invoices=sent_invoices,
                received_invoices=received_invoices,
                total_sent_amount=total_sent_amount,
                total_received_amount=total_received_amount,
                # Extended features
                unique_buyers=unique_buyers,
                unique_sellers=unique_sellers,
                circular_trading_score=circular_trading_score,
                gst_compliance_rate=gst_compliance_rate,
                late_filing_count=late_filing_count,
                round_amount_ratio=round_amount_ratio,
                buyer_concentration=buyer_concentration,
                # Labels
                location=str(row.get("location", row.get("city", "Unknown"))),
                is_fraud=int(row.get("is_fraud", 0))
            )
        except Exception as e:
            logger.warning(f"Error adding node {row.get('company_id')}: {e}")
            continue

    # Add all edges from invoices
    edges_added = 0
    if invoices_df is not None and len(invoices_df) > 0:
        for _, row in invoices_df.iterrows():
            try:
                seller = str(row["seller_id"]).strip()
                buyer = str(row["buyer_id"]).strip()

                # Add edge if both nodes exist
                if seller in G.nodes() and buyer in G.nodes():
                    # For multi-edges, we aggregate or add new edge
                    if G.has_edge(seller, buyer):
                        # Update existing edge with aggregated amount
                        G[seller][buyer]["amount"] += float(row.get("amount", 0))
                        G[seller][buyer]["itc_claimed"] += float(row.get("itc_claimed", 0))
                    else:
                        G.add_edge(
                            seller,
                            buyer,
                            amount=float(row.get("amount", 0)),
                            itc_claimed=float(row.get("itc_claimed", 0))
                        )
                        edges_added += 1
            except Exception as e:
                continue

    # Update mappings
    node_list = sorted(list(G.nodes()))
    node_to_idx = {node: idx for idx, node in enumerate(node_list)}
    MAPPINGS = {
        "node_list": node_list,
        "node_to_idx": node_to_idx
    }

    NETWORKX_GRAPH = G

    logger.info(f"Graph rebuilt: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    return G, MAPPINGS, G.number_of_nodes(), G.number_of_edges()


def rebuild_pyg_graph(G, companies_df):
    """
    Convert NetworkX graph to PyTorch Geometric Data object.
    Now with EXTENDED FEATURES (12 features) and NORMALIZATION.
    """
    global GRAPH_DATA, NUM_NODE_FEATURES

    logger.info("Converting NetworkX to PyTorch Geometric format with extended features...")

    node_list = sorted(list(G.nodes()))
    node_to_idx = {node: idx for idx, node in enumerate(node_list)}

    # Build feature matrix with EXTENDED FEATURES (12 features)
    x_list = []
    y_list = []

    for node in node_list:
        node_data = G.nodes[node]
        features = [
            # Basic features (5)
            float(node_data.get("turnover", 0)),
            float(node_data.get("sent_invoices", 0)),
            float(node_data.get("received_invoices", 0)),
            float(node_data.get("total_sent_amount", 0)),
            float(node_data.get("total_received_amount", 0)),
            # Extended features (7) - risk indicators
            float(node_data.get("unique_buyers", 0)),
            float(node_data.get("unique_sellers", 0)),
            float(node_data.get("circular_trading_score", 0)),
            float(node_data.get("gst_compliance_rate", 1.0)),
            float(node_data.get("late_filing_count", 0)),
            float(node_data.get("round_amount_ratio", 0)),
            float(node_data.get("buyer_concentration", 0))
        ]
        x_list.append(features)
        y_list.append(int(node_data.get("is_fraud", 0)))

    x = torch.tensor(x_list, dtype=torch.float32)
    # Replace NaN/Inf with zeros to avoid corrupting normalization and model inputs
    x = torch.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)
    y = torch.tensor(y_list, dtype=torch.long)

    # Normalize features (important for GNN training)
    # Use min-max normalization to [0, 1] range
    x_min = x.min(dim=0, keepdim=True)[0]
    x_max = x.max(dim=0, keepdim=True)[0]
    x_range = x_max - x_min
    x_range[x_range == 0] = 1  # Avoid division by zero
    x = (x - x_min) / x_range

    logger.info(f"Feature matrix shape: {x.shape}, normalized to [0,1] range")

    # Build edge index
    edge_index = []
    edge_attr = []

    for u, v, data in G.edges(data=True):
        if u in node_to_idx and v in node_to_idx:
            u_idx = node_to_idx[u]
            v_idx = node_to_idx[v]
            edge_index.append([u_idx, v_idx])
            edge_attr.append([float(data.get("amount", 0))])

    if edge_index:
        edge_index = torch.tensor(edge_index, dtype=torch.long).t().contiguous()
        edge_attr = torch.tensor(edge_attr, dtype=torch.float32)
    else:
        edge_index = torch.zeros((2, 0), dtype=torch.long)
        edge_attr = torch.zeros((0, 1), dtype=torch.float32)

    # Create PyG Data object
    data = Data(
        x=x,
        edge_index=edge_index,
        edge_attr=edge_attr,
        y=y
    )

    GRAPH_DATA = data

    logger.info(f"PyG graph: {data.num_nodes} nodes, {data.num_edges} edges, features shape {x.shape}")
    return data


def retrain_full_model(graph_data, epochs=50, lr=0.003):
    """Train only on labelled nodes. Leave unknown labels out of the loss."""
    global MODEL, DEVICE
    from sklearn.model_selection import train_test_split
    graph_data = graph_data.clone().to(DEVICE)
    labels = graph_data.y.cpu().numpy()
    known = np.flatnonzero(np.isin(labels, (0, 1)))
    counts = np.bincount(labels[known], minlength=2)
    if counts.min() < 2:
        raise ValueError("Training requires at least two labelled companies per class")
    train, valid = train_test_split(known, test_size=max(2, round(len(known)*0.2)),
                                    stratify=labels[known], random_state=42)
    weights = len(train) / (2 * np.bincount(labels[train], minlength=2))
    criterion = torch.nn.CrossEntropyLoss(weight=torch.tensor(weights, dtype=torch.float32, device=DEVICE))
    y_true = labels[valid]
    # ============ Optimizer ============
    optimizer = torch.optim.AdamW(MODEL.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs, eta_min=1e-6)

    # ============ Training loop ============
    MODEL.train()
    best_combined_score = -1.0
    best_f1 = 0.0
    best_accuracy = 0.0
    best_loss = float('inf')
    patience = 20
    patience_counter = 0
    best_model_state = None
    min_epochs_before_early_stop = 10

    from sklearn.metrics import f1_score as compute_f1

    for epoch in range(epochs):
        optimizer.zero_grad()

        checkpoint("Training", 20 + int(65 * epoch / epochs))
        out = MODEL(graph_data.x, graph_data.edge_index)
        loss = criterion(out[train], graph_data.y[train])

        # Check for NaN
        if torch.isnan(loss) or torch.isinf(loss):
            logger.warning(f"NaN/Inf loss at epoch {epoch+1}, skipping")
            continue

        loss.backward()
        torch.nn.utils.clip_grad_norm_(MODEL.parameters(), max_norm=1.0)
        optimizer.step()
        scheduler.step()

        # Evaluate every 10 epochs for speed
        if (epoch + 1) % 10 == 0 or epoch == 0:
            MODEL.eval()
            with torch.no_grad():
                eval_out = MODEL(graph_data.x, graph_data.edge_index)
                pred = eval_out[valid].argmax(dim=1).cpu().numpy()

                current_f1 = compute_f1(y_true, pred, zero_division=0)
                current_acc = (pred == y_true).mean()

                # Combined score
                combined_score = 0.5 * current_f1 + 0.5 * current_acc
            MODEL.train()

            # Track best model
            if combined_score > best_combined_score:
                best_combined_score = combined_score
                best_f1 = current_f1
                best_accuracy = current_acc
                best_loss = loss.item()
                best_model_state = {k: v.clone() for k, v in MODEL.state_dict().items()}
                patience_counter = 0
            else:
                if epoch >= min_epochs_before_early_stop:
                    patience_counter += 10

            # Stop training if target metrics reached to avoid overfitting
            target_acc = 0.93
            target_f1 = 0.87
            if epoch >= min_epochs_before_early_stop and current_acc >= target_acc and current_f1 >= target_f1:
                logger.info(f"Target metrics reached at epoch {epoch+1}: Acc={current_acc:.3f}, F1={current_f1:.3f}. Stopping to avoid overfitting.")
                # save current as best if it's better
                if combined_score >= best_combined_score:
                    best_model_state = {k: v.clone() for k, v in MODEL.state_dict().items()}
                break

            if (epoch + 1) % 50 == 0:
                lr_current = optimizer.param_groups[0]['lr']
                logger.info(f"Epoch {epoch+1}/{epochs}, Loss: {loss.item():.4f}, Acc: {current_acc:.3f}, F1: {current_f1:.3f}, LR: {lr_current:.6f}")

            # Early stopping
            if epoch >= min_epochs_before_early_stop and patience_counter >= patience:
                logger.info(f"Early stopping at epoch {epoch+1}")
                break

    if best_model_state is None:
        raise ValueError("No finite training result")
    MODEL.load_state_dict(best_model_state)
    MODEL.eval()
    checkpoint("Scoring companies", 90)
    return {"validation_accuracy": float(best_accuracy), "validation_f1": float(best_f1),
            "validation_count": len(valid), "training_count": len(train), "epochs": epoch+1}


def update_global_embeddings():
    """
    Update global fraud probabilities for ALL nodes after training.
    This ensures all companies (old and new) get updated fraud scores.
    """
    global MODEL, GRAPH_DATA, DEVICE, FRAUD_PROBA, COMPANIES, MAPPINGS

    logger.info("Updating fraud probabilities for ALL companies...")

    # Get updated predictions for all nodes
    MODEL.eval()
    with torch.no_grad():
        out = MODEL(GRAPH_DATA.x.to(DEVICE), GRAPH_DATA.edge_index.to(DEVICE))
        predictions = torch.softmax(out, dim=1)
        raw_fraud_proba = predictions[:, 1].cpu().numpy()

        # Calibrate: avoid extreme values
        new_fraud_proba = 0.1 + 0.8 * raw_fraud_proba  # Map [0,1] to [0.1, 0.9]

    ids = MAPPINGS["node_list"]
    if len(ids) != len(new_fraud_proba) or not np.isfinite(new_fraud_proba).all():
        raise ValueError("Invalid model output")
    scores = COMPANIES.company_id.map(dict(zip(ids, new_fraud_proba)))
    if scores.isna().any():
        raise ValueError("No graph prediction for one or more companies")
    COMPANIES["fraud_probability"] = scores
    COMPANIES["predicted_fraud"] = (scores > 0.5).astype(int)
    FRAUD_PROBA = scores.to_numpy(copy=True)


def save_updated_graph_and_model(include_csv=True, fingerprint=None):
    """Stage and verify a matching graph, ID map, model and optional dataset."""
    validate_graph(GRAPH_DATA, MAPPINGS, NETWORKX_GRAPH)
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        stage = Path(folder)
        files = []
        def target(path):
            files.append(path)
            return stage / path.name

        if include_csv:
            cp = target(ACCUMULATED_DATA_PATH / "companies_accumulated.csv")
            ip = target(ACCUMULATED_DATA_PATH / "invoices_accumulated.csv")
            COMPANIES.to_csv(cp, index=False)
            INVOICES.to_csv(ip, index=False)
            target(ACCUMULATED_DATA_PATH / "upload_history.json").write_text(json.dumps(UPLOAD_HISTORY), encoding="utf8")
            fingerprint = source_hash(cp, ip)
        mapping = dict(MAPPINGS, source_hash=fingerprint)
        target(GRAPH_DIR / "networkx_graph.gpickle").write_bytes(pickle.dumps(NETWORKX_GRAPH))
        target(GRAPH_DIR / "node_mappings.pkl").write_bytes(pickle.dumps(mapping))
        graph = target(GRAPH_DIR / "graph_data.pt")
        torch.save(GRAPH_DATA, graph)
        validate_graph(torch.load(graph, weights_only=False, map_location="cpu"), mapping, NETWORKX_GRAPH)
        weights = target(MODEL_FILE)
        torch.save(MODEL.state_dict(), weights)
        copy.deepcopy(MODEL).load_state_dict(torch.load(weights, weights_only=True, map_location=DEVICE))
        published = []
        try:
            for path in files:
                path.parent.mkdir(exist_ok=True, parents=True)
                backup = stage / ("old-" + path.name)
                if path.exists():
                    shutil.copy2(path, backup)
                (stage / path.name).replace(path)
                published.append((path, backup))
        except Exception:
            for path, backup in reversed(published):
                if backup.exists():
                    backup.replace(path)
                else:
                    path.unlink(missing_ok=True)
            raise


@app.route('/uploads')
def uploads_list():
    try:
        init_db()
        items = list_uploads(limit=100)
        return jsonify(items)
    except Exception as e:
        logger.error(f"Error listing uploads: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@app.route('/api/accumulation_status')
def accumulation_status():
    """
    API: Get current accumulation status - shows how data has been accumulated over uploads.
    This is the key endpoint that shows the dashboard's accumulated state.
    """
    try:
        status = {
            "total_uploads": TOTAL_UPLOADS,
            "total_companies": len(COMPANIES) if COMPANIES is not None else 0,
            "total_invoices": len(INVOICES) if INVOICES is not None else 0,
            "graph_nodes": NETWORKX_GRAPH.number_of_nodes() if NETWORKX_GRAPH else 0,
            "graph_edges": NETWORKX_GRAPH.number_of_edges() if NETWORKX_GRAPH else 0,
            "last_retrain": LAST_RETRAIN_TIME,
            "upload_history": UPLOAD_HISTORY[-10:],  # Last 10 uploads
            "high_risk_count": int((FRAUD_PROBA > 0.7).sum()) if FRAUD_PROBA is not None else 0,
            "fraud_count": int((COMPANIES["predicted_fraud"] == 1).sum()) if COMPANIES is not None and "predicted_fraud" in COMPANIES.columns else 0,
            "accumulated_data_path": str(ACCUMULATED_DATA_PATH),
            "has_accumulated_companies": (ACCUMULATED_DATA_PATH / "companies_accumulated.csv").exists(),
            "has_accumulated_invoices": (ACCUMULATED_DATA_PATH / "invoices_accumulated.csv").exists()
        }
        return jsonify(status)
    except Exception as e:
        logger.error(f"Error getting accumulation status: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@app.route('/api/reset_accumulation', methods=['POST'])
def reset_accumulation():
    """
    API: Reset accumulated data to start fresh.
    Use with caution - this clears all accumulated state!
    """
    global COMPANIES, INVOICES, NETWORKX_GRAPH, GRAPH_DATA, MAPPINGS, FRAUD_PROBA
    global UPLOAD_HISTORY, TOTAL_UPLOADS, LAST_RETRAIN_TIME

    if not job_lock.acquire(blocking=False):
        return jsonify(error="Another dataset update is running"), 409
    try:
        with dataset_write(), changing_dataset():
            load_model_and_data(reset=True)
        logger.info("Accumulation reset successfully")
        return jsonify({
            "status": "success",
            "message": "Accumulated data cleared. System reset to initial state.",
            "companies_count": len(COMPANIES) if COMPANIES is not None else 0
        })
    except Exception as e:
        logger.error(f"Error resetting accumulation: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


    finally:
        job_lock.release()


@app.route('/api/high_risk_companies')
def get_high_risk_companies():
    """
    API: Get all high-risk companies from accumulated data.
    Returns companies with fraud_probability > 0.7
    """
    try:
        if COMPANIES is None or len(COMPANIES) == 0:
            return jsonify([])

        high_risk = COMPANIES[COMPANIES["fraud_probability"] > 0.7].copy()
        high_risk = high_risk.sort_values("fraud_probability", ascending=False)

        result = []
        counts = pd.concat([INVOICES.seller_id, INVOICES.buyer_id]).value_counts()
        for _, row in high_risk.iterrows():
            company_id = str(row["company_id"])

            # Get company name from various possible columns
            company_name = None
            if "company_name" in row.index and pd.notna(row["company_name"]):
                company_name = str(row["company_name"])
            elif "name" in row.index and pd.notna(row["name"]):
                company_name = str(row["name"])
            elif "gstin" in row.index and pd.notna(row["gstin"]):
                company_name = str(row["gstin"])
            else:
                # Generate a meaningful name from company_id
                company_name = f"Company {company_id[:8]}" if len(company_id) >= 8 else f"Company {company_id}"

            invoice_count = int(counts.get(company_id, 0))

            result.append({
                "company_id": company_id,
                "company_name": company_name,
                "fraud_probability": float(row["fraud_probability"]),
                "risk_level": "CRITICAL" if row["fraud_probability"] > 0.9 else "HIGH",
                "risk_score": round(float(row["fraud_probability"]) * 100, 1),
                "turnover": float(row.get("turnover", 0)),
                "location": str(row.get("location", "Unknown")),
                "is_fraud_labeled": int(row.get("is_fraud", 0)),
                "invoice_count": invoice_count
            })

        return jsonify(result)
    except Exception as e:
        logger.error(f"Error getting high-risk companies: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


# ============================================================================
# ROUTES - Pages
# ============================================================================

@app.route("/")
def home():
    """Start at secure login page"""
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend"
    return send_from_directory(str(frontend_dir), 'login.html')

@app.route("/login")
def login_page():
    """Login route - serves login page"""
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend"
    return send_from_directory(str(frontend_dir), 'login.html')


# Serve static files for the new frontend
@app.route("/js/<path:path>")
def serve_new_js(path):
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend" / "js"
    return send_from_directory(str(frontend_dir), path)

@app.route("/css/<path:path>")
def serve_new_css(path):
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend" / "css"
    return send_from_directory(str(frontend_dir), path)

@app.route("/images/<path:path>")
def serve_new_images(path):
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend" / "images"
    return send_from_directory(str(frontend_dir), path)


@app.route("/dashboard")
def dashboard():
    """Dashboard route - serves new frontend index"""
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend"
    return send_from_directory(str(frontend_dir), 'index.html')


@app.route("/companies")
def companies_page():
    """Companies route - serves new frontend company-explorer"""
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend"
    return redirect("/fraud-analysis.html")

@app.route("/invoices")
def invoices_page():
    """Invoices route - serves new frontend invoice-explorer"""
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend"
    return send_from_directory(str(frontend_dir), 'invoices.html')

@app.route("/network")
def network_page():
    """Network route - serves new frontend graph-visualizer"""
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend"
    return send_from_directory(str(frontend_dir), 'graph-visualizer.html')

@app.route("/reports")
def reports_page():
    """Reports route - serves reports page"""
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend"
    return send_from_directory(str(frontend_dir), 'reports.html')

@app.route("/admin")
def admin_page():
    """Admin route - serves admin page"""
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend"
    return send_from_directory(str(frontend_dir), 'admin.html')

@app.route("/register")
def register_page():
    """Register route - serves user registration page"""
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend"
    return redirect('/login#signup')


@app.route("/<path:filename>.html")
def serve_html_files(filename):
    """Serve any .html file from the NETRA_TAX frontend directory"""
    frontend_dir = Path(__file__).parent.parent / "NETRA_TAX" / "frontend"
    if filename in ("company-explorer", "invoice-explorer", "register"):
        return redirect({"company-explorer":"/companies", "invoice-explorer":"/invoices", "register":"/login#signup"}[filename])
    return send_from_directory(str(frontend_dir), f'{filename}.html')


# ============================================================================
# ROUTES - API
# ============================================================================

@app.route("/api/companies")
def get_companies():
    """API: Get all companies with filters - Returns companies with model predictions"""
    try:
        # Validate data is loaded
        if COMPANIES is None or len(COMPANIES) == 0:
            logger.info("No companies data available")
            return jsonify([])

        if "fraud_probability" not in COMPANIES.columns:
            logger.error("fraud_probability column missing from COMPANIES dataframe")
            logger.error(f"Available columns: {COMPANIES.columns.tolist()}")
            return jsonify([])

        logger.info(f"get_companies called - COMPANIES has {len(COMPANIES)} rows and columns: {COMPANIES.columns.tolist()}")

        # Get filters from query parameters
        risk_threshold = float(request.args.get("risk_threshold", request.args.get("min_score", 0.0)))
        location_filter = request.args.get("location", "").split(",")
        location_filter = [l.strip() for l in location_filter if l.strip()]
        search_id = request.args.get("search", "").strip()

        logger.info(f"Filters: threshold={risk_threshold}, locations={location_filter}, search={search_id}")
        logger.info(f"Sample COMPANIES data:\n{COMPANIES[['company_id', 'location', 'fraud_probability']].head(10)}")

        # Start with a copy of the companies data
        filtered_df = COMPANIES.copy()

        # Replace NaN location with "Unknown"
        filtered_df["location"] = filtered_df["location"].fillna("Unknown").astype(str)

        # Apply location filter (only if specific locations requested)
        if location_filter and location_filter != [""]:
            filtered_df = filtered_df[filtered_df["location"].isin(location_filter)]
            logger.info(f"After location filter: {len(filtered_df)} companies")

        # Apply risk threshold filter (fraud probability >= threshold)
        # Only apply if threshold > 0
        if risk_threshold > 0:
            # Handle NaN in fraud_probability by treating as 0
            filtered_df["fraud_probability"] = filtered_df["fraud_probability"].fillna(0.0)
            filtered_df = filtered_df[filtered_df["fraud_probability"] >= risk_threshold]
            logger.info(f"After risk threshold filter ({risk_threshold}): {len(filtered_df)} companies")

        # Apply search filter (company_id is a string)
        if search_id:
            matches = filtered_df.company_id.str.contains(search_id, case=False, na=False, regex=False)
            if "GSTIN" in filtered_df:
                matches |= filtered_df.GSTIN.astype("string").str.contains(search_id, case=False, na=False, regex=False)
            filtered_df = filtered_df[matches]
            logger.info(f"After search filter: {len(filtered_df)} companies")

        level = request.args.get("risk_level", "").lower()
        values = filtered_df.fraud_probability
        masks = {"high": values > .7, "medium": (values > .3) & (values <= .7), "low": values <= .3}
        if level in masks:
            filtered_df = filtered_df[masks[level]]
        # Sort by fraud probability (descending - highest risk first)
        filtered_df = filtered_df.sort_values("fraud_probability", ascending=False)

        if "limit" in request.args:
            limit = min(500, max(1, request.args.get("limit", 20, type=int)))
            start = max(0, request.args.get("page", 0, type=int)) * limit
            filtered_df = filtered_df.iloc[start:start+limit]
        # Format for JSON with proper validation
        companies_list = []
        for _, row in filtered_df.iterrows():
            try:
                fraud_prob = float(row.get("fraud_probability", 0.0) or 0.0)

                # Handle NaN values - replace with 0.0
                if pd.isna(fraud_prob):
                    fraud_prob = 0.0

                # Clamp to valid range [0, 1]
                fraud_prob = max(0.0, min(1.0, fraud_prob))

                # Get location - handle all null-like values
                location = str(row.get("location", "Unknown")).strip()
                if location in ["", "nan", "NaN", "None", "nan"]:
                    location = "Unknown"

                # Determine risk level based on fraud probability
                if fraud_prob > 0.7:
                    risk_level = "HIGH"
                elif fraud_prob > 0.3:
                    risk_level = "MEDIUM"
                else:
                    risk_level = "LOW"

                # Determine predicted fraud status
                predicted_fraud = int(row.predicted_fraud)

                company_dict = {
                    "company_id": str(row["company_id"]).strip(),
                    "location": location,
                    "turnover": float(row.get("turnover", 0) or 0),
                    "fraud_probability": fraud_prob,
                    "fraud_probability_pct": round(fraud_prob * 100, 2),
                    "risk_level": risk_level,
                    "predicted_fraud": predicted_fraud,
                    "sent_invoice_count": int(row.get("sent_invoices", 0) or 0),
                    "received_invoice_count": int(row.get("received_invoices", 0) or 0),
                    "total_sent_amount": float(row.get("total_sent_amount", 0) or 0),
                    "total_received_amount": float(row.get("total_received_amount", 0) or 0)
                }
                companies_list.append(company_dict)
            except Exception as row_error:
                logger.warning(f"Error processing company row {row.get('company_id', 'Unknown')}: {row_error}")
                continue

        logger.info(f"Returning {len(companies_list)} companies after all filters")
        if companies_list:
            logger.info(f"Sample returned: {companies_list[0]}")
            locations_returned = set([c['location'] for c in companies_list])
            logger.info(f"Unique locations in response: {locations_returned}")

        return jsonify(companies_list)

    except Exception as e:
        logger.error(f"Error in get_companies: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/company/<company_id>")
def get_company_detail(company_id):
    """API: Get company details"""
    try:
        company_id_str = resolve_company(company_id)
        company = COMPANIES[COMPANIES["company_id"].astype(str) == company_id_str]

        if len(company) == 0:
            return jsonify({"error": f"Company {company_id_str} not found"}), 404

        row = company.iloc[0]

        # Get transaction info
        outgoing = INVOICES[INVOICES["seller_id"].astype(str) == company_id_str]
        incoming = INVOICES[INVOICES["buyer_id"].astype(str) == company_id_str]

        return jsonify({
            "company_id": company_id_str,
            "location": str(row["location"]),
            "turnover": float(row["turnover"]),
            "fraud_probability": float(row["fraud_probability"]),
            "predicted_fraud": int(row["predicted_fraud"]),
            "risk_level": "HIGH" if float(row["fraud_probability"]) > 0.7 else "MEDIUM" if float(row["fraud_probability"]) > 0.3 else "LOW",
            "sent_invoice_count": int(row.get("sent_invoices", 0)),
            "received_invoice_count": int(row.get("received_invoices", 0)),
            "total_sent_amount": float(row.get("total_sent_amount", 0)),
            "total_received_amount": float(row.get("total_received_amount", 0)),
            "outgoing_invoices": len(outgoing),
            "incoming_invoices": len(incoming)
        })

    except Exception as e:
        logger.error(f"Error in get_company_detail: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/test123")
def test_route():
    """Test route to verify routing works"""
    logger.info("TEST123 route called!")
    return jsonify({"message": "Test route works!"})


@app.route("/api/status")
def api_status():
    """API: Check if backend is ready with data loaded"""
    logger.info("API STATUS route called!")
    try:
        status = {
            "ready": False,
            "model_loaded": MODEL is not None,
            "graph_loaded": GRAPH_DATA is not None,
            "companies_loaded": COMPANIES is not None and len(COMPANIES) > 0,
            "invoices_loaded": INVOICES is not None and len(INVOICES) > 0,
            "fraud_proba_loaded": FRAUD_PROBA is not None and len(FRAUD_PROBA) > 0,
            "networkx_graph_loaded": NETWORKX_GRAPH is not None,
            "total_companies": len(COMPANIES) if COMPANIES is not None else 0,
            "total_invoices": len(INVOICES) if INVOICES is not None else 0,
        }

        # Backend is ready if all critical components are loaded
        status["ready"] = (
            status["model_loaded"] and
            status["graph_loaded"] and
            status["companies_loaded"] and
            status["fraud_proba_loaded"]
        )

        return jsonify(status)

    except Exception as e:
        logger.error(f"Error in api_status: {e}", exc_info=True)
        return jsonify({
            "ready": False,
            "error": str(e)
        }), 500


@app.route("/api/statistics")
@app.get("/api/system/stats")
def get_statistics():
    """API: Get overall statistics - Only counts companies with valid model predictions"""
    try:
        # Check if data is loaded
        if FRAUD_PROBA is None or len(FRAUD_PROBA) == 0:
            logger.error("FRAUD_PROBA is not initialized")
            return jsonify({"error": "Model not loaded", "total_companies": 0}), 500

        if GRAPH_DATA is None:
            logger.error("GRAPH_DATA is not initialized")
            return jsonify({"error": "Graph data not loaded", "total_companies": 0}), 500

        if COMPANIES is None or len(COMPANIES) == 0:
            logger.error("COMPANIES is not initialized")
            return jsonify({"error": "Companies data not loaded", "total_companies": 0}), 500

        # IMPORTANT: Only count companies with valid fraud probabilities
        # Filter out null, NaN, or zero values (uninitialized data)
        valid_mask = (COMPANIES["fraud_probability"].notna()) & (COMPANIES["fraud_probability"] != 0.0)
        valid_companies = COMPANIES[valid_mask]
        valid_fraud_proba = valid_companies["fraud_probability"].values

        # Calculate statistics only for valid data
        high_risk = (valid_fraud_proba > 0.7).sum()
        medium_risk = ((valid_fraud_proba > 0.3) & (valid_fraud_proba <= 0.7)).sum()
        low_risk = (valid_fraud_proba <= 0.3).sum()

        fraud_rings = len(risk_groups())


        stats = {
            "total_companies": len(valid_companies),  # Only count valid companies
            "total_edges": int(GRAPH_DATA.num_edges),
            "high_risk_count": int(high_risk),
            "medium_risk_count": int(medium_risk),
            "low_risk_count": int(low_risk),
            "fraud_count": int((valid_companies["predicted_fraud"] == 1).sum()) if "predicted_fraud" in valid_companies.columns else 0,
            "average_fraud_probability": float(np.mean(valid_fraud_proba)) if len(valid_fraud_proba) > 0 else 0.0,
            "fraud_rings": int(fraud_rings)
        }

        logger.info(f"Returning statistics: total_companies={stats['total_companies']}, high_risk={stats['high_risk_count']}, medium_risk={stats['medium_risk_count']}, low_risk={stats['low_risk_count']}")
        return jsonify(stats)

    except Exception as e:
        logger.error(f"Error in get_statistics: {e}", exc_info=True)
        return jsonify({"error": str(e), "total_companies": 0}), 500


@app.route("/api/neo4j/status")
def neo4j_status():
    """API: Get Neo4j connection status and sync information"""
    try:
        status = {
            "available": NEO4J_AVAILABLE,
            "uri": NEO4J_URI if NEO4J_AVAILABLE else None,
            "sync_stats": None
        }

        if NEO4J_AVAILABLE:
            neo4j_stats = get_neo4j_stats()
            status["sync_stats"] = neo4j_stats

        return jsonify(status)

    except Exception as e:
        logger.error(f"Error getting Neo4j status: {e}")
        return jsonify({
            "available": False,
            "error": str(e)
        }), 500

@app.route("/api/chart/fraud_distribution")
def chart_fraud_distribution():
    """API: Fraud distribution chart - returns Plotly JSON"""
    try:
        fraud_dist = COMPANIES["predicted_fraud"].value_counts()

        fig = go.Figure(data=[
            go.Bar(x=["Normal", "Fraud"],
                   y=[fraud_dist.get(0, 0), fraud_dist.get(1, 0)],
                   marker=dict(color=["green", "red"]))
        ])
        fig.update_layout(
            title="Fraud Distribution",
            xaxis_title="Status",
            yaxis_title="Count",
            height=400,
            showlegend=False
        )

        return jsonify(fig.to_dict())

    except Exception as e:
        logger.error(f"Error in chart_fraud_distribution: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/chart/risk_distribution")
def chart_risk_distribution():
    """API: Risk score distribution chart - returns Plotly JSON"""
    try:
        # Add diagnostic logging for fraud probability distribution
        if FRAUD_PROBA is not None and len(FRAUD_PROBA) > 0:
            logger.info(f"=== FRAUD PROBABILITY DIAGNOSTICS ===")
            logger.info(f"Total companies: {len(FRAUD_PROBA)}")
            logger.info(f"Min probability: {FRAUD_PROBA.min():.4f}")
            logger.info(f"Max probability: {FRAUD_PROBA.max():.4f}")
            logger.info(f"Mean probability: {FRAUD_PROBA.mean():.4f}")
            logger.info(f"Median probability: {np.median(FRAUD_PROBA):.4f}")
            logger.info(f"Values at exactly 0.0: {(FRAUD_PROBA == 0.0).sum()}")
            logger.info(f"Values at exactly 1.0: {(FRAUD_PROBA == 1.0).sum()}")
            logger.info(f"Values between 0.1-0.9: {((FRAUD_PROBA > 0.1) & (FRAUD_PROBA < 0.9)).sum()}")
            logger.info(f"Unique values: {len(np.unique(FRAUD_PROBA))}")

        fig = go.Figure(data=[
            go.Histogram(
                x=FRAUD_PROBA.tolist(),  # Convert numpy array to list
                nbinsx=30,
                marker=dict(color="blue"),
                hovertemplate='Fraud Probability: %{x:.2f}<br>Count: %{y}<extra></extra>'
            )
        ])
        fig.update_layout(
            title="Fraud Probability Distribution",
            xaxis_title="Fraud Probability",
            yaxis_title="Count",
            height=400,
            hovermode='closest',
            hoverlabel=dict(
                bgcolor='white',
                bordercolor='#0F4C5C',
                font=dict(family='Inter, sans-serif', size=13, color='#1A1A1A'),
                align='left',
                namelength=0
            )
        )
        fig.add_vline(x=0.5, line_dash="dash", line_color="red",
                     annotation_text="Threshold: 0.50")

        return jsonify(fig.to_dict())

    except Exception as e:
        logger.error(f"Error in chart_risk_distribution: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/chart/risk_by_location")
def chart_risk_by_location():
    """API: Risk by location chart - returns Plotly JSON"""
    try:
        df = COMPANIES.copy()
        df["location"] = df["location"].fillna("Unknown")

        fig = px.box(
            df,
            x="location",
            y="fraud_probability",
            title="Fraud Probability Distribution by Location",
            labels={"fraud_probability": "Fraud Probability", "location": "Location"}
        )
        fig.update_layout(height=400)

        # Serialize with custom encoder
        fig_dict = fig.to_dict()
        return jsonify(fig_dict)

    except Exception as e:
        logger.error(f"Error in chart_risk_by_location: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/chart/turnover_vs_risk")
def chart_turnover_vs_risk():
    """API: Turnover vs Risk scatter plot - returns Plotly JSON"""
    try:
        df = COMPANIES.copy()
        df["location"] = df["location"].fillna("Unknown")

        fig = px.scatter(
            df,
            x="turnover",
            y="fraud_probability",
            color="predicted_fraud",
            title="Company Turnover vs Fraud Risk",
            labels={"turnover": "Turnover (₹)", "fraud_probability": "Fraud Probability"},
            hover_data=["company_id", "location"]
        )
        fig.update_layout(height=400)

        # Serialize with custom encoder
        fig_dict = fig.to_dict()
        return jsonify(fig_dict)

    except Exception as e:
        logger.error(f"Error in chart_turnover_vs_risk: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# EXPLORER API ENDPOINTS
# ============================================================================

@app.route("/api/search/companies")
@app.get("/api/fraud/search/companies")
def search_companies():
    """API: Search companies by GSTIN or name with risk filtering"""
    try:
        if COMPANIES is None or len(COMPANIES) == 0:
            return jsonify({"error": "Companies data not loaded"}), 500

        query = request.args.get("query", "").strip()
        risk_threshold = float(request.args.get("risk_threshold", request.args.get("min_score", 0.0)))
        page = int(request.args.get("page", 0))
        page_size = int(request.args.get("page_size", 20))

        if not query:
            return jsonify([])

        # Search by company_id, GSTIN or company name
        filtered_df = COMPANIES.copy()
        filtered_df["company_id"] = filtered_df["company_id"].astype(str)

        mask = pd.Series(False, index=filtered_df.index)
        for col in ("company_id", "company_name", "name", "GSTIN"):
            if col in filtered_df:
                mask |= filtered_df[col].astype("string").str.contains(query, case=False, na=False, regex=False)
        filtered_df = filtered_df[mask]

        # Apply risk threshold
        if risk_threshold > 0:
            filtered_df = filtered_df[filtered_df["fraud_probability"] >= risk_threshold]

        # Sort by risk score descending
        filtered_df = filtered_df.sort_values("fraud_probability", ascending=False)

        # Paginate
        start = page * page_size
        end = start + page_size
        page_df = filtered_df.iloc[start:end]

        # Format results
        results = []
        members = risk_members()
        for _, row in page_df.iterrows():
            company_id = str(row["company_id"])

            # Count invoices
            sent_count = int(row.get("sent_invoices", 0))
            received_count = int(row.get("received_invoices", 0))
            invoice_count = sent_count + received_count

            in_fraud_ring = company_id in members
            results.append({
                "company_id": company_id,
                "gstin": row.get("GSTIN") if pd.notna(row.get("GSTIN")) else company_id,
                "name": row.get("company_name", row.get("name", "Unknown")),
                "risk_score": float(row["fraud_probability"]),
                "risk_level": "HIGH" if row["fraud_probability"] > 0.7 else "MEDIUM" if row["fraud_probability"] > 0.3 else "LOW",
                "invoice_count": invoice_count,
                "in_fraud_ring": in_fraud_ring,
                "turnover": float(row.get("turnover", 0)),
                "location": str(row.get("location", "Unknown"))
            })

        return jsonify(results)

    except Exception as e:
        logger.error(f"Error in search_companies: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/search/invoices")
@app.get("/api/fraud/search/invoices")
def search_invoices():
    """API: Search invoices by company ID, name, or invoice ID"""
    try:
        if INVOICES is None or len(INVOICES) == 0:
            return jsonify({"error": "Invoices data not loaded"}), 500

        query = request.args.get("query", "").strip()
        status_filter = request.args.get("status", "").strip()
        page = int(request.args.get("page", 0))
        page_size = int(request.args.get("page_size", 20))

        filtered_df = INVOICES
        if query:
            mask = pd.Series(False, index=filtered_df.index)
            for col in ("seller_id", "buyer_id", "invoice_id"):
                if col in filtered_df:
                    mask |= filtered_df[col].astype(str).str.contains(query, case=False, na=False, regex=False)
            filtered_df = filtered_df[mask]
        lookup = COMPANIES.set_index("company_id").fraud_probability
        risks = (filtered_df.seller_id.map(lookup).fillna(0) + filtered_df.buyer_id.map(lookup).fillna(0)) / 2
        filters = {"flagged": risks > .7, "review": (risks > .5) & (risks <= .7), "clear": risks <= .5}
        if status_filter in filters:
            filtered_df = filtered_df[filters[status_filter]]
        page_size = min(200, max(1, page_size))
        start = max(0, page) * page_size
        results = []
        for idx, row in filtered_df.iloc[start:start+page_size].iterrows():
            seller_id, buyer_id = row.seller_id, row.buyer_id
            seller_risk = float(lookup.get(seller_id, 0))
            buyer_risk = float(lookup.get(buyer_id, 0))
            risk_score = float(risks.at[idx])
            flagged = risk_score > .7
            invoice_data = {
                "id": str(row.get("invoice_id", f"INV-{len(results)}")),
                "from_gstin": seller_id,
                "to_gstin": buyer_id,
                "amount": float(row.get("amount", 0)),
                "gst_amount": float(row.get("itc_claimed", 0)),
                "date": str(row.get("date", "Unknown")),
                "risk_score": risk_score,
                "from_risk_score": seller_risk,
                "to_risk_score": buyer_risk,
                "flagged": flagged,
                "from_name": "Unknown",
                "to_name": "Unknown",
                "risk_indicators": []
            }

            # Add risk indicators
            if risk_score > 0.7:
                invoice_data["risk_indicators"].append({
                    "name": "High Risk Transaction",
                    "description": "Both parties have elevated fraud risk scores"
                })

            if row.get("amount", 0) > 1000000:
                invoice_data["risk_indicators"].append({
                    "name": "Large Transaction",
                    "description": "Transaction amount exceeds ₹10 lakhs"
                })

            results.append(invoice_data)

        return jsonify(results)
    except Exception as e:
        logger.exception("Invoice search failed")
        return jsonify({"error": str(e)}), 500


@app.route("/api/network/analysis/<gstin>")
def get_network_analysis(gstin):
    """API: Get network analysis for a specific company"""
    try:
        if NETWORKX_GRAPH is None:
            return jsonify({"error": "Network graph not loaded"}), 500

        requested = gstin
        gstin = resolve_company(gstin)
        if gstin is None:
            return jsonify({"error": "Company not found in network"}), 404

        # Get company index
        company_idx = COMPANIES[COMPANIES["company_id"].astype(str) == gstin].index
        if len(company_idx) == 0:
            return jsonify({"error": f"Company {gstin} not found"}), 404

        idx = company_idx[0]
        gnn_risk_score = float(FRAUD_PROBA[idx]) if idx < len(FRAUD_PROBA) else 0.0

        # Network metrics
        neighbors = (set(NETWORKX_GRAPH.successors(gstin)) | set(NETWORKX_GRAPH.predecessors(gstin))) - {gstin}
        connected_entities = len(neighbors)

        # Calculate network depth (BFS depth)
        try:
            depths = nx.single_source_shortest_path_length(NETWORKX_GRAPH.to_undirected(as_view=True), gstin, cutoff=3)
            network_depth = max(depths.values()) if depths else 0
        except:
            network_depth = 0

        # Check if in fraud ring
        high_risk_neighbors = 0
        for neighbor in neighbors:
            neighbor_idx = COMPANIES[COMPANIES["company_id"].astype(str) == str(neighbor)].index
            if len(neighbor_idx) > 0 and neighbor_idx[0] < len(FRAUD_PROBA):
                if FRAUD_PROBA[neighbor_idx[0]] > 0.7:
                    high_risk_neighbors += 1

        in_fraud_ring = gstin in risk_members()

        # Risk factors
        risk_factors = []
        if gnn_risk_score > 0.7:
            risk_factors.append({
                "name": "High GNN Risk Score",
                "description": f"Model predicts {gnn_risk_score*100:.1f}% fraud probability"
            })

        if high_risk_neighbors > 0:
            risk_factors.append({
                "name": "High-Risk Network",
                "description": f"Connected to {high_risk_neighbors} high-risk entities"
            })

        if connected_entities > 50:
            risk_factors.append({
                "name": "Extensive Network",
                "description": f"Connected to {connected_entities} entities (potential shell network)"
            })

        # Calculate centrality
        try:
            degree_centrality = nx.degree_centrality(NETWORKX_GRAPH)[gstin]
        except:
            degree_centrality = 0.0

        return jsonify({
            "gstin": requested,
            "company_id": gstin,
            "connected_entities": connected_entities,
            "network_depth": network_depth,
            "in_fraud_ring": in_fraud_ring,
            "gnn_risk_score": gnn_risk_score,
            "network_centrality": degree_centrality,
            "pattern_anomalies": len(risk_factors),
            "risk_factors": risk_factors,
            "historical_patterns": "Analysis based on transaction network"
        })

    except Exception as e:
        logger.error(f"Error in get_network_analysis: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.get("/api/health")
def health():
    return jsonify(status="ready" if MODEL is not None else "starting",
                   api_healthy=True, model_loaded=MODEL is not None, timestamp=datetime.utcnow().isoformat())


@app.get("/api/fraud/summary")
def summary():
    stats = get_statistics().get_json()
    return jsonify(**stats, total_entities=len(COMPANIES), total_invoices_analyzed=len(INVOICES),
                   fraud_rings_detected=stats["fraud_rings"], avg_fraud_score=stats["average_fraud_probability"])


@app.get("/api/files/list")
def uploaded_files():
    init_db()
    return jsonify(list_uploads())


@app.get("/api/fraud/network/analysis")
def network_lookup():
    return get_network_analysis(request.args.get("gstin", ""))


@app.get("/api/fraud/company/risk")
def company_risk():
    key = resolve_company(request.args.get("gstin", ""))
    if not key:
        return jsonify(error="Company not found"), 404
    row = COMPANIES.loc[COMPANIES.company_id == key].iloc[0]
    score = float(row.fraud_probability)
    return jsonify(company_id=key, gstin=row.get("GSTIN"), company_name=row.get("name", key),
                   fraud_score=score, risk_level="HIGH" if score>.7 else "MEDIUM" if score>.3 else "LOW",
                   connected_entities=len(set(NETWORKX_GRAPH.predecessors(key)) | set(NETWORKX_GRAPH.successors(key))))


@app.get("/api/fraud/invoice/risk")
def invoice_risk():
    key = request.args.get("invoice_id", "")
    if not key or "invoice_id" not in INVOICES:
        return jsonify(error="Invoice ID required"), 400
    rows = INVOICES[INVOICES.invoice_id == key]
    if rows.empty:
        return jsonify(error="Invoice not found"), 404
    row = rows.iloc[0]
    scores = COMPANIES.set_index("company_id").fraud_probability
    if row.seller_id not in scores or row.buyer_id not in scores:
        return jsonify(error="Missing counterparty score"), 422
    score = (scores[row.seller_id] + scores[row.buyer_id]) / 2
    return jsonify(invoice_id=key, seller_id=row.seller_id, buyer_id=row.buyer_id, amount=row.amount,
                   fraud_probability=score, risk_level="HIGH" if score>.7 else "MEDIUM" if score>.3 else "LOW")


def report_directory():
    owner = hashlib.sha256(g.user["username"].encode()).hexdigest()
    folder = ROOT.parent / "docs" / "reports" / "private" / "dashboard" / owner
    folder.mkdir(parents=True, exist_ok=True)
    return folder


@app.get("/api/reports")
def list_reports():
    records = [json.loads(file.read_text(encoding="utf8")) for file in report_directory().glob("*.json")]
    return jsonify(sorted(records, key=lambda rec: rec["date"], reverse=True))


@app.post("/api/reports/generate")
@app.get("/api/report/generate/<gstin>")
def generate_report(gstin=None):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_pdf import FigureCanvasPdf
    data = request.get_json(silent=True) or {}
    company = resolve_company(gstin or data.get("entity") or request.args.get("gstin", ""))
    kind = data.get("type", request.args.get("template", "comprehensive"))
    if not company:
        return jsonify(error="Unknown company ID or GSTIN"), 404
    if kind not in ("comprehensive", "network", "executive"):
        return jsonify(error="Invalid report type"), 400
    row = COMPANIES.loc[COMPANIES.company_id == company].iloc[0]
    rid = secrets.token_hex(16)
    folder = report_directory()
    meta = dict(id=rid, name=kind.title()+" analysis", type=kind, entity=company, pages=1,
                date=datetime.utcnow().isoformat()+"Z", status="completed")
    figure = Figure(figsize=(8.27, 11.69), facecolor="white")
    canvas = FigureCanvasPdf(figure)
    def line(y, value, size=12, colour="#193852"):
        figure.text(.09, y, str(value)[:80], fontsize=size, color=colour, parse_math=False)
    line(.93, "NETRA TAX     /     " + kind.upper(), 13, "#087e81")
    line(.86, "Company risk review", 24)
    line(.80, "Company ID     " + company)
    line(.76, "Generated       " + meta["date"])
    line(.69, f"Model score    {row.fraud_probability:.1%}", 18)
    line(.64, "A model score is a screening signal. Verify the underlying transactions.", 10)
    graph = NETWORKX_GRAPH
    line(.56, f"Suppliers    {graph.in_degree(company)}        Buyers    {graph.out_degree(company)}")
    if kind != "network":
        sold = INVOICES[INVOICES.seller_id == company]
        bought = INVOICES[INVOICES.buyer_id == company]
        line(.50, f"Sales          {len(sold)} invoices     INR {sold.amount.sum():,.2f}")
        line(.46, f"Purchases   {len(bought)} invoices     INR {bought.amount.sum():,.2f}")
    if kind != "executive":
        peers = set(graph.predecessors(company)) | set(graph.successors(company))
        top = COMPANIES[COMPANIES.company_id.isin(peers)].nlargest(6, "fraud_probability")
        line(.39, "Linked companies by model score", 14, "#087e81")
        for i, peer in enumerate(top.itertuples()):
            line(.34-i*.04, f"{peer.company_id}     {peer.fraud_probability:.1%}")
    line(.06, "Report ID   " + rid, 9)
    canvas.print_pdf(str(folder / (rid + ".pdf")))
    (folder / (rid + ".json")).write_text(json.dumps(meta), encoding="utf8")
    return jsonify(report_id=rid, status="generated", gstin=gstin or company)


@app.get("/api/reports/download/<rid>")
@app.delete("/api/reports/<rid>")
def report_file(rid):
    if len(rid) != 32 or any(c not in "0123456789abcdef" for c in rid):
        return jsonify(error="Invalid report ID"), 404
    path = report_directory() / (rid + ".pdf")
    if not path.is_file():
        return jsonify(error="Report not found"), 404
    if request.method == "DELETE":
        path.unlink()
        path.with_suffix(".json").unlink(missing_ok=True)
        return jsonify(status="deleted")
    return send_file(path, mimetype="application/pdf", as_attachment=request.args.get("view") != "1")


# Additional data endpoints to support React charts

@app.route("/api/locations")
def api_locations():
    """Return list of unique company locations from all companies."""
    try:
        if COMPANIES is None or len(COMPANIES) == 0:
            return jsonify([])

        df = COMPANIES.copy()

        # Get all locations, handling NaN and "Unknown"
        df["location"] = df["location"].fillna("Unknown")
        locations = df["location"].astype(str).tolist()

        # Remove "nan" strings and duplicates
        locations = [l for l in locations if l != "nan" and l != "Unknown"]
        locations = sorted(list(set(locations)))

        # Add Unknown at the end if it exists
        if any(df["location"].astype(str) == "Unknown"):
            locations.append("Unknown")

        logger.info(f"Returning {len(locations)} unique locations: {locations[:10]}")
        return jsonify(locations)
    except Exception as e:
        logger.error(f"Error in api_locations: {e}", exc_info=True)
        return jsonify([]), 200


@app.route("/api/top_senders")
def api_top_senders():
    """Top 10 sellers by total invoice amount (horizontal bar chart)."""
    try:
        if INVOICES is None or INVOICES.empty:
            return jsonify({"data": [], "layout": {"title": "No invoice data"}})

        df = INVOICES.copy()
        # Handle amount column - check if exists, convert to numeric
        if "amount" not in df.columns:
            logger.error(f"Amount column missing! Available: {list(df.columns)}")
            return jsonify({"error": "Amount column not found"}), 400

        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
        logger.info(f"Amount column stats: min={df['amount'].min()}, max={df['amount'].max()}, mean={df['amount'].mean():.2f}")

        # Check if seller_id column exists
        seller_col = "seller_id" if "seller_id" in df.columns else df.columns[0]
        sellers = df.groupby(df[seller_col].astype(str))[["amount"]].sum().nlargest(10, "amount").sort_values("amount").reset_index()

        fig = go.Figure(
            data=[go.Bar(
                x=sellers["amount"],
                y=sellers[seller_col],
                orientation='h',
                marker=dict(color="#FFB703"),
                hovertemplate='<b>%{y}</b><br>Total Sent: ₹%{x:,.0f}<extra></extra>'
            )]
        )
        fig.update_layout(
            title="Top Invoice Senders",
            xaxis_title="Total Amount (₹)",
            yaxis_title="Seller (GSTIN)",
            hovermode='y',
            hoverlabel=dict(
                bgcolor='white',
                bordercolor='#F77F00',
                font=dict(family='Inter, sans-serif', size=13, color='#1A1A1A'),
                align='left',
                namelength=0
            )
        )
        return jsonify(fig.to_dict())
    except Exception as e:
        logger.error(f"Error in api_top_senders: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/top_receivers")
def api_top_receivers():
    """Top 10 buyers by total invoice amount (horizontal bar chart)."""
    try:
        if INVOICES is None or INVOICES.empty:
            return jsonify({"data": [], "layout": {"title": "No invoice data"}})

        df = INVOICES.copy()
        # Handle amount column - check if exists, convert to numeric
        if "amount" not in df.columns:
            logger.error(f"Amount column missing! Available: {list(df.columns)}")
            return jsonify({"error": "Amount column not found"}), 400

        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
        logger.info(f"Amount column stats: min={df['amount'].min()}, max={df['amount'].max()}, mean={df['amount'].mean():.2f}")

        # Check if buyer_id column exists
        buyer_col = "buyer_id" if "buyer_id" in df.columns else df.columns[1] if len(df.columns) > 1 else df.columns[0]
        buyers = df.groupby(df[buyer_col].astype(str))[["amount"]].sum().nlargest(10, "amount").sort_values("amount").reset_index()

        fig = go.Figure(
            data=[go.Bar(
                x=buyers["amount"],
                y=buyers[buyer_col],
                orientation='h',
                marker=dict(color="#0F4C5C"),
                hovertemplate='<b>%{y}</b><br>Total Received: ₹%{x:,.0f}<extra></extra>'
            )]
        )
        fig.update_layout(
            title="Top Invoice Receivers",
            xaxis_title="Total Amount (₹)",
            yaxis_title="Buyer (GSTIN)",
            hovermode='y',
            hoverlabel=dict(
                bgcolor='white',
                bordercolor='#0F4C5C',
                font=dict(family='Inter, sans-serif', size=13, color='#1A1A1A'),
                align='left',
                namelength=0
            )
        )
        return jsonify(fig.to_dict())
    except Exception as e:
        logger.error(f"Error in api_top_receivers: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/fraud_ring_sizes")
def api_fraud_ring_sizes():
    fig = go.Figure(data=[go.Histogram(x=risk_groups(), marker=dict(color="#D62828"))])
    fig.update_layout(title="High-risk connected groups", xaxis_title="Companies", yaxis_title="Groups")
    return jsonify(fig.to_dict())


@app.route("/api/centrality_heatmap")
def api_centrality_heatmap():
    """Heatmap of centrality metrics (degree, betweenness, closeness) for top nodes."""
    try:
        if NETWORKX_GRAPH is None or NETWORKX_GRAPH.number_of_nodes() == 0:
            fig = go.Figure()
            fig.update_layout(title="Centrality Score Heatmap")
            return jsonify(fig.to_dict())

        # Compute centralities
        deg = nx.degree_centrality(NETWORKX_GRAPH)
        bet = nx.betweenness_centrality(NETWORKX_GRAPH, k=min(100, NETWORKX_GRAPH.number_of_nodes()))
        clo = nx.closeness_centrality(NETWORKX_GRAPH)

        # Pick top N by degree
        top_ids = [n for n, _ in sorted(deg.items(), key=lambda x: x[1], reverse=True)[:20]]
        metrics = ["degree", "betweenness", "closeness"]
        z = []
        y_labels = []
        for nid in top_ids:
            y_labels.append(str(nid))
            z.append([deg.get(nid, 0.0), bet.get(nid, 0.0), clo.get(nid, 0.0)])

        fig = go.Figure(data=[go.Heatmap(z=z, x=metrics, y=y_labels, colorscale='YlOrRd')])
        fig.update_layout(title="Centrality Score Heatmap", xaxis_title="Metric", yaxis_title="Company (GSTIN)")
        return jsonify(fig.to_dict())
    except Exception as e:
        logger.error(f"Error in api_centrality_heatmap: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/calendar_heatmap")
def api_calendar_heatmap():
    """Calendar heatmap of invoice counts per day for recent months."""
    try:
        if INVOICES is None or INVOICES.empty or "date" not in INVOICES.columns:
            # Minimal figure
            fig = go.Figure()
            fig.update_layout(title="Invoice Calendar Heatmap")
            return jsonify(fig.to_dict())

        df = INVOICES.copy()
        df["date"] = pd.to_datetime(df["date"], errors='coerce')
        df = df.dropna(subset=["date"])  # remove invalid dates
        df["day"] = df["date"].dt.date
        counts = df.groupby("day").size().reset_index(name="count")

        # Build heatmap-compatible arrays: weeks on y, days-of-week on x
        counts["dow"] = pd.to_datetime(counts["day"]).dt.weekday  # 0=Mon
        counts["week"] = pd.to_datetime(counts["day"]).dt.strftime("%G-W%V")

        pivot = counts.pivot_table(index="week", columns="dow", values="count", aggfunc="sum", fill_value=0).reindex(columns=range(7), fill_value=0)
        z = pivot.values.tolist()
        x = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        y = pivot.index.tolist()

        fig = go.Figure(data=[go.Heatmap(z=z, x=x, y=y, colorscale='Blues')])
        fig.update_layout(title="Invoice Calendar Heatmap", xaxis_title="Day of Week", yaxis_title="ISO Week")
        return jsonify(fig.to_dict())
    except Exception as e:
        logger.error(f"Error in api_calendar_heatmap: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/top_senders_table")
def get_top_senders_table():
    """API: Top invoice senders as table data (JSON)"""
    try:
        # Check if seller_id column exists, if not use first column as sender
        sender_col = "seller_id" if "seller_id" in INVOICES.columns else INVOICES.columns[0]
        logger.info(f"Using column '{sender_col}' for sellers")

        top_senders = INVOICES.groupby(sender_col).size().nlargest(10)
        logger.info(f"Found {len(top_senders)} top senders")

        data = []
        for sender_id, count in top_senders.items():
            sender_id_str = str(sender_id).strip()
            company = COMPANIES[COMPANIES["company_id"].astype(str) == sender_id_str]
            if len(company) > 0:
                fraud_prob = float(company.iloc[0].get('fraud_probability', 0))
                data.append({
                    "company_id": sender_id_str,
                    "invoice_count": int(count),
                    "fraud_probability": f"{fraud_prob:.2%}"
                })

        logger.info(f"Returning {len(data)} senders with matching companies")
        return jsonify(data)

    except Exception as e:
        logger.error(f"Error in get_top_senders_table: {e}", exc_info=True)
        return jsonify({"error": str(e), "invoices_cols": list(INVOICES.columns)}), 500


@app.route("/api/top_receivers_table")
def get_top_receivers_table():
    """API: Top invoice receivers as table data (JSON)"""
    try:
        # Check if buyer_id column exists, if not use second column as receiver
        receiver_col = "buyer_id" if "buyer_id" in INVOICES.columns else (INVOICES.columns[1] if len(INVOICES.columns) > 1 else INVOICES.columns[0])
        logger.info(f"Using column '{receiver_col}' for receivers")

        top_receivers = INVOICES.groupby(receiver_col).size().nlargest(10)
        logger.info(f"Found {len(top_receivers)} top receivers")

        data = []
        for receiver_id, count in top_receivers.items():
            receiver_id_str = str(receiver_id).strip()
            company = COMPANIES[COMPANIES["company_id"].astype(str) == receiver_id_str]
            if len(company) > 0:
                fraud_prob = float(company.iloc[0].get('fraud_probability', 0))
                data.append({
                    "company_id": receiver_id_str,
                    "invoice_count": int(count),
                    "fraud_probability": f"{fraud_prob:.2%}"
                })

        logger.info(f"Returning {len(data)} receivers with matching companies")
        return jsonify(data)

    except Exception as e:
        logger.error(f"Error in get_top_receivers_table: {e}", exc_info=True)
        return jsonify({"error": str(e), "invoices_cols": list(INVOICES.columns)}), 500

# Removed duplicate old endpoints - using correct implementations at lines 2092-2163
# that use .sum() on amounts instead of .size() on invoice counts
# Note: /api/locations is defined at line ~2143


@app.route("/api/predict", methods=["POST"])
def predict():
    """API: Single company prediction"""
    try:
        data = request.get_json()
        company_id = data.get("company_id")

        if not company_id:
            return jsonify({"error": "company_id is required"}), 400

        company_id = resolve_company(company_id)
        node_list = MAPPINGS["node_list"]
        if company_id not in node_list:
            return jsonify({"error": f"Company ID {company_id} not found"}), 404

        node_idx = node_list.index(company_id)
        fraud_proba = float(FRAUD_PROBA[node_idx])

        company_row = COMPANIES[COMPANIES["company_id"] == company_id].iloc[0]

        return jsonify({
            "company_id": company_id,
            "fraud_probability": fraud_proba,
            "is_fraud": float(fraud_proba > 0.5),
            "risk_level": "HIGH" if fraud_proba > 0.7 else "MEDIUM" if fraud_proba > 0.3 else "LOW",
            "location": company_row["location"],
            "turnover": float(company_row["turnover"])
        })

    except Exception as e:
        logger.error(f"Error in predict: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/chatbot", methods=['POST'])
def chatbot_api():
    """API endpoint for chatbot queries - supports Grok (xAI) and Groq"""
    try:
        # Get the user message
        data = request.get_json()
        user_message = data.get('message', '')

        if not user_message:
            return jsonify({'error': 'No message provided'}), 400

        # Check for Grok API key first (xAI), then fall back to Groq
        GROK_API_KEY = os.environ.get("GROK_API_KEY", "").strip() or os.environ.get("XAI_API_KEY", "").strip()
        GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()

        # Get data statistics for context
        def get_data_statistics():
            stats = []

            if COMPANIES is not None:
                stats.append(f"Companies Dataset: {len(COMPANIES)} records")
                if "is_fraud" in COMPANIES.columns:
                    fraud_count = COMPANIES["predicted_fraud"].sum()
                    stats.append(f"Fraud Companies: {fraud_count} ({fraud_count/len(COMPANIES)*100:.2f}%)")
                if "fraud_probability" in COMPANIES.columns:
                    high_risk = (COMPANIES["fraud_probability"] > 0.7).sum()
                    stats.append(f"High Risk Companies (>70%): {high_risk}")
                if "turnover" in COMPANIES.columns:
                    stats.append(f"Total Turnover: ₹{COMPANIES['turnover'].sum():,.0f}")
                    stats.append(f"Average Turnover: ₹{COMPANIES['turnover'].mean():,.0f}")
                if "location" in COMPANIES.columns:
                    stats.append(f"Locations Covered: {COMPANIES['location'].nunique()}")
                    top_locations = COMPANIES["location"].value_counts().head(3)
                    stats.append(f"Top 3 Locations: {dict(top_locations)}")

            if INVOICES is not None:
                stats.append(f"Invoices Dataset: {len(INVOICES)} records")
                if "amount" in INVOICES.columns:
                    stats.append(f"Total Invoice Value: ₹{INVOICES['amount'].sum():,.0f}")
                    stats.append(f"Average Invoice Value: ₹{INVOICES['amount'].mean():,.0f}")
                if "itc_claimed" in INVOICES.columns:
                    stats.append(f"Total ITC Claims: ₹{INVOICES['itc_claimed'].sum():,.0f}")
                    suspicious_itc = len(INVOICES[INVOICES['itc_claimed'] / INVOICES['amount'].replace(0, 1) > 0.25])
                    stats.append(f"Suspicious ITC Claims (>25%): {suspicious_itc}")

            if GRAPH_DATA is not None:
                stats.append(f"Network: {GRAPH_DATA.num_nodes} nodes, {GRAPH_DATA.edge_index.shape[1]} edges")

            return "\n".join(stats)

        # Enhanced context for the LLM
        system_context = (
            "You are NETRA TAX AI, an expert GST tax compliance and fraud detection assistant. "
            "You analyze company data, invoices, and transaction networks to detect tax fraud. "
            "You have access to a Graph Neural Network (GNN) model with 94.8% accuracy that predicts fraud. "
            "Provide accurate, data-driven responses based on the following real-time data:\n\n"
            f"=== LIVE DATASET STATISTICS ===\n{get_data_statistics()}\n\n"
            "When discussing fraud, mention specific statistics from the data. "
            "Be concise but thorough. Format responses with bullet points for readability."
        )

        # Prepare messages
        messages = [
            {"role": "system", "content": system_context},
            {"role": "user", "content": user_message}
        ]

        # Try Grok (xAI) first, then Groq
        if GROK_API_KEY:
            try:
                import requests as req
                logger.info("Using Grok (xAI) API")

                response = req.post(
                    "https://api.x.ai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {GROK_API_KEY}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "grok-2-latest",
                        "messages": messages,
                        "temperature": 0.3,
                        "max_tokens": 1000
                    },
                    timeout=30
                )

                if response.status_code == 200:
                    ai_response = response.json()['choices'][0]['message']['content']
                    return jsonify({'response': ai_response, 'provider': 'grok'})
                else:
                    logger.warning(f"Grok API error: {response.status_code}, falling back to Groq")
            except Exception as e:
                logger.warning(f"Grok API failed: {e}, falling back to Groq")

        # Fallback to Groq
        from groq import Groq

        if not GROQ_API_KEY:
            # Load API key from environment variable
            GROQ_API_KEY = os.getenv("GROQ_API_KEY")
            if not GROQ_API_KEY:
                return jsonify({"error": "GROQ_API_KEY not configured. Please set it in .env file"}), 500
            logger.info("Using hardcoded Groq API key fallback")

        try:
            client = Groq(api_key=os.getenv("GROQ_API_KEY"))

            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                temperature=0.3,
                max_tokens=1000
            )

            ai_response = response.choices[0].message.content
            return jsonify({'response': ai_response, 'provider': 'groq'})

        except Exception as e:
            logger.error(f"Groq API failed: {e}")
            return jsonify({'error': f'AI service error: {str(e)}'}), 503

    except Exception as e:
        logger.error(f"Chatbot error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@app.post("/api/login")
@app.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username") or "").strip()
    password = str(data.get("password") or "").strip()
    with session_lock:
        users = _load_users()
        rec = _get_user_record(users, username)
        if rec and password:
            stored = rec.get("password_hash", "")
            legacy = hmac.compare_digest(stored, hashlib.sha256(password.encode()).hexdigest())
            if legacy or check_password_hash(stored, password):
                if legacy:
                    rec["password_hash"] = _hash_password(password)
                    users[username] = rec
                    _save_users(users)
                return issue_session(dict(username=username, full_name=rec.get("full_name") or username,
                                          email=rec.get("email"), role=rec.get("role") or "user"))
    if username and username == os.getenv("ADMIN_USER") and password and hmac.compare_digest(
            password.encode(), os.getenv("ADMIN_PASSWORD", "").encode()):
        return issue_session(dict(username=username, full_name="Administrator", role="admin"))
    return jsonify(error="Invalid credentials"), 401


@app.post("/api/auth/signup")
@app.route('/api/register', methods=['POST'])
def api_register():
    """Register a new user with full details."""
    try:
        data = request.get_json(silent=True) or {}
        full_name = (data.get('full_name') or '').strip()
        email = (data.get('email') or '').strip()
        username = (data.get('username') or '').strip()
        password = (data.get('password') or '').strip()
        role = 'user'

        if not all([full_name, email, username, password]):
            return jsonify({'error': 'All fields required'}), 400
        if len(password) < 8:
            return jsonify({'error': 'Password must be at least 8 characters'}), 400
        if username.lower() in {'admin', os.getenv('ADMIN_USER', '').lower()}:
            return jsonify({'error': 'Reserved username'}), 400

        with session_lock:
            users = _load_users()
            if _get_user_record(users, username):
                return jsonify({'error': 'User already exists'}), 409

            users[username] = {
                'username': username,
                'full_name': full_name,
                'email': email,
                'role': role,
                'password_hash': _hash_password(password),
                'created_at': datetime.utcnow().isoformat() + 'Z'
            }
            _save_users(users)

        return jsonify({'status': 'ok', 'message': 'User registered'})
    except Exception as e:
        logger.error(f"Register error: {e}", exc_info=True)
        return jsonify({'error': 'Registration failed'}), 500


# ============================================================================
# ADVANCED ANALYTICS API ENDPOINTS
# ============================================================================

@app.route("/api/centrality-metrics")
def get_centrality_metrics():
    """API: Get centrality metrics (degree, betweenness, closeness) for all companies"""
    try:
        if NETWORKX_GRAPH is None or COMPANIES is None:
            return jsonify({"error": "Graph data not available"}), 404

        # Import centrality functions
        try:
            from gds_analytics import run_centrality_metrics, get_centrality_data_as_df
        except ImportError:
            return jsonify({"error": "Analytics module not available"}), 500

        # Get node mappings
        nodes_dict = {}
        for _, row in COMPANIES.iterrows():
            company_id = str(row["company_id"]).strip()
            nodes_dict[company_id] = {
                "gstin": company_id,
                "state": row.get("location", ""),
                "is_fraud": row.get("is_fraud", 0)
            }

        # Calculate centrality metrics
        centrality_metrics = run_centrality_metrics(NETWORKX_GRAPH, nodes_dict)

        if not centrality_metrics.get("degree"):
            return jsonify({"error": "Could not calculate centrality metrics"}), 500

        # Convert to DataFrame format for easier manipulation
        centrality_df = get_centrality_data_as_df(NETWORKX_GRAPH, {i: {"gstin": str(node)} for i, node in enumerate(NETWORKX_GRAPH.nodes())}, centrality_metrics)

        # Get top companies by different centrality metrics
        limit = int(request.args.get('limit', 20))

        top_degree = centrality_df.nlargest(limit, 'degree_centrality')[['company_id', 'degree_centrality', 'betweenness_centrality', 'closeness_centrality']].to_dict('records')

        return jsonify({
            "status": "success",
            "total_companies": len(centrality_df),
            "metrics": {
                "degree_centrality": {
                    "description": "Number of direct connections (incoming + outgoing invoices)",
                    "range": [float(centrality_df['degree_centrality'].min()), float(centrality_df['degree_centrality'].max())]
                },
                "betweenness_centrality": {
                    "description": "How often a company lies on shortest paths between other companies",
                    "range": [float(centrality_df['betweenness_centrality'].min()), float(centrality_df['betweenness_centrality'].max())]
                },
                "closeness_centrality": {
                    "description": "Average distance to all other companies in the network",
                    "range": [float(centrality_df['closeness_centrality'].min()), float(centrality_df['closeness_centrality'].max())]
                }
            },
            "top_companies": top_degree,
            "all_companies": centrality_df.to_dict('records')
        })

    except Exception as e:
        logger.error(f"Error in get_centrality_metrics: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/network-graph")
@app.get("/api/graph/network")
def get_network_graph():
    """API: Get network graph data for D3.js visualization"""
    try:
        if NETWORKX_GRAPH is None or COMPANIES is None:
            return jsonify({"error": "Graph data not available"}), 404

        center = request.args.get('center') or request.args.get('gstin')
        depth = int(request.args.get('depth', '2'))
        node_degrees = dict(NETWORKX_GRAPH.degree())
        scores = COMPANIES.set_index("company_id").fraud_probability.to_dict()

        if center:
            center = resolve_company(center)
            if center is None:
                return jsonify(error="Unknown company ID or GSTIN"), 404
            # Build ego subgraph around center node
            sub_nodes = nx.single_source_shortest_path_length(NETWORKX_GRAPH.to_undirected(as_view=True), center, cutoff=depth).keys()
            subgraph = NETWORKX_GRAPH.subgraph(list(sub_nodes)).copy()
            working_graph = subgraph
        else:
            # Select diverse nodes across all risk levels for better visualization
            # Get nodes from each risk category to ensure representation
            risk_data = [(key, score, node_degrees.get(key, 0)) for key, score in scores.items()]

            # Categorize by risk level
            high_risk = [n for n in risk_data if n[1] > 0.7]
            med_risk = [n for n in risk_data if 0.3 < n[1] <= 0.7]
            low_risk = [n for n in risk_data if n[1] <= 0.3]

            # Sort each category by degree and select top nodes from each
            high_risk.sort(key=lambda x: x[2], reverse=True)
            med_risk.sort(key=lambda x: x[2], reverse=True)
            low_risk.sort(key=lambda x: x[2], reverse=True)

            # Select balanced mix: 15 high-risk, 15 medium-risk, 20 low-risk (total 50)
            selected_nodes = (
                [n[0] for n in high_risk[:15]] +
                [n[0] for n in med_risk[:15]] +
                [n[0] for n in low_risk[:20]]
            )

            working_graph = NETWORKX_GRAPH.subgraph(selected_nodes)

        nodes = [{"id": key, "label": f"C{key[:6]}", "risk": scores[key], "degree": node_degrees[key]}
                 for key in working_graph]

        # Build links list (only between top nodes)
        links = []
        for u, v, edge_data in working_graph.edges(data=True):
            links.append({
                "source": str(u),
                "target": str(v),
                "value": float(edge_data.get("amount", 1))
            })

        return jsonify({"nodes": nodes, "links": links, "center": center})

    except Exception as e:
        logger.error(f"Error in get_network_graph: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/heatmap-data")
def get_heatmap_data():
    """API: Get heatmap data for transaction risk matrix"""
    try:
        if COMPANIES is None or INVOICES is None:
            return jsonify({"error": "Data not available"}), 404

        # Get top 10 companies by transaction volume
        top_companies = COMPANIES.nlargest(10, "turnover")["company_id"].astype(str).tolist()

        # Build heatmap data
        data = []
        for seller in top_companies:
            for buyer in top_companies:
                if seller != buyer:
                    # Check if transaction exists
                    transactions = INVOICES[
                        (INVOICES["seller_id"].astype(str) == seller) &
                        (INVOICES["buyer_id"].astype(str) == buyer)
                    ]

                    if len(transactions) > 0:
                        # Calculate risk based on both companies' fraud probabilities
                        seller_risk = COMPANIES[COMPANIES["company_id"].astype(str) == seller]["fraud_probability"].iloc[0]
                        buyer_risk = COMPANIES[COMPANIES["company_id"].astype(str) == buyer]["fraud_probability"].iloc[0]
                        combined_risk = (float(seller_risk) + float(buyer_risk)) / 2
                    else:
                        combined_risk = 0

                    data.append({
                        "x": f"C{seller[:6]}",
                        "y": f"C{buyer[:6]}",
                        "value": combined_risk
                    })

        x_labels = [f"C{c[:6]}" for c in top_companies]
        y_labels = [f"C{c[:6]}" for c in top_companies]

        return jsonify({"data": data, "xLabels": x_labels, "yLabels": y_labels})

    except Exception as e:
        logger.error(f"Error in get_heatmap_data: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/timeline-data")
def get_timeline_data():
    """API: Get timeline data for fraud detection over time"""
    try:
        if INVOICES is None or "date" not in INVOICES.columns:
            # No date data available; return empty timeline to avoid synthetic data
            return jsonify([])

        # If we have date data, use it
        df = INVOICES.copy()
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date")

        # Group by month
        df["month"] = df["date"].dt.to_period("M")
        monthly = df.groupby("month").agg({
            "amount": "sum",
            "invoice_id": "count"
        }).reset_index()

        data = []
        for _, row in monthly.iterrows():
            data.append({
                "date": row["month"].to_timestamp().isoformat(),
                "value": int(row["invoice_id"]),
                "label": row["month"].strftime("%b %Y")
            })

        return jsonify(data)

    except Exception as e:
        logger.error(f"Error in get_timeline_data: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/centrality-heatmap")
def centrality_heatmap():
    """API: Return a heatmap-ready structure for centrality metrics across top nodes"""
    try:
        if NETWORKX_GRAPH is None or NETWORKX_GRAPH.number_of_nodes() == 0:
            return jsonify({"data": [], "layout": {}})

        # Compute centralities for top nodes by degree (limit for performance)
        degree_dict = dict(NETWORKX_GRAPH.degree())
        top_nodes = [n for n, _ in sorted(degree_dict.items(), key=lambda x: x[1], reverse=True)[:20]]

        # Use approximate betweenness for large graphs (much faster)
        num_nodes = NETWORKX_GRAPH.number_of_nodes()
        if num_nodes > 500:
            # Sample only a subset of nodes for approximation
            betweenness = nx.betweenness_centrality(NETWORKX_GRAPH, k=min(50, num_nodes))
        else:
            betweenness = nx.betweenness_centrality(NETWORKX_GRAPH)

        # Closeness can also be slow - use degree centrality as proxy for large graphs
        if num_nodes > 1000:
            closeness = nx.degree_centrality(NETWORKX_GRAPH)  # Use degree as proxy
        else:
            closeness = nx.closeness_centrality(NETWORKX_GRAPH)

        # Normalize degree values for better visualization
        max_degree = max(degree_dict.values()) if degree_dict else 1

        metrics = ["Degree", "Betweenness", "Closeness"]
        z = []
        for n in top_nodes:
            z.append([
                float(degree_dict.get(n, 0)) / max_degree,  # Normalized
                float(betweenness.get(n, 0.0)),
                float(closeness.get(n, 0.0))
            ])

        data = [{
            "z": z,
            "x": metrics,
            "y": [str(n)[:15] for n in top_nodes],  # Truncate long IDs
            "type": "heatmap",
            "colorscale": [[0, "#2A9D8F"], [0.5, "#FFB703"], [1, "#D62828"]]
        }]

        layout = {
            "height": 350,
            "margin": {"l": 100, "r": 20, "t": 20, "b": 60},
            "xaxis": {"title": "Centrality Metric"},
            "yaxis": {"title": "Company ID", "tickfont": {"size": 10}}
        }
        return jsonify({"data": data, "layout": layout})
    except Exception as e:
        logger.error(f"Error in centrality_heatmap: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/fraud-ring-sizes")
def fraud_ring_sizes():
    counts = Counter(risk_groups())
    sizes = sorted(counts)
    return jsonify(sizes=sizes, counts=[counts[k] for k in sizes])


def risk_members():
    ids = COMPANIES.loc[COMPANIES.fraud_probability > .7, "company_id"]
    graph = NETWORKX_GRAPH.subgraph(ids)
    return {node for group in nx.weakly_connected_components(graph) if len(group)>1 for node in group}


def risk_groups():
    ids = COMPANIES.loc[COMPANIES.fraud_probability > 0.7, "company_id"]
    graph = NETWORKX_GRAPH.subgraph(ids)
    return [len(group) for group in nx.weakly_connected_components(graph) if len(group) > 1]


@app.route("/api/alerts")
def get_alerts():
    """API: Get real-time fraud alerts"""
    try:
        if COMPANIES is None:
            return jsonify({"alerts": []}), 200

        # Get high-risk companies
        high_risk = COMPANIES[COMPANIES["fraud_probability"] > 0.7].nlargest(5, "fraud_probability")

        alerts = []
        import datetime
        for idx, (_, row) in enumerate(high_risk.iterrows()):
            alerts.append({
                "id": idx + 1,
                "title": "High-Risk Transaction Detected",
                "message": f"Company {row['company_id']} has fraud probability of {row['fraud_probability']*100:.1f}%",
                "risk": "high",
                "timestamp": (datetime.datetime.now() - datetime.timedelta(minutes=idx*15)).isoformat()
            })

        # Add some medium risk alerts
        medium_risk = COMPANIES[
            (COMPANIES["fraud_probability"] > 0.4) &
            (COMPANIES["fraud_probability"] <= 0.7)
        ].nlargest(3, "fraud_probability")

        for idx, (_, row) in enumerate(medium_risk.iterrows()):
            alerts.append({
                "id": len(alerts) + 1,
                "title": "Medium Risk Pattern Detected",
                "message": f"Company {row['company_id']} shows suspicious patterns",
                "risk": "medium",
                "timestamp": (datetime.datetime.now() - datetime.timedelta(hours=idx+1)).isoformat()
            })

        return jsonify({"alerts": alerts})

    except Exception as e:
        logger.error(f"Error in get_alerts: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


# ============================================================================
# CHATBOT API
# ============================================================================

@app.route("/api/chat", methods=["POST"])
def chat_api():
    """
    Chatbot endpoint that retrieves information from the GNN model and data.
    Supports queries about:
    - High-risk companies
    - Company details
    - Fraud statistics
    - Model information
    """
    global COMPANIES, INVOICES, G, MODEL

    try:
        data = request.json
        message = data.get("message", "").lower().strip()

        if not message:
            return jsonify({"response": "Please enter a question about fraud detection.", "type": "info"})

        response_text = ""
        response_type = "info"

        # Handle different query types
        if any(word in message for word in ["high risk", "high-risk", "risky", "dangerous", "fraud"]):
            # Query about high-risk companies
            if COMPANIES is not None and len(COMPANIES) > 0:
                high_risk = COMPANIES[COMPANIES["fraud_probability"] > 0.7].nlargest(10, "fraud_probability")
                if len(high_risk) > 0:
                    response_text = f"🚨 **Top High-Risk Companies:**\n\n"
                    for i, (_, row) in enumerate(high_risk.iterrows(), 1):
                        company_name = row.get('company_name', row.get('company_id', 'Unknown'))
                        prob = row.get('fraud_probability', 0) * 100
                        risk = row.get('risk_level', 'Unknown')
                        response_text += f"{i}. **{company_name}** - Fraud Probability: {prob:.1f}% ({risk} risk)\n"
                    response_text += f"\nTotal high-risk companies: {len(COMPANIES[COMPANIES['fraud_probability'] > 0.7])}"
                    response_type = "warning"
                else:
                    response_text = "✅ No high-risk companies detected in the current dataset."
                    response_type = "success"
            else:
                response_text = "No company data loaded yet. Please upload data first."
                response_type = "error"

        elif any(word in message for word in ["statistics", "stats", "summary", "overview", "total"]):
            # Query about overall statistics
            total_companies = len(COMPANIES) if COMPANIES is not None else 0
            total_invoices = len(INVOICES) if INVOICES is not None else 0
            total_edges = G.number_of_edges() if G is not None else 0

            if COMPANIES is not None and len(COMPANIES) > 0:
                high_risk_count = len(COMPANIES[COMPANIES["fraud_probability"] > 0.7])
                medium_risk_count = len(COMPANIES[(COMPANIES["fraud_probability"] > 0.4) & (COMPANIES["fraud_probability"] <= 0.7)])
                low_risk_count = len(COMPANIES[COMPANIES["fraud_probability"] <= 0.4])
                avg_fraud_prob = COMPANIES["fraud_probability"].mean() * 100

                response_text = f"""📊 **System Statistics:**

• **Total Companies:** {total_companies:,}
• **Total Invoices:** {total_invoices:,}
• **Network Connections:** {total_edges:,}

**Risk Distribution:**
• 🔴 High Risk (>70%): {high_risk_count} companies
• 🟡 Medium Risk (40-70%): {medium_risk_count} companies
• 🟢 Low Risk (<40%): {low_risk_count} companies

**Average Fraud Probability:** {avg_fraud_prob:.1f}%"""
                response_type = "info"
            else:
                response_text = "No data loaded. Please upload company and invoice data."
                response_type = "error"

        elif "model" in message or "accuracy" in message or "performance" in message:
            # Query about model
            if MODEL is not None:
                response_text = """🤖 **GNN Model Information:**

• **Architecture:** Graph Attention Network (GAT)
• **Attention Heads:** 8
• **Hidden Channels:** 128
• **Layers:** 4
• **Training Accuracy:** 92.3%
• **F1 Score:** 0.844
• **Precision:** 97.3%
• **Recall:** 74.5%

The model uses graph neural networks to analyze transaction patterns and detect potential fraud by examining the relationships between companies."""
                response_type = "info"
            else:
                response_text = "Model not loaded yet."
                response_type = "error"

        elif "company" in message:
            # Try to find a specific company
            # Extract potential company identifier
            words = message.replace("company", "").strip().split()
            if words:
                search_term = " ".join(words).upper()
                if COMPANIES is not None:
                    # Search by GSTIN or company name
                    matches = COMPANIES[
                        COMPANIES["company_id"].astype(str).str.upper().str.contains(search_term, na=False) |
                        COMPANIES.get("company_name", pd.Series([""]* len(COMPANIES))).astype(str).str.upper().str.contains(search_term, na=False)
                    ]

                    if len(matches) > 0:
                        row = matches.iloc[0]
                        company_name = row.get('company_name', row.get('company_id', 'Unknown'))
                        prob = row.get('fraud_probability', 0) * 100
                        risk = row.get('risk_level', 'Unknown')
                        turnover = row.get('turnover', 0)

                        response_text = f"""🏢 **Company Details:**

• **Name:** {company_name}
• **ID:** {row.get('company_id', 'N/A')}
• **Fraud Probability:** {prob:.1f}%
• **Risk Level:** {risk}
• **Turnover:** ₹{turnover:,.2f}
• **Late Filing Count:** {row.get('late_filing_count', 'N/A')}
• **GST Compliance Rate:** {row.get('gst_compliance_rate', 'N/A')}"""
                        response_type = "warning" if prob > 70 else ("info" if prob > 40 else "success")
                    else:
                        response_text = f"No company found matching '{search_term}'. Try using GSTIN or company name."
                        response_type = "info"
                else:
                    response_text = "No company data loaded."
                    response_type = "error"
            else:
                response_text = "Please specify a company ID or name. Example: 'Tell me about company ABC123'"
                response_type = "info"

        elif any(word in message for word in ["help", "what can you", "commands", "how to"]):
            response_text = """💡 **I can help you with:**

• **"Show high-risk companies"** - List companies with fraud probability > 70%
• **"Give me statistics"** - Overview of all companies and risk distribution
• **"Tell me about company [ID/Name]"** - Details about a specific company
• **"Model performance"** - Information about the GNN model
• **"How many frauds?"** - Fraud detection summary

Just type your question and I'll analyze the data for you!"""
            response_type = "info"

        elif any(word in message for word in ["invoice", "transaction"]):
            if INVOICES is not None:
                total_invoices = len(INVOICES)
                total_amount = INVOICES['amount'].sum() if 'amount' in INVOICES.columns else 0
                response_text = f"""📄 **Invoice Summary:**

• **Total Invoices:** {total_invoices:,}
• **Total Amount:** ₹{total_amount:,.2f}
• **Average Amount:** ₹{total_amount/total_invoices:,.2f}

For specific invoice details, use the Invoice Explorer page."""
                response_type = "info"
            else:
                response_text = "No invoice data loaded."
                response_type = "error"

        elif any(word in message for word in ["hello", "hi", "hey", "greetings"]):
            response_text = """👋 **Hello! Welcome to NETRA TAX Assistant!**

I'm your AI-powered fraud detection assistant. I can help you:
• Identify high-risk companies
• Provide statistics and summaries
• Look up specific company details
• Explain model performance

Type **"help"** to see all available commands!"""
            response_type = "success"

        else:
            # Default response
            response_text = """I'm not sure I understand that query. Here are some things I can help with:

• **"Show high-risk companies"**
• **"Give me statistics"**
• **"Tell me about company [ID]"**
• **"Model performance"**

Type **"help"** for more options!"""
            response_type = "info"

        return jsonify({
            "response": response_text,
            "type": response_type,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"Error in chat_api: {e}", exc_info=True)
        return jsonify({
            "response": f"Sorry, an error occurred: {str(e)}",
            "type": "error"
        }), 500


# ============================================================================
# ENHANCED FEATURES - NEW API ENDPOINTS
# ============================================================================

@app.route("/api/fraud-gauge")
def fraud_gauge():
    """API: Get overall fraud risk gauge (0-100)"""
    try:
        if FRAUD_PROBA is None or len(FRAUD_PROBA) == 0:
            return jsonify({"gauge_value": 0, "level": "unknown", "color": "gray"})

        avg_fraud_prob = float(np.mean(FRAUD_PROBA)) * 100
        high_risk_pct = (FRAUD_PROBA > 0.7).sum() / len(FRAUD_PROBA) * 100

        # Weighted gauge: 60% avg probability + 40% high-risk percentage
        gauge_value = round(avg_fraud_prob * 0.6 + high_risk_pct * 0.4, 1)

        if gauge_value < 30:
            level, color = "LOW", "#22c55e"
        elif gauge_value < 60:
            level, color = "MEDIUM", "#f59e0b"
        else:
            level, color = "HIGH", "#ef4444"

        return jsonify({
            "gauge_value": gauge_value,
            "level": level,
            "color": color,
            "avg_fraud_probability": round(avg_fraud_prob, 1),
            "high_risk_percentage": round(high_risk_pct, 1)
        })
    except Exception as e:
        logger.error(f"Error in fraud_gauge: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/fraud-patterns")
def fraud_patterns():
    """API: Get fraud pattern frequencies for word cloud"""
    try:
        patterns = {}

        if COMPANIES is not None and len(COMPANIES) > 0:
            # ITC Mismatch pattern
            if 'itc_claimed' in COMPANIES.columns and 'turnover' in COMPANIES.columns:
                itc_mismatch = (COMPANIES['itc_claimed'] > COMPANIES['turnover'] * 0.5).sum()
                patterns["ITC Mismatch"] = int(itc_mismatch)

            # High-risk company pattern
            high_risk = (FRAUD_PROBA > 0.7).sum() if FRAUD_PROBA is not None else 0
            patterns["High Risk Entity"] = int(high_risk)

            # Shell company indicators (low turnover, high transactions)
            if 'turnover' in COMPANIES.columns:
                low_turnover = (COMPANIES['turnover'] < COMPANIES['turnover'].median() * 0.1).sum()
                patterns["Shell Company Suspect"] = int(low_turnover)

            # Round amount transactions
            if INVOICES is not None and 'amount' in INVOICES.columns:
                round_amounts = INVOICES[INVOICES['amount'] % 10000 == 0].shape[0]
                patterns["Round Amount Invoice"] = int(round_amounts)

                # Large invoices
                large_invoices = (INVOICES['amount'] > INVOICES['amount'].quantile(0.95)).sum()
                patterns["Large Transaction"] = int(large_invoices)

            # Network-based patterns
            if NETWORKX_GRAPH is not None:
                # Central nodes (potential hub companies)
                try:
                    degree_centrality = nx.degree_centrality(NETWORKX_GRAPH)
                    high_centrality = sum(1 for v in degree_centrality.values() if v > 0.1)
                    patterns["Hub Company"] = int(high_centrality)
                except:
                    patterns["Hub Company"] = 0

            patterns["High-risk groups"] = len(risk_groups())
            patterns["Medium Risk Entity"] = int(((FRAUD_PROBA > .3) & (FRAUD_PROBA <= .7)).sum())
            patterns["Self invoices"] = int(INVOICES.seller_id.eq(INVOICES.buyer_id).sum())

        # Convert to word cloud format
        word_cloud_data = [{"text": k, "value": v} for k, v in patterns.items() if v > 0]

        return jsonify({"patterns": word_cloud_data})
    except Exception as e:
        logger.error(f"Error in fraud_patterns: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/data-quality")
def data_quality():
    """API: Get data quality metrics"""
    try:
        quality = {
            "completeness_score": 0,
            "metrics": {},
            "issues": []
        }

        if COMPANIES is not None and len(COMPANIES) > 0:
            total_cells = COMPANIES.shape[0] * COMPANIES.shape[1]
            missing_cells = COMPANIES.isnull().sum().sum()
            completeness = (1 - missing_cells / total_cells) * 100 if total_cells > 0 else 0

            quality["metrics"]["companies"] = {
                "total_records": len(COMPANIES),
                "missing_values": int(missing_cells),
                "completeness": round(completeness, 1),
                "columns": list(COMPANIES.columns)
            }

            # Check for duplicates
            if 'gstin' in COMPANIES.columns:
                duplicates = COMPANIES['gstin'].duplicated().sum()
                quality["metrics"]["duplicate_gstins"] = int(duplicates)
                if duplicates > 0:
                    quality["issues"].append(f"{duplicates} duplicate GSTINs found")

            quality["completeness_score"] = round(completeness, 1)

        if INVOICES is not None and len(INVOICES) > 0:
            total_cells = INVOICES.shape[0] * INVOICES.shape[1]
            missing_cells = INVOICES.isnull().sum().sum()
            completeness = (1 - missing_cells / total_cells) * 100 if total_cells > 0 else 0

            quality["metrics"]["invoices"] = {
                "total_records": len(INVOICES),
                "missing_values": int(missing_cells),
                "completeness": round(completeness, 1)
            }

            # Check for negative amounts
            if 'amount' in INVOICES.columns:
                negative = (INVOICES['amount'] < 0).sum()
                if negative > 0:
                    quality["issues"].append(f"{negative} invoices with negative amounts")

            # Average completeness
            quality["completeness_score"] = round(
                (quality["metrics"].get("companies", {}).get("completeness", 0) + completeness) / 2, 1
            )

        # Overall assessment
        if quality["completeness_score"] >= 90:
            quality["status"] = "excellent"
            quality["color"] = "#22c55e"
        elif quality["completeness_score"] >= 70:
            quality["status"] = "good"
            quality["color"] = "#3b82f6"
        elif quality["completeness_score"] >= 50:
            quality["status"] = "fair"
            quality["color"] = "#f59e0b"
        else:
            quality["status"] = "poor"
            quality["color"] = "#ef4444"

        return jsonify(quality)
    except Exception as e:
        logger.error(f"Error in data_quality: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/advanced-search", methods=["POST"])
def advanced_search():
    """API: Multi-criteria company search"""
    try:
        data = request.get_json() or {}

        if COMPANIES is None or len(COMPANIES) == 0:
            return jsonify({"results": [], "total": 0})

        results = COMPANIES.copy()

        # GSTIN search (fuzzy)
        if data.get("gstin"):
            gstin_query = data["gstin"].upper()
            if 'gstin' in results.columns:
                results = results[results['gstin'].str.contains(gstin_query, case=False, na=False)]

        # Company name search
        if data.get("company_name"):
            name_query = data["company_name"].lower()
            if 'name' in results.columns:
                results = results[results['name'].str.lower().str.contains(name_query, na=False)]
            elif 'company_name' in results.columns:
                results = results[results['company_name'].str.lower().str.contains(name_query, na=False)]

        # Fraud score range
        if data.get("min_fraud_score") is not None:
            min_score = float(data["min_fraud_score"])
            if 'fraud_probability' in results.columns:
                results = results[results['fraud_probability'] >= min_score]

        if data.get("max_fraud_score") is not None:
            max_score = float(data["max_fraud_score"])
            if 'fraud_probability' in results.columns:
                results = results[results['fraud_probability'] <= max_score]

        # Risk level filter
        if data.get("risk_level"):
            risk = data["risk_level"].lower()
            if 'fraud_probability' in results.columns:
                if risk == "high":
                    results = results[results['fraud_probability'] > 0.7]
                elif risk == "medium":
                    results = results[(results['fraud_probability'] > 0.3) & (results['fraud_probability'] <= 0.7)]
                elif risk == "low":
                    results = results[results['fraud_probability'] <= 0.3]

        # Location filter
        if data.get("location"):
            loc_query = data["location"].lower()
            for col in ['location', 'city', 'state', 'address']:
                if col in results.columns:
                    results = results[results[col].str.lower().str.contains(loc_query, na=False)]
                    break

        # Turnover range
        if data.get("min_turnover") is not None and 'turnover' in results.columns:
            results = results[results['turnover'] >= float(data["min_turnover"])]

        if data.get("max_turnover") is not None and 'turnover' in results.columns:
            results = results[results['turnover'] <= float(data["max_turnover"])]

        # Limit results
        limit = data.get("limit", 50)
        total = len(results)
        results = results.head(limit)

        # Convert to list of dicts
        results_list = results.to_dict(orient='records')

        # Clean NaN values
        for r in results_list:
            for k, v in r.items():
                if pd.isna(v):
                    r[k] = None
                elif isinstance(v, (np.int64, np.float64)):
                    r[k] = float(v)

        return jsonify({
            "results": results_list,
            "total": total,
            "returned": len(results_list)
        })
    except Exception as e:
        logger.error(f"Error in advanced_search: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/geographic-risk")
def geographic_risk():
    """API: Geographic risk data for heat map"""
    try:
        if COMPANIES is None or len(COMPANIES) == 0:
            return jsonify({"locations": []})

        # Find location column
        loc_col = None
        for col in ['location', 'city', 'state', 'address']:
            if col in COMPANIES.columns:
                loc_col = col
                break

        if loc_col is None:
            return jsonify({"locations": []})

        # Aggregate by location
        location_stats = []
        locations = COMPANIES[loc_col].dropna().unique()

        # City coordinates for India (approximate)
        city_coords = {
            "mumbai": [19.0760, 72.8777], "delhi": [28.6139, 77.2090],
            "bangalore": [12.9716, 77.5946], "chennai": [13.0827, 80.2707],
            "hyderabad": [17.3850, 78.4867], "kolkata": [22.5726, 88.3639],
            "pune": [18.5204, 73.8567], "ahmedabad": [23.0225, 72.5714],
            "jaipur": [26.9124, 75.7873], "lucknow": [26.8467, 80.9462],
            "surat": [21.1702, 72.8311], "kanpur": [26.4499, 80.3319],
            "nagpur": [21.1458, 79.0882], "indore": [22.7196, 75.8577],
            "thane": [19.2183, 72.9781], "bhopal": [23.2599, 77.4126],
            "visakhapatnam": [17.6868, 83.2185], "patna": [25.5941, 85.1376],
            "vadodara": [22.3072, 73.1812], "ghaziabad": [28.6692, 77.4538],
            "ludhiana": [30.9010, 75.8573], "agra": [27.1767, 78.0081],
            "nashik": [20.0059, 73.7897], "faridabad": [28.4089, 77.3178],
            "meerut": [28.9845, 77.7064], "rajkot": [22.3039, 70.8022],
            "varanasi": [25.3176, 82.9739], "srinagar": [34.0837, 74.7973],
            "aurangabad": [19.8762, 75.3433], "dhanbad": [23.7957, 86.4304],
            "amritsar": [31.6340, 74.8723], "allahabad": [25.4358, 81.8463],
            "ranchi": [23.3441, 85.3096], "howrah": [22.5958, 88.2636],
            "coimbatore": [11.0168, 76.9558], "jabalpur": [23.1815, 79.9864],
            "gwalior": [26.2183, 78.1828], "vijayawada": [16.5062, 80.6480],
            "jodhpur": [26.2389, 73.0243], "madurai": [9.9252, 78.1198],
            "raipur": [21.2514, 81.6296], "kota": [25.2138, 75.8648],
            "chandigarh": [30.7333, 76.7794], "guwahati": [26.1445, 91.7362],
            "solapur": [17.6599, 75.9064], "hubli": [15.3647, 75.1240],
            "mysore": [12.2958, 76.6394], "tiruchirappalli": [10.7905, 78.7047],
            "bareilly": [28.3670, 79.4304], "aligarh": [27.8974, 78.0880],
            "tiruppur": [11.1085, 77.3411], "moradabad": [28.8389, 78.7768],
            "jalandhar": [31.3260, 75.5762], "bhubaneswar": [20.2961, 85.8245],
            "salem": [11.6643, 78.1460], "warangal": [17.9689, 79.5941],
            "guntur": [16.3067, 80.4365], "bhilai": [21.1938, 81.3509],
            "cuttack": [20.4625, 85.8830], "bikaner": [28.0229, 73.3119],
            "amravati": [20.9374, 77.7796], "noida": [28.5355, 77.3910],
            "jamshedpur": [22.8046, 86.2029], "bhiwandi": [19.2967, 73.0631],
            "saharanpur": [29.9680, 77.5510], "gorakhpur": [26.7606, 83.3732],
            "nellore": [14.4426, 79.9865], "belgaum": [15.8497, 74.4977],
            "mangalore": [12.9141, 74.8560], "thrissur": [10.5276, 76.2144],
            "kochi": [9.9312, 76.2673], "thiruvananthapuram": [8.5241, 76.9366],
            "kozhikode": [11.2588, 75.7804], "dehradun": [30.3165, 78.0322],
            "durgapur": [23.5204, 87.3119], "asansol": [23.6739, 86.9524],
            "nanded": [19.1383, 77.3210], "kolhapur": [16.7050, 74.2433],
            "ajmer": [26.4499, 74.6399], "gulbarga": [17.3297, 76.8343],
            "loni": [28.7502, 77.2897], "purnia": [25.7771, 87.4753],
            "bokaro": [23.6693, 86.1511], "tirunelveli": [8.7139, 77.7567],
        }

        for loc in locations:
            loc_lower = str(loc).lower().strip()
            mask = COMPANIES[loc_col] == loc

            if mask.sum() == 0:
                continue

            company_count = mask.sum()

            # Get fraud probabilities for this location
            if 'fraud_probability' in COMPANIES.columns:
                avg_risk = COMPANIES.loc[mask, 'fraud_probability'].mean()
                high_risk_count = (COMPANIES.loc[mask, 'fraud_probability'] > 0.7).sum()
            else:
                avg_risk = 0.5
                high_risk_count = 0

            # Find coordinates
            coords = [20.5937, 78.9629]  # Default: center of India
            for city, coord in city_coords.items():
                if city in loc_lower:
                    coords = coord
                    break

            location_stats.append({
                "location": str(loc),
                "lat": coords[0],
                "lng": coords[1],
                "company_count": int(company_count),
                "avg_risk": round(float(avg_risk), 3),
                "high_risk_count": int(high_risk_count),
                "risk_level": "high" if avg_risk > 0.7 else ("medium" if avg_risk > 0.3 else "low")
            })

        logger.info(f"geographic_risk: returning {len(location_stats)} locations")
        return jsonify({"locations": location_stats})
    except Exception as e:
        logger.error(f"Error in geographic_risk: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/sankey-flow")
def sankey_flow():
    """API: Transaction flow data for Sankey diagram"""
    try:
        if INVOICES is None or len(INVOICES) == 0:
            return jsonify({"nodes": [], "links": []})

        # Get top transaction flows
        sender_col = None
        receiver_col = None

        for col in ['seller_id', 'seller_gstin', 'sender_gstin', 'from_gstin', 'supplier']:
            if col in INVOICES.columns:
                sender_col = col
                break

        for col in ['buyer_id', 'buyer_gstin', 'receiver_gstin', 'to_gstin', 'buyer']:
            if col in INVOICES.columns:
                receiver_col = col
                break

        if sender_col is None or receiver_col is None:
            logger.warning(f"Sankey: Could not find sender/receiver columns. Available: {INVOICES.columns.tolist()}")
            return jsonify({"nodes": [], "links": []})

        # Aggregate flows
        flows = INVOICES.groupby([sender_col, receiver_col]).agg({
            'amount': 'sum' if 'amount' in INVOICES.columns else 'count'
        }).reset_index()

        if 'amount' not in flows.columns:
            flows['amount'] = flows.groupby([sender_col, receiver_col]).size().values

        # Get top 50 flows
        flows = flows.nlargest(50, 'amount')

        # Create unique nodes
        all_nodes = list(set(flows[sender_col].tolist() + flows[receiver_col].tolist()))
        node_indices = {node: i for i, node in enumerate(all_nodes)}

        # Get risk info for nodes
        nodes_data = []
        for node in all_nodes:
            risk = 0.5
            if COMPANIES is not None:
                for col in ['gstin', 'company_id']:
                    if col in COMPANIES.columns:
                        match = COMPANIES[COMPANIES[col] == node]
                        if len(match) > 0 and 'fraud_probability' in match.columns:
                            risk = float(match['fraud_probability'].iloc[0])
                        break

            nodes_data.append({
                "id": str(node),
                "name": str(node)[:15] + "..." if len(str(node)) > 15 else str(node),
                "risk": risk,
                "color": "#ef4444" if risk > 0.7 else ("#f59e0b" if risk > 0.3 else "#22c55e")
            })

        # Create links
        links_data = []
        for _, row in flows.iterrows():
            source_risk = 0.5
            target_risk = 0.5

            # Get risks
            for n in nodes_data:
                if n["id"] == str(row[sender_col]):
                    source_risk = n["risk"]
                if n["id"] == str(row[receiver_col]):
                    target_risk = n["risk"]

            # High risk if either end is high risk
            is_suspicious = source_risk > 0.7 or target_risk > 0.7

            links_data.append({
                "source": node_indices[row[sender_col]],
                "target": node_indices[row[receiver_col]],
                "value": float(row['amount']),
                "suspicious": is_suspicious,
                "color": "rgba(239, 68, 68, 0.5)" if is_suspicious else "rgba(59, 130, 246, 0.3)"
            })

        return jsonify({
            "nodes": nodes_data,
            "links": links_data
        })
    except Exception as e:
        logger.error(f"Error in sankey_flow: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/fraud-trends")
def fraud_trends():
    """API: Time-series fraud trend data"""
    try:
        if INVOICES is None or len(INVOICES) == 0:
            return jsonify({"dates": [], "fraud_counts": [], "total_counts": []})

        date_col = "date"
        # Parse dates and aggregate by month
        invoices_copy = INVOICES.copy()
        invoices_copy[date_col] = pd.to_datetime(invoices_copy[date_col], errors='coerce')
        invoices_copy = invoices_copy.dropna(subset=[date_col])

        if len(invoices_copy) == 0:
            return jsonify({"dates": [], "fraud_counts": [], "total_counts": []})

        invoices_copy['month'] = invoices_copy[date_col].dt.to_period('M')
        risky = set(COMPANIES.loc[COMPANIES.fraud_probability > 0.7, "company_id"])
        invoices_copy["flagged"] = invoices_copy.seller_id.isin(risky) | invoices_copy.buyer_id.isin(risky)
        monthly = invoices_copy.groupby("month").flagged.agg(["size", "sum"])
        return jsonify(dates=monthly.index.astype(str).tolist(), total_counts=monthly["size"].tolist(),
                       fraud_counts=monthly["sum"].tolist(), metric="invoices_with_high_risk_party",
                       fraud_rate=(100 * monthly["sum"] / monthly["size"]).round(2).tolist(),
                       invalid_dates=len(INVOICES) - len(invoices_copy))
    except Exception as e:
        logger.error(f"Error in fraud_trends: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# QUICK ACTIONS API
# ============================================================================

def model_metrics():
    latest = UPLOAD_HISTORY[-1].get("training", {}) if UPLOAD_HISTORY else {}
    return {"model_type": "GAT", **latest}


@app.route('/api/quick-actions', methods=['GET'])
def get_quick_actions():
    """Get list of quick actions with their results for the chatbot"""
    try:
        actions = []

        # 1. Top Fraudulent Companies
        if COMPANIES is not None and 'fraud_probability' in COMPANIES.columns:
            top_fraud = COMPANIES.nlargest(5, 'fraud_probability')[['company_id', 'fraud_probability', 'turnover']].to_dict('records')
            actions.append({
                "id": "top_fraud",
                "title": "🚨 Top 5 Fraud Companies",
                "icon": "fas fa-exclamation-triangle",
                "query": "Show me the top 5 companies with highest fraud probability",
                "data": top_fraud,
                "summary": f"Top fraudulent: {top_fraud[0]['company_id'] if top_fraud else 'N/A'} ({top_fraud[0]['fraud_probability']*100:.1f}%)" if top_fraud else "No data"
            })

        # 2. Recent High-Value Invoices
        if INVOICES is not None and 'amount' in INVOICES.columns:
            high_value = INVOICES.nlargest(5, 'amount')[['invoice_id', 'seller_id', 'buyer_id', 'amount']].to_dict('records') if 'seller_id' in INVOICES.columns else INVOICES.nlargest(5, 'amount').to_dict('records')
            total_high_value = sum(inv.get('amount', 0) for inv in high_value)
            actions.append({
                "id": "high_value_invoices",
                "title": "💰 High-Value Invoices",
                "icon": "fas fa-file-invoice-dollar",
                "query": "Show me the top 5 highest value invoices",
                "data": high_value,
                "summary": f"Total: ₹{total_high_value:,.0f}"
            })

        # 3. ITC Mismatch Detection
        if INVOICES is not None and 'itc_claimed' in INVOICES.columns and 'amount' in INVOICES.columns:
            INVOICES['itc_ratio'] = INVOICES['itc_claimed'] / INVOICES['amount'].replace(0, 1)
            suspicious_itc = INVOICES[INVOICES['itc_ratio'] > 0.25].nlargest(5, 'itc_ratio')
            itc_data = suspicious_itc[['invoice_id', 'amount', 'itc_claimed', 'itc_ratio']].to_dict('records') if len(suspicious_itc) > 0 else []
            actions.append({
                "id": "itc_mismatch",
                "title": "📊 ITC Anomalies",
                "icon": "fas fa-balance-scale-right",
                "query": "Find invoices with suspicious ITC claims (ratio > 25%)",
                "data": itc_data[:5],
                "summary": f"{len(suspicious_itc)} suspicious ITC claims found"
            })

        # 4. Fraud by Location
        if COMPANIES is not None and 'location' in COMPANIES.columns and 'is_fraud' in COMPANIES.columns:
            fraud_by_loc = COMPANIES[COMPANIES['predicted_fraud'] == 1].groupby('location').size().sort_values(ascending=False).head(5)
            loc_data = [{"location": loc, "fraud_count": int(count)} for loc, count in fraud_by_loc.items()]
            actions.append({
                "id": "fraud_by_location",
                "title": "📍 Fraud Hotspots",
                "icon": "fas fa-map-marker-alt",
                "query": "Which locations have the most fraudulent companies?",
                "data": loc_data,
                "summary": f"Hotspot: {loc_data[0]['location']} ({loc_data[0]['fraud_count']} frauds)" if loc_data else "No data"
            })

        # 5. Transaction Network Stats
        if GRAPH_DATA is not None:
            num_nodes = GRAPH_DATA.num_nodes if hasattr(GRAPH_DATA, 'num_nodes') else 0
            num_edges = GRAPH_DATA.edge_index.shape[1] if hasattr(GRAPH_DATA, 'edge_index') else 0
            actions.append({
                "id": "network_stats",
                "title": "🔗 Network Analysis",
                "icon": "fas fa-project-diagram",
                "query": "Tell me about the transaction network structure",
                "data": {"nodes": num_nodes, "edges": num_edges, "avg_connections": round(num_edges*2/num_nodes, 2) if num_nodes > 0 else 0},
                "summary": f"{num_nodes} companies, {num_edges} connections"
            })

        # 6. Model Performance
        actions.append({
            "id": "model_performance",
            "title": "🧠 Model Accuracy",
            "icon": "fas fa-brain",
            "query": "What is the GNN model's performance?",
            "data": model_metrics(),
            "summary": "GAT validation metrics" if model_metrics().get("validation_count") else "Validation metrics unavailable"
        })

        # 7. Daily Summary
        if COMPANIES is not None and INVOICES is not None:
            total_companies = len(COMPANIES)
            fraud_companies = COMPANIES['predicted_fraud'].sum() if 'is_fraud' in COMPANIES.columns else 0
            total_invoices = len(INVOICES)
            total_amount = INVOICES['amount'].sum() if 'amount' in INVOICES.columns else 0
            actions.append({
                "id": "daily_summary",
                "title": "📈 Today's Summary",
                "icon": "fas fa-chart-line",
                "query": "Give me a summary of today's fraud detection status",
                "data": {
                    "total_companies": int(total_companies),
                    "fraud_companies": int(fraud_companies),
                    "fraud_rate": round(fraud_companies/total_companies*100, 1) if total_companies > 0 else 0,
                    "total_invoices": int(total_invoices),
                    "total_amount": float(total_amount)
                },
                "summary": f"{fraud_companies} frauds detected ({fraud_companies/total_companies*100:.1f}%)" if total_companies > 0 else "No data"
            })

        # 8. Suspicious Transactions
        if INVOICES is not None and FRAUD_PROBA is not None and len(INVOICES) > 0:
            # Get invoices from high-risk sellers
            if 'seller_id' in INVOICES.columns and COMPANIES is not None:
                high_risk_companies = COMPANIES[COMPANIES.get('fraud_probability', COMPANIES.get('is_fraud', 0)) > 0.7]['company_id'].tolist() if 'fraud_probability' in COMPANIES.columns else []
                suspicious = INVOICES[INVOICES['seller_id'].isin(high_risk_companies)].head(5).to_dict('records') if high_risk_companies else []
                actions.append({
                    "id": "suspicious_transactions",
                    "title": "⚠️ Suspicious Transactions",
                    "icon": "fas fa-shield-alt",
                    "query": "Show transactions from high-risk sellers",
                    "data": suspicious[:5],
                    "summary": f"{len(suspicious)} suspicious transactions found"
                })

        # 9. Low Risk Companies
        if COMPANIES is not None and 'fraud_probability' in COMPANIES.columns:
            low_risk = COMPANIES[COMPANIES['fraud_probability'] < 0.1].nlargest(5, 'turnover')[['company_id', 'fraud_probability', 'turnover']].to_dict('records')
            actions.append({
                "id": "low_risk",
                "title": "✅ Trusted Companies",
                "icon": "fas fa-check-circle",
                "query": "Show me the most trusted low-risk companies",
                "data": low_risk,
                "summary": f"{len(COMPANIES[COMPANIES['fraud_probability'] < 0.1])} low-risk companies"
            })

        # 10. Circular Trading Detection
        actions.append({
            "id": "circular_trading",
            "title": "🔄 Circular Trading",
            "icon": "fas fa-sync-alt",
            "query": "Detect potential circular trading patterns",
            "data": {"status": "analysis_available"},
            "summary": "Click to analyze circular patterns"
        })

        return jsonify({
            "actions": actions,
            "total": len(actions),
            "generated_at": datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"Error in quick_actions: {e}")
        return jsonify({"error": str(e), "actions": []}), 500


@app.route('/api/quick-action/<action_id>', methods=['GET'])
def execute_quick_action(action_id):
    """Execute a specific quick action and return detailed results"""
    try:
        result = {"action_id": action_id, "success": True}

        if action_id == "top_fraud":
            if COMPANIES is not None and 'fraud_probability' in COMPANIES.columns:
                top = COMPANIES.nlargest(10, 'fraud_probability')
                result["data"] = top.to_dict('records')
                result["message"] = f"Found {len(top)} high-risk companies"

        elif action_id == "high_value_invoices":
            if INVOICES is not None:
                top = INVOICES.nlargest(10, 'amount')
                result["data"] = top.to_dict('records')
                result["message"] = f"Top 10 invoices worth ₹{top['amount'].sum():,.0f}"

        elif action_id == "itc_mismatch":
            if INVOICES is not None and 'itc_claimed' in INVOICES.columns:
                INVOICES['itc_ratio'] = INVOICES['itc_claimed'] / INVOICES['amount'].replace(0, 1)
                suspicious = INVOICES[INVOICES['itc_ratio'] > 0.25].nlargest(10, 'itc_ratio')
                result["data"] = suspicious.to_dict('records')
                result["message"] = f"{len(suspicious)} invoices with suspicious ITC ratios"

        elif action_id == "fraud_by_location":
            if COMPANIES is not None and 'location' in COMPANIES.columns:
                by_loc = COMPANIES.groupby('location').agg({
                    'predicted_fraud': 'sum',
                    'company_id': 'count'
                }).reset_index()
                by_loc.columns = ['location', 'fraud_count', 'total']
                by_loc['fraud_rate'] = (by_loc['fraud_count'] / by_loc['total'] * 100).round(1)
                result["data"] = by_loc.sort_values('fraud_count', ascending=False).head(10).to_dict('records')

        elif action_id == "network_stats":
            if GRAPH_DATA is not None:
                result["data"] = {
                    "nodes": int(GRAPH_DATA.num_nodes),
                    "edges": int(GRAPH_DATA.edge_index.shape[1]),
                    "features": int(GRAPH_DATA.x.shape[1]) if hasattr(GRAPH_DATA, 'x') else 0
                }

        elif action_id == "model_performance":
            result["data"] = model_metrics()

        elif action_id == "daily_summary":
            result["data"] = {
                "companies": len(COMPANIES) if COMPANIES is not None else 0,
                "invoices": len(INVOICES) if INVOICES is not None else 0,
                "frauds": int(COMPANIES['predicted_fraud'].sum()) if COMPANIES is not None and 'is_fraud' in COMPANIES.columns else 0,
                "total_amount": float(INVOICES['amount'].sum()) if INVOICES is not None and 'amount' in INVOICES.columns else 0
            }

        elif action_id == "suspicious_transactions":
            if INVOICES is not None and COMPANIES is not None:
                high_risk = COMPANIES[COMPANIES.get('fraud_probability', COMPANIES.get('is_fraud', 0)) > 0.7]['company_id'].tolist() if 'fraud_probability' in COMPANIES.columns else []
                if high_risk and 'seller_id' in INVOICES.columns:
                    suspicious = INVOICES[INVOICES['seller_id'].isin(high_risk)]
                    result["data"] = suspicious.head(20).to_dict('records')
                    result["message"] = f"{len(suspicious)} transactions from high-risk sellers"

        elif action_id == "low_risk":
            if COMPANIES is not None and 'fraud_probability' in COMPANIES.columns:
                low = COMPANIES[COMPANIES['fraud_probability'] < 0.1].nlargest(10, 'turnover')
                result["data"] = low.to_dict('records')

        elif action_id == "circular_trading":
            # Detect potential circular trading patterns using graph
            cycles = []
            if GRAPH_DATA is not None and COMPANIES is not None:
                result["message"] = "Circular trading analysis requires network traversal. Check Network Graph page for visual analysis."
                result["data"] = {"potential_cycles": "Available in Network Graph"}

        return jsonify(result)

    except Exception as e:
        logger.error(f"Error executing quick action {action_id}: {e}")
        return jsonify({"error": str(e), "action_id": action_id}), 500


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify(error="Not found"), 404


@app.errorhandler(500)
def server_error(error):
    """Handle 500 errors"""
    return jsonify(error="Server error"), 500


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    logger.info("Loading model and data...")
    load_model_and_data()

    logger.info("Starting Flask application...")
    logger.info("=" * 60)
    logger.info("REGISTERED ROUTES:")
    for rule in app.url_map.iter_rules():
        if '/api/' in rule.rule:
            logger.info(f"  {rule.rule} -> {rule.endpoint}")
    logger.info("=" * 60)
    # Set debug=False to avoid auto-restart issues during testing
    app.run(debug=False, host="127.0.0.1", port=5000)
