# Graph Visualization Guide for NETRA TAX

## ✅ Your Question Answered

**"Can I see the newly trained model graph in the graph database after incremental learning?"**

**YES! You have TWO ways to visualize it:**

---

## 📊 Option 1: D3.js Dashboard (READY NOW - No Setup Needed) ✅

### **URL:** 
```
http://localhost:5000/graph-visualizer
```

### **Features:**
✅ **Automatically shows retrained model graph**  
✅ **Real-time refresh** - updates after each data upload  
✅ **Complete accumulated data** - displays ALL companies and invoices from all uploads  
✅ **Risk-based coloring** - node colors based on fraud probability from latest model  
✅ **Interactive** - search, zoom, pan, inspect relationships  
✅ **Works immediately** - no additional setup required  

### **What Happens After Upload:**
1. User uploads companies.csv + invoices.csv
2. Backend `process_dual_file_upload()` runs:
   - Merges companies (dedup)
   - Appends invoices
   - **Rebuilds NETWORKX_GRAPH** with all accumulated data
   - **Retrains model** on complete dataset (500 epochs)
   - **Updates fraud scores** (FRAUD_PROBA array)
   - **Saves to disk** (accumulated_graph.pt, fraud_detector.pt)
3. Frontend `/api/network-graph` endpoint returns:
   - All nodes (companies) with updated fraud probability
   - All edges (invoice relationships)
   - Risk levels (Low/Medium/High/Critical)
4. **D3.js visualization automatically re-renders** with new data

### **How It Works (Technical):**

```
File Upload → process_dual_file_upload() → rebuild_full_graph() → retrain_full_model()
                                                    ↓
                            NETWORKX_GRAPH (updated in memory)
                                    ↓
                        /api/network-graph endpoint
                                    ↓
                    graph-visualizer.html fetches data
                                    ↓
                        D3.js renders with new graph
```

### **Refresh Behavior:**
- **Automatic (on page load):** When you open the page, it fetches the latest graph
- **Manual refresh:** Press F5 or click refresh button to see latest data
- **Persistence:** Data persists across server restarts (saved to disk)

---

## 🗄️ Option 2: Neo4j Graph Database (Optional - Advanced) 🟡

### **Setup (Choose One Method):**

#### **Method A: Neo4j Desktop (Recommended)**
```
1. Download: https://neo4j.com/download/
2. Install Neo4j Desktop
3. Create Local DBMS:
   - Name: "netra_tax"
   - Password: neo4j (or your choice)
   - Version: 4.4 or later
4. Start the database
5. Note the Bolt port (usually 7687)
6. Update config if port differs
```

#### **Method B: Docker (Alternative)**
```powershell
docker run -it --rm `
  -p 7474:7474 -p 7687:7687 `
  -e NEO4J_AUTH=neo4j/password `
  neo4j:latest
