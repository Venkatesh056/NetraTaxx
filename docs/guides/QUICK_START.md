# Quick Start Guide - NETRA TAX Fraud Analysis

## Prerequisites
- Python 3.8+ installed
- Flask backend dependencies installed
- GNN model trained and saved

## Step 1: Start the Backend

Open a terminal and run:

```bash
cd tax-fraud-gnn
python app.py
```

You should see:
```
* Running on http://0.0.0.0:5000
Model and data loaded successfully!
```

## Step 2: Verify Backend is Ready

Open your browser and go to:
```
http://127.0.0.1:5000/api/status
```

You should see JSON response with `"ready": true`

## Step 3: Test API Endpoints

Open the test page:
```
NETRA_TAX/test_backend_connection.html
```

Click each test button to verify:
- ✅ Backend Status
- ✅ Locations
- ✅ Companies List
- ✅ Company Detail

## Step 4: Open Fraud Analysis Page

Open in your browser:
```
NETRA_TAX/frontend/fraud-analysis.html
```

## Features to Test

### 1. View All Companies
- Page loads with all companies displayed
- Statistics show total counts by risk level
- Table shows company details with fraud probability

### 2. Risk Threshold Filter
- Move slider to adjust threshold (0.0 - 1.0)
- Click "Apply Filters"
- Only companies above threshold are shown
- Statistics update automatically

### 3. Location Filter
- Select a location from dropdown
- Click "Apply Filters"
- Only companies in that location are shown

### 4. Company Search
- Enter company ID in search box
- Press Enter or click "Apply Filters"
- Matching companies are displayed

### 5. Combined Filters
- Set risk threshold to 0.6
- Select a location
- Enter partial company ID
- Click "Apply Filters"
- All filters apply together (AND logic)

### 6. Company Details
- Click "View" button on any company row
- Modal opens with detailed information
- Shows fraud probability, risk level, transactions
- Click X or outside modal to close

### 7. Reset Filters
- Click "Reset" button
- All filters return to defaults
- All companies are shown again

## Expected Data

### Company Record
```json
{
  "company_id": "GST000123",
  "location": "Mumbai",
  "turnover": 5000000.50,
  "fraud_probability": 0.75,
  "risk_level": "HIGH",
  "predicted_fraud": 1,
  "sent_invoice_count": 45,
  "received_invoice_count": 32,
  "total_sent_amount": 2500000.00,
  "total_received_amount": 2500000.50
}
```

### Risk Levels
- **HIGH**: fraud_probability > 0.7 (Red badge)
- **MEDIUM**: 0.3 < fraud_probability ≤ 0.7 (Orange badge)
- **LOW**: fraud_probability ≤ 0.3 (Green badge)

## Troubleshooting

### Problem: "Error loading data"
**Solution**: 
1. Check Flask backend is running
2. Verify http://127.0.0.1:5000/api/status returns ready=true
3. Check browser console for errors

### Problem: "No locations in dropdown"
**Solution**:
1. Verify backend has location data
2. Check http://127.0.0.1:5000/api/locations
3. Ensure companies have location field

### Problem: "Fraud probability shows N/A"
**Solution**:
1. Verify model is loaded in backend
2. Check FRAUD_PROBA array is populated
3. Ensure model predictions are being calculated

### Problem: "Filters not working"
**Solution**:
1. Check browser console for JavaScript errors
2. Verify data structure matches expected format
3. Try resetting filters first

### Problem: "Modal not opening"
**Solution**:
1. Check company_id exists in dataset
2. Verify API endpoint: http://127.0.0.1:5000/api/company/{id}
3. Check browser console for errors

## Architecture

```
┌─────────────────────────────────────────┐
│  NETRA_TAX Frontend (HTML/JS)           │
│  - fraud-analysis.html                  │
│  - fraud-analysis.js                    │
└──────────────┬──────────────────────────┘
               │ HTTP Requests
               │ (port 5000)
               ▼
┌─────────────────────────────────────────┐
│  Flask Backend (tax-fraud-gnn/app.py)   │
│  - /api/status                          │
│  - /api/locations                       │
│  - /api/companies                       │
│  - /api/company/{id}                    │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│  GNN Model & Data                       │
│  - MODEL: Trained GNN                   │
│  - GRAPH_DATA: PyTorch Geometric graph  │
│  - COMPANIES: Pandas DataFrame          │
│  - FRAUD_PROBA: Model predictions       │
└─────────────────────────────────────────┘
```

## Data Flow

1. **Page Load**:
   - Frontend loads fraud-analysis.html
   - JavaScript initializes and waits for backend
   - Fetches locations from /api/locations
   - Fetches all companies from /api/companies?risk_threshold=0

2. **Filter Application**:
   - User adjusts filters (threshold, location, search)
   - Clicks "Apply Filters"
   - Frontend filters data client-side
   - Updates table and statistics

3. **Company Detail**:
   - User clicks "View" button
   - Frontend fetches /api/company/{id}
   - Modal displays detailed information

4. **Model Predictions**:
   - Backend loads trained GNN model
   - Model predicts fraud probability for each company
   - Predictions stored in FRAUD_PROBA array
   - API returns predictions with company data

## Performance Tips

- Backend caches model predictions in memory
- Frontend filters data client-side for speed
- Use risk threshold to reduce data volume
- Location filter helps narrow results
- Search is case-insensitive for flexibility

## Security Notes

- CORS is enabled for development
- No authentication required (demo mode)
- All data is read-only
- No sensitive data should be exposed

## Next Steps

1. Add authentication for production
2. Implement pagination for large datasets
3. Add export functionality (CSV/PDF)
4. Create fraud trend charts
5. Add network visualization
6. Implement real-time updates

## Support

For issues or questions:
1. Check browser console for errors
2. Check Flask console for backend errors
3. Verify all dependencies are installed
4. Ensure model and data files exist
5. Test with backend test page first
