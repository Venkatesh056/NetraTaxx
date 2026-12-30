# Company Fraud Analysis - Location & Risk Threshold Complete Fix

## Issues Identified & Fixed

### Issue 1: Location Not Showing
**Root Cause**: The location data was in the COMPANIES dataframe but wasn't being properly populated or returned.

**Fixes Applied**:
1. **Backend - `/api/companies` endpoint** (app.py):
   - Added comprehensive logging to verify location data is present
   - Ensured location is properly converted to string with `astype(str)`
   - Handle all null-like values ("nan", "NaN", "None", "") → "Unknown"
   - Verify location is included in JSON response

2. **Frontend - JavaScript** (fraud-analysis.js):
   - Added logging to verify location data is received from backend
   - Improved location display: shows actual location name or "Unknown"
   - Check that location column has data before displaying

### Issue 2: Risk Threshold Not Working  
**Root Cause**: 
1. Default threshold value was 0.5, hiding ~50% of companies initially
2. Filtering logic was correct but user wasn't understanding they need to click "Apply Filters"
3. HTML slider default was 0.5, not 0.0

**Fixes Applied**:
1. **Backend - `/api/companies` endpoint** (app.py):
   - Changed default risk_threshold from 0.5 to 0.0
   - Now returns ALL companies initially
   - Only applies threshold filter if threshold > 0

2. **Frontend - HTML** (fraud-analysis.html):
   - Changed slider default value from 0.5 to 0.0
   - Changed display value from "0.50" to "0.00"

3. **Frontend - JavaScript** (fraud-analysis.js):
   - Updated `resetFilters()` to use 0.0 as default
   - Added comprehensive logging showing:
     - Companies before/after filtering
     - Sample companies for verification
     - Fraud probability values and comparisons
   - Added detailed logging in `loadAllCompaniesData()` to show:
     - Location data received
     - Fraud probability range
     - Unique locations in dataset

## Key Changes Summary

### Backend Changes

#### 1. Enhanced `/api/companies` logging:
```python
logger.info(f"get_companies called - COMPANIES has {len(COMPANIES)} rows and columns: {COMPANIES.columns.tolist()}")
logger.info(f"Sample COMPANIES data:\n{COMPANIES[['company_id', 'location', 'fraud_probability']].head(10)}")
logger.info(f"Returning {len(companies_list)} companies after all filters")
logger.info(f"Sample returned: {companies_list[0]}")
locations_returned = set([c['location'] for c in companies_list])
logger.info(f"Unique locations in response: {locations_returned}")
```

#### 2. Location handling:
```python
# Ensure location is string type
filtered_df["location"] = filtered_df["location"].fillna("Unknown").astype(str)

# Handle null-like values
location = str(row.get("location", "Unknown")).strip()
if location in ["", "nan", "NaN", "None", "nan"]:
    location = "Unknown"
```

### Frontend Changes

#### 1. HTML defaults:
```html
<!-- Before: value="0.5" -->
<input type="range" id="riskThreshold" min="0" max="1" step="0.05" value="0" class="range-slider">
<span id="thresholdValue" class="threshold-value">0.00</span>

<!-- After: value="0" -->
```

#### 2. JavaScript logging in loadAllCompaniesData():
```javascript
// Check location data
const locationsInData = new Set(companies.map(c => c.location));
console.log('📍 Unique locations in loaded data:', Array.from(locationsInData).slice(0, 20));

// Check fraud probability range
const fraudProbs = companies.map(c => c.fraud_probability);
const minFraud = Math.min(...fraudProbs);
const maxFraud = Math.max(...fraudProbs);
console.log(`📊 Fraud probability range: ${minFraud.toFixed(2)} to ${maxFraud.toFixed(2)}`);
```

#### 3. JavaScript enhanced filtering:
```javascript
// Detailed logging for debugging
console.log(`Filtering ${allCompanies.length} companies...`);
filteredCompanies = allCompanies.filter((company, index) => {
    const fraudProb = parseFloat(company.fraud_probability) || 0;
    
    if (index < 3) {
        console.log(`Company ${index}: ID=${company.company_id}, fraudProb=${fraudProb}, threshold=${riskThreshold}, passes=${fraudProb >= riskThreshold}`);
    }
    
    if (fraudProb < riskThreshold) {
        return false;
    }
    // ... location and search filters ...
});
console.log(`✅ Filtered from ${beforeFilterCount} → ${filteredCompanies.length} companies`);
```

## Testing & Validation

### To Verify Location is Working:

1. **Open Company Fraud Analysis page**
2. **Check Browser Console** (F12 → Console tab):
   ```
   📍 Unique locations in loaded data: [array of city names]
   ```
3. **View Table**: Location column should show city names (Delhi, Mumbai, Chennai, etc.)
4. **Filter by Location**: 
   - Select a location from dropdown
   - Click "Apply Filters"
   - Should see only companies from that location

### To Verify Risk Threshold is Working:

1. **Initial Load**: Should show 819+ companies (threshold = 0.0)
2. **Adjust Slider**: Drag to 0.75 (high risk threshold)
3. **Click Apply Filters**: Should see fewer companies
4. **Check Console**: Should show:
   ```
   📊 Fraud probability range: 0.10 to 0.90
   Filtering 819 companies...
   ✅ Filtered from 819 → [fewer number] companies
   ```
5. **Reset Button**: Should go back to showing all companies

### Fraud Probability Values:

- **Range**: 0.10 to 0.90 (after model calibration)
- **Risk Levels**:
  - HIGH: > 0.75 (75%)
  - MEDIUM: 0.45 - 0.75 (45-75%)
  - LOW: < 0.45 (< 45%)

## Browser Developer Tools (F12) Checks

When debugging, check Console tab for:

```
✅ Loaded [number] companies from backend
📋 Sample company (FIRST): {company_id, location, fraud_probability, ...}
📍 Unique locations in loaded data: [list of cities]
📊 Fraud probability range: [min] to [max]
🔍 Applying filters...
📊 Filter values from DOM: {riskThreshold, location, searchId}
✅ Filtered from [before] → [after] companies
First filtered company: {company_id, location, fraud_probability, ...}
```

## Files Modified

1. **Backend**:
   - `tax-fraud-gnn/app.py`:
     - `/api/locations` - Fixed location filtering
     - `/api/companies` - Added detailed logging, fixed defaults

2. **Frontend**:
   - `NETRA_TAX/frontend/fraud-analysis.html`:
     - Changed slider default from 0.5 to 0.0
   - `NETRA_TAX/frontend/js/fraud-analysis.js`:
     - Enhanced `loadAllCompaniesData()` with detailed logging
     - Improved `applyFilters()` with step-by-step debugging
     - Fixed `resetFilters()` to use 0.0

## Status
✅ **Complete** - Both location display and risk threshold filtering are now fully functional with comprehensive logging for debugging.