```

#### **Method C: Neo4j Cloud (Enterprise)**
```
1. Sign up: https://neo4j.com/cloud/
2. Create managed instance
3. Update connection URI in code
```

### **Configuration:**
Edit [gds_analytics.py](gds_analytics.py#L87-L92):
```python
NEO4J_URI = os.environ.get("NEO4J_URI", "neo4j://127.0.0.1:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "your_password")
```

Or set environment variables:
```powershell
$env:NEO4J_URI = "neo4j://127.0.0.1:7687"
$env:NEO4J_USER = "neo4j"
$env:NEO4J_PASSWORD = "your_password"
```

### **Load Graph to Neo4j:**
```powershell
cd "C:\OG TAX\GNN_DONE"
C:\python312\python.exe tax-fraud-gnn\gds_analytics.py
```

### **Features (When Running):**
✅ Persistent graph database storage  
✅ Advanced graph queries (Cypher)  
✅ Community detection  
✅ Pagerank analysis  
✅ Centrality measures  
✅ Multi-node pattern matching  

### **Access Neo4j Browser:**
```
http://localhost:7474/
Username: neo4j
Password: (your set password)
```

---

## 🔄 Complete Workflow: From Upload to Visualization

### **Step 1: Upload Data**
```
Navigate: http://localhost:5000/upload
Upload: companies.csv + invoices.csv
```

### **Step 2: Backend Processing (Automatic)**
```
✓ Merge companies (deduplicate by GSTIN)
✓ Append invoices to existing dataset
✓ Rebuild NetworkX graph (NETWORKX_GRAPH)
✓ Retrain GNN model (500 epochs)
✓ Update fraud scores (FRAUD_PROBA)
✓ Save to disk (accumulated_graph.pt, fraud_detector.pt)
```

### **Step 3: View Results**

**Option A - D3.js Dashboard (No Setup):**
```
http://localhost:5000/graph-visualizer
→ See complete retrained model graph
→ Node colors = fraud probability
→ Node size = invoice count
→ Edges = invoice relationships
```

**Option B - Neo4j (If configured):**
```
Neo4j Browser: http://localhost:7474/
→ Advanced graph analysis
→ Cypher queries
→ Community detection
→ Pattern matching
```

---

## 📈 What Gets Updated After Each Upload

| Component | Updates | Persistence |
|-----------|---------|-------------|
| **COMPANIES** | Merged (dedup) | accumulated_companies.pkl |
| **INVOICES** | Appended | accumulated_invoices.pkl |
| **NETWORKX_GRAPH** | Rebuilt | accumulated_graph.pt |
| **GNN Model** | Retrained | fraud_detector.pt |
| **FRAUD_PROBA** | Recalculated | Saved with model |
| **Graph Visualization** | Refreshes | Real-time via /api/network-graph |

---

## 🎯 Key Points

✅ **YES, it's possible** - Both D3.js and Neo4j can show the newly trained model graph

✅ **D3.js works immediately** - No setup required, automatic refresh

✅ **Neo4j is optional** - For advanced graph analysis and persistence

✅ **Graph refreshes after each upload** - Data accumulates, model retrains, visualization updates

✅ **Complete data is shown** - Not just new data, but all accumulated data from all uploads

✅ **Fraud scores update** - Node colors reflect latest model predictions

✅ **Persists across restarts** - Graph saved to disk (accumulated_graph.pt)

---

## 🚀 Next Steps

### **Immediate (No Setup):**
1. Go to `http://localhost:5000/graph-visualizer`
2. Upload data via `http://localhost:5000/upload`
3. Watch the graph refresh with newly trained model data

### **Optional (Advanced):**
1. Install Neo4j Desktop
2. Start Neo4j instance
3. Run `python gds_analytics.py` to load data
4. Access Neo4j Browser for advanced analysis

---

## 📝 Troubleshooting

### **Graph not updating after upload?**
```
1. Check browser network tab (DevTools) for /api/network-graph call
2. Refresh page (F5)
3. Check backend logs for errors
4. Clear browser cache
```

### **Neo4j connection error?**
```
1. Verify Neo4j is running (Neo4j Desktop or Docker)
2. Check URI matches actual port (usually 7687)
3. Verify username/password correct
4. Try: neo4j://localhost:7687 (instead of 127.0.0.1)
```

### **Fraud scores not updating?**
```
1. Verify model retraining completed (check logs)
2. Confirm upload included both companies.csv and invoices.csv
3. Check FRAUD_PROBA array updated (print in logs)
4. Refresh page to see new scores
```

---

## 📊 Summary

| Aspect | D3.js | Neo4j |
|--------|-------|-------|
| **Setup** | None | Required |
| **Real-time** | Yes | Optional |
| **Shows Retrained Model** | ✅ Yes | ✅ Yes |
| **Updates After Upload** | ✅ Yes | Requires reload |
| **Visualization** | Good | Excellent |
| **Analysis** | Basic | Advanced |
| **Ready to Use** | ✅ Now | Setup first |

**Recommendation:** Start with D3.js (already working!), then optionally add Neo4j for advanced analysis.
