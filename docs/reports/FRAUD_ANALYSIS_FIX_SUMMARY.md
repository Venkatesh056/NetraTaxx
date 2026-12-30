# Fraud Analysis Page - Fixes Applied

## Summary
Fixed the NETRA_TAX fraud analysis page to correctly fetch fraud probability data from the GNN model backend and ensure all filters work properly.

## Issues Fixed

### 1. **Backend Connection**
- **Problem**: Frontend was trying to connect to relative URLs instead of the Flask backend
- **Solution**: Updated all API calls to use `http://127.0.0.1:5000` as the base URL
- **Files Modified**: `NETRA_TAX/frontend/js/fraud-analysis.js`

### 2. **Fraud Probability Data**
- **Problem**: Fraud probability wasn't being fetched correctly from the model
- **Solution**: Backend already provides correct fraud probability from GNN model predictions in `/api/companies` endpoint
- **Data Flow**:
  - Model predictions are stored in `FRAUD_PROBA` array
  - Companies DataFrame gets `fraud_probability` column from model
  - API endpoint returns this data with proper formatting

### 3. **Location Filter**
- **Problem**: Locations weren't being populated correctly
- **Solution**: 
  - Backend `/api/locations` endpoint returns unique locations from companies data
  - Frontend filters out "Unknown", "nan", null values
  - Locations are properly sorted and displayed in dropdown

### 4. **Risk Threshold Filter**
- **Problem**: Risk threshold slider wasn't filtering companies correctly
- **Solution**: 
  - Frontend applies client-side filtering based on `fraud_probability` field
  - Companies with fraud_probability < threshold are filtered out
  - Statistics are recalculated based on filtered data

### 5. **Company Search**
- **Problem**: Search by company ID wasn't working
- **Solution**: 
  - Frontend filters companies by company_id using case-insensitive string matching
  - Search triggers on Enter key or Apply Filters button

### 6. **Modal Display**
- **Problem**: Company detail modal wasn't styled properly
- **Solution**: 
  - Added comprehensive modal CSS styling
  - Improved data display with proper formatting
  - Added handling for missing/null data fields

## Backend API Endpoints Used

### 1. `/api/status`
- Returns backend readiness status
- Checks if model, graph, and data are loaded

### 2. `/api/locations`
- Returns array of unique company locations
- Filters out null/unknown values

### 3. `/api/companies?risk_threshold=X`
- Returns array of companies with fraud predictions
- Each company includes:
  - `company_id`: Unique identifier
  - `location`: Company location
  - `turnover`: Company turnover amount
  - `fraud_probability`: GNN model prediction (0-1)
  - `risk_level`: HIGH/MEDIUM/LOW based on probability
  - `predicted_fraud`: Binary fraud flag (0/1)
  - `sent_invoice_count`: Number of invoices sent
  - `received_invoice_count`: Number of invoices received
  - `total_sent_amount`: Total amount sent
  - `total_received_amount`: Total amount received

### 4. `/api/company/<company_id>`
- Returns detailed information for a specific company
- Includes all fields plus:
  - `outgoing_invoices`: Count of outgoing transactions
  - `incoming_invoices`: Count of incoming transactions

## How Fraud Probability Works

1. **Model Training**: GNN model is trained on company graph data with features like:
   - Turnover
   - Invoice counts (sent/received)
   - Transaction amounts
   - Network metrics (unique buyers/sellers)
   - Circular trading scores
   - GST compliance rates

2. **Prediction**: Model outputs probability for each company node
   - Softmax output gives probability distribution [normal, fraud]
   - Fraud probability = probability of fraud class
   - Values range from 0 (definitely normal) to 1 (definitely fraud)

3. **Risk Levels**:
   - HIGH: fraud_probability > 0.7
   - MEDIUM: 0.3 < fraud_probability ≤ 0.7
   - LOW: fraud_probability ≤ 0.3

## Filter Functionality

### Risk Threshold Slider
- Range: 0.0 to 1.0
- Default: 0.5
- Filters companies where `fraud_probability >= threshold`
- Updates statistics dynamically

### Location Filter
- Dropdown populated from unique locations in data
- "All Locations" shows all companies
- Selecting a location filters to only that location

### Company ID Search
- Text input for searching by company ID
- Case-insensitive partial matching
- Works with other filters (AND logic)

### Apply Filters Button
- Applies all active filters simultaneously
- Updates table and statistics
- Maintains filter state

### Reset Filters Button
- Resets all filters to defaults
- Shows all companies
- Recalculates statistics for full dataset

## Testing

### Test File Created
`NETRA_TAX/test_backend_connection.html` - Interactive test page to verify:
1. Backend status
2. Locations endpoint
3. Companies list endpoint
4. Company detail endpoint

### How to Test
1. Start Flask backend: `python tax-fraud-gnn/app.py`
2. Open `NETRA_TAX/test_backend_connection.html` in browser
3. Click test buttons to verify each endpoint
4. Open `NETRA_TAX/frontend/fraud-analysis.html` to test full page

## Files Modified

1. **NETRA_TAX/frontend/js/fraud-analysis.js**
   - Added API_BASE_URL constant
   - Updated all fetch calls to use full URL
   - Improved location filtering
   - Enhanced data display with null handling
   - Fixed modal display logic

2. **NETRA_TAX/frontend/fraud-analysis.html**
   - Added comprehensive modal styling
   - Improved responsive design
   - Enhanced visual hierarchy

## Files Created

1. **NETRA_TAX/test_backend_connection.html**
   - Interactive testing tool for API endpoints
   - Helps debug connection issues

2. **NETRA_TAX/FRAUD_ANALYSIS_FIX_SUMMARY.md**
   - This documentation file

## Next Steps

1. **Start Backend**: Run `python tax-fraud-gnn/app.py` to start Flask server on port 5000
2. **Verify Data**: Check that model and graph data are loaded successfully
3. **Test Page**: Open fraud-analysis.html and verify all features work
4. **Check Filters**: Test each filter individually and in combination
5. **Verify Modal**: Click "View" button to test company detail modal

## Important Notes

- Backend must be running on port 5000 for frontend to connect
- CORS is enabled in Flask app to allow cross-origin requests
- All fraud probabilities come directly from GNN model predictions
- Location data is cleaned to remove null/unknown values
- Statistics are calculated client-side from filtered data
- Modal uses proper event handling to prevent conflicts

## Troubleshooting

### Backend Not Connecting
- Check Flask app is running: `python tax-fraud-gnn/app.py`
- Verify port 5000 is not blocked by firewall
- Check browser console for CORS errors

### No Data Showing
- Verify backend status at http://127.0.0.1:5000/api/status
- Check that model and data files exist
- Look for errors in Flask console

### Filters Not Working
- Check browser console for JavaScript errors
- Verify data structure matches expected format
- Test with backend test page first

### Modal Not Opening
- Check for JavaScript errors in console
- Verify company_id exists in dataset
- Test API endpoint directly in browser
