// ============================================================================
// NETRA TAX - Fraud Analysis Page - JavaScript
// Connects to backend API and displays company fraud analysis data
// ============================================================================

// Backend API Configuration
const API_BASE_URL = window.location.origin;

// Navy Color Palette
const NAVY_COLORS = {
    navy: '#2F4156',
    crimsonDepth: '#700034',
    warmSand: '#C3A582',
    softPearl: '#F7F2F0',
    obsidianBlack: '#1B1616'
};

// Global state
let currentRiskThreshold = 0.5;
let currentLocation = '';
let allCompanies = [];
let filteredCompanies = [];

// ============================================================================
// INITIALIZATION
// ============================================================================

// Wait for backend to be ready before loading data
if (typeof BackendStatusChecker !== 'undefined') {
    BackendStatusChecker.onReady((status) => {
        console.log('✅ Backend ready, initializing fraud analysis page...', status);
        initializePage();
    });
} else {
    // Fallback: load immediately if status checker not available
    console.warn('⚠️ BackendStatusChecker not found, loading immediately');
    document.addEventListener('DOMContentLoaded', initializePage);
}

function initializePage() {
    console.log('🚀 Initializing Fraud Analysis Page...');
    setupEventListeners();
    loadLocations();
    loadAllCompaniesData();
}

// ============================================================================
// EVENT LISTENERS
// ============================================================================

function setupEventListeners() {
    // Risk threshold slider
    const riskSlider = document.getElementById('riskThreshold');
    const thresholdValue = document.getElementById('thresholdValue');

    if (riskSlider && thresholdValue) {
        riskSlider.addEventListener('input', function() {
            const value = parseFloat(this.value);
            currentRiskThreshold = value;
            thresholdValue.textContent = value.toFixed(2);
            thresholdValue.style.color = NAVY_COLORS.crimsonDepth;
        });
        
        // Initialize display value
        thresholdValue.textContent = riskSlider.value;
    }

    // Location filter
    const locationFilter = document.getElementById('locationFilter');
    if (locationFilter) {
        locationFilter.addEventListener('change', function() {
            currentLocation = this.value;
            console.log('📍 Location filter changed:', currentLocation);
        });
    }

    // Apply filters button
    const applyButton = document.getElementById('applyFilters');
    if (applyButton) {
        applyButton.addEventListener('click', function() {
            console.log('🔍 Applying filters...');
            applyFilters();
        });
    }

    // Reset filters button
    const resetButton = document.getElementById('resetFilters');
    if (resetButton) {
        resetButton.addEventListener('click', function() {
            console.log('🔄 Resetting filters...');
            resetFilters();
        });
    }

    // Company search - search on Enter key
    const searchInput = document.getElementById('companySearch');
    if (searchInput) {
        searchInput.addEventListener('keypress', function(event) {
            if (event.key === 'Enter') {
                console.log('🔍 Search triggered by Enter key');
                applyFilters();
            }
        });
    }

    // Modal close handlers
    setupModalHandlers();
}

function setupModalHandlers() {
    const modal = document.getElementById('companyModal');
    
    // Close modal function
    function closeModal() {
        if (modal) {
            modal.style.display = 'none';
        }
    }
    
    // Close button click
    document.addEventListener('click', function(event) {
        const target = event.target;
        if (target && target.classList.contains('close')) {
            event.preventDefault();
            event.stopPropagation();
            closeModal();
        }
    });

    // Close when clicking outside modal
    if (modal) {
        modal.addEventListener('click', function(event) {
            if (event.target === modal) {
                closeModal();
            }
        });
    }
    
    // Make closeModal available globally
    window.closeModal = closeModal;
}

// ============================================================================
// DATA LOADING FUNCTIONS
// ============================================================================

function loadLocations() {
    console.log('📍 Loading locations from backend...');
    
    fetch(`${API_BASE_URL}/api/locations`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(locations => {
            console.log(`✅ Loaded ${locations.length} locations:`, locations);
            const select = document.getElementById('locationFilter');
            if (select) {
                // Clear existing options except "All Locations"
                select.innerHTML = '<option value="">All Locations</option>';
                
                // Add location options - filter out "Unknown", "nan", null, undefined
                locations.forEach(location => {
                    if (location && location !== 'Unknown' && location !== 'nan' && location !== 'null') {
                        const option = document.createElement('option');
                        option.value = location;
                        option.textContent = location;
                        select.appendChild(option);
                    }
                });
            }
        })
        .catch(error => {
            console.error('❌ Error loading locations:', error);
            showError('Failed to load locations');
        });
}

function loadAllCompaniesData() {
    console.log('📊 Loading ALL companies data from backend (no filters)...');
    
    // Show loading state
    const tbody = document.getElementById('companiesTableBody');
    if (tbody) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center">⏳ Loading companies data from backend...</td></tr>';
    }
    
    // Fetch ALL companies with risk_threshold=0 to get everything
    fetch(`${API_BASE_URL}/api/companies?risk_threshold=0`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(companies => {
            console.log(`✅ Loaded ${companies.length} companies from backend`);
            console.log('📊 Sample company data:', companies[0]);
            
            allCompanies = companies;
            filteredCompanies = companies;
            
            // Display companies
            displayCompanies(filteredCompanies);
            
            // Calculate and display statistics from loaded data
            calculateAndDisplayStatistics(allCompanies);
            const selected = new URLSearchParams(location.search).get('company');
            if (selected) showCompanyDetail(selected);
        })
        .catch(error => {
            console.error('❌ Error loading companies:', error);
            showError('Failed to load companies data');
            if (tbody) {
                tbody.innerHTML = '<tr><td colspan="7" class="text-center" style="color: #e74c3c;">❌ Error loading data. Please refresh the page.</td></tr>';
            }
        });
}

function calculateAndDisplayStatistics(companies) {
    console.log('📊 Calculating statistics from', companies.length, 'companies...');
    
    const stats = {
        total_companies: companies.length,
        high_risk_count: 0,
        medium_risk_count: 0,
        low_risk_count: 0
    };
    
    companies.forEach(company => {
        const riskLevel = (company.risk_level || '').toUpperCase();
        if (riskLevel.includes('HIGH')) {
            stats.high_risk_count++;
        } else if (riskLevel.includes('MEDIUM')) {
            stats.medium_risk_count++;
        } else if (riskLevel.includes('LOW')) {
            stats.low_risk_count++;
        }
    });
    
    console.log('✅ Statistics calculated:', stats);
    updateStatisticsDisplay(stats);
}

// ============================================================================
// FILTER FUNCTIONS
// ============================================================================

function applyFilters() {
    console.log('🔍 Applying filters with:', {
        riskThreshold: currentRiskThreshold,
        location: currentLocation,
        search: document.getElementById('companySearch')?.value
    });
    
    const searchId = document.getElementById('companySearch')?.value.trim().toLowerCase() || '';
    
    // Filter companies based on current criteria
    filteredCompanies = allCompanies.filter(company => {
        // Risk threshold filter
        const fraudProb = company.fraud_probability || 0;
        if (fraudProb < currentRiskThreshold) {
            return false;
        }
        
        // Location filter
        if (currentLocation && company.location !== currentLocation) {
            return false;
        }
        
        // Search filter (company ID)
        if (searchId && !String(company.company_id).toLowerCase().includes(searchId)) {
            return false;
        }
        
        return true;
    });
    
    console.log(`✅ Filtered to ${filteredCompanies.length} companies`);
    displayCompanies(filteredCompanies);
    calculateAndDisplayStatistics(filteredCompanies);
}

function resetFilters() {
    console.log('🔄 Resetting all filters...');
    
    // Reset UI elements
    document.getElementById('riskThreshold').value = 0.5;
    document.getElementById('thresholdValue').textContent = '0.50';
    document.getElementById('locationFilter').value = '';
    document.getElementById('companySearch').value = '';
    
    // Reset state
    currentRiskThreshold = 0.5;
    currentLocation = '';
    
    // Show all companies
    filteredCompanies = allCompanies;
    displayCompanies(filteredCompanies);
    calculateAndDisplayStatistics(allCompanies);
}

// ============================================================================
// DISPLAY FUNCTIONS
// ============================================================================

function displayCompanies(companies) {
    const tbody = document.getElementById('companiesTableBody');
    
    if (!tbody) {
        console.error('❌ Table body element not found');
        return;
    }

    if (companies.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center">No companies found matching the filters</td></tr>';
        return;
    }

    console.log(`📊 Displaying ${companies.length} companies in table`);
    console.log('📊 First company data structure:', companies[0]);

    tbody.innerHTML = companies.map(company => {
        // Location
        const location = company.location && company.location !== 'Unknown' && company.location !== 'nan'
            ? company.location 
            : '<span style="color: #C3A582;">—</span>';
        
        // Turnover - handle all possible cases
        let turnover = '<span style="color: #C3A582;">—</span>';
        if (company.turnover !== undefined && company.turnover !== null && company.turnover !== 'Unknown') {
            const turnoverNum = parseFloat(company.turnover);
            if (!isNaN(turnoverNum) && turnoverNum > 0) {
                turnover = '₹' + turnoverNum.toLocaleString('en-IN', {maximumFractionDigits: 2});
            } else if (turnoverNum === 0) {
                turnover = '₹0.00';
            }
        }
        
        // Fraud Probability - handle all possible cases
        let fraudProb = '<span style="color: #C3A582;">—</span>';
        if (company.fraud_probability !== undefined && company.fraud_probability !== null && company.fraud_probability !== 'Unknown') {
            const fraudProbNum = parseFloat(company.fraud_probability);
            if (!isNaN(fraudProbNum)) {
                fraudProb = (fraudProbNum * 100).toFixed(2) + '%';
            }
        }
        
        const riskLevel = company.risk_level || 'UNKNOWN';
        const riskClass = getRiskClass(riskLevel);
        
        // Status: Show fraud status
        const status = company.predicted_fraud === 1 ? '🚨 FRAUD' : '✅ NORMAL';
        
        return `
        <tr class="company-row" 
            data-company-id="${company.company_id}"
            onclick="showCompanyDetail('${String(company.company_id).replace(/'/g, "\\'")}')">
            <td><strong>${company.company_id}</strong></td>
            <td>${location}</td>
            <td>${turnover}</td>
            <td><strong>${fraudProb}</strong></td>
            <td><span class="risk-level ${riskClass}">${riskLevel}</span></td>
            <td>${status}</td>
            <td>
                <button class="btn btn-primary view-company-btn" 
                        style="padding: 6px 12px; font-size: 12px; cursor: pointer;"
                        onclick="event.stopPropagation(); showCompanyDetail('${String(company.company_id).replace(/'/g, "\\'")}')">
                    👁️ View
                </button>
            </td>
        </tr>
    `;
    }).join('');
}

function updateStatisticsDisplay(stats) {
    console.log('📊 Updating statistics display:', stats);
    
    document.getElementById('totalCompanies').textContent = stats.total_companies || 0;
    document.getElementById('highRiskCount').textContent = stats.high_risk_count || 0;
    document.getElementById('mediumRiskCount').textContent = stats.medium_risk_count || 0;
    document.getElementById('lowRiskCount').textContent = stats.low_risk_count || 0;
}

// ============================================================================
// MODAL FUNCTIONS
// ============================================================================

function showCompanyDetail(companyId) {
    console.log('👁️ Loading company detail for:', companyId);
    
    const encodedId = encodeURIComponent(companyId);
    
    fetch(`${API_BASE_URL}/api/company/${encodedId}`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(company => {
            console.log('✅ Company data received:', company);
            displayCompanyDetail(company);
            
            const modal = document.getElementById('companyModal');
            if (modal) {
                modal.style.display = 'block';
            }
        })
        .catch(error => {
            console.error('❌ Error loading company detail:', error);
            alert('Error loading company details: ' + error.message);
        });
}

function displayCompanyDetail(company) {
    const riskLevel = company.risk_level || 'UNKNOWN';
    const riskClass = getRiskClass(riskLevel);
    const fraudStatus = company.predicted_fraud === 1 ? 'FRAUD' : 'NORMAL';
    
    // Handle location display
    const location = company.location && company.location !== 'Unknown' && company.location !== 'nan' 
        ? company.location 
        : '<span style="color: #C3A582;">Not Available</span>';
    
    // Handle fraud probability display
    const fraudProbDisplay = company.fraud_probability !== undefined && company.fraud_probability !== null
        ? (company.fraud_probability * 100).toFixed(2) + '%'
        : '<span style="color: #C3A582;">N/A</span>';
    
    // Handle turnover display
    const turnoverDisplay = company.turnover !== undefined && company.turnover !== null && company.turnover > 0
        ? '₹' + company.turnover.toLocaleString('en-IN', {maximumFractionDigits: 2})
        : '<span style="color: #C3A582;">₹0.00</span>';

    const html = `
        <h2>Company #${company.company_id} - ${fraudStatus}</h2>
        
        <div class="modal-detail-row">
            <div class="modal-detail-item">
                <div class="modal-detail-label">Location</div>
                <div class="modal-detail-value">${location}</div>
            </div>
            <div class="modal-detail-item">
                <div class="modal-detail-label">Fraud Probability</div>
                <div class="modal-detail-value">
                    <span class="risk-level ${riskClass}">${fraudProbDisplay}</span>
                </div>
            </div>
        </div>

        <div class="modal-detail-row">
            <div class="modal-detail-item">
                <div class="modal-detail-label">Risk Level</div>
                <div class="modal-detail-value"><span class="risk-level ${riskClass}">${riskLevel}</span></div>
            </div>
            <div class="modal-detail-item">
                <div class="modal-detail-label">Turnover</div>
                <div class="modal-detail-value">${turnoverDisplay}</div>
            </div>
        </div>

        <div class="modal-detail-row">
            <div class="modal-detail-item">
                <div class="modal-detail-label">Invoices Sent</div>
                <div class="modal-detail-value">${company.sent_invoice_count || 0}</div>
            </div>
            <div class="modal-detail-item">
                <div class="modal-detail-label">Invoices Received</div>
                <div class="modal-detail-value">${company.received_invoice_count || 0}</div>
            </div>
        </div>

        <div class="modal-detail-row">
            <div class="modal-detail-item">
                <div class="modal-detail-label">Total Sent Amount</div>
                <div class="modal-detail-value">₹${(company.total_sent_amount || 0).toLocaleString('en-IN', {maximumFractionDigits: 2})}</div>
            </div>
            <div class="modal-detail-item">
                <div class="modal-detail-label">Total Received Amount</div>
                <div class="modal-detail-value">₹${(company.total_received_amount || 0).toLocaleString('en-IN', {maximumFractionDigits: 2})}</div>
            </div>
        </div>

        <div class="modal-detail-row">
            <div class="modal-detail-item">
                <div class="modal-detail-label">Outgoing Invoices</div>
                <div class="modal-detail-value">${company.outgoing_invoices || 0}</div>
            </div>
            <div class="modal-detail-item">
                <div class="modal-detail-label">Incoming Invoices</div>
                <div class="modal-detail-value">${company.incoming_invoices || 0}</div>
            </div>
        </div>
    `;

    document.getElementById('companyDetail').innerHTML = html;
}

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

function getRiskClass(riskLevel) {
    const level = String(riskLevel).toUpperCase();
    if (level.includes('HIGH')) return 'high';
    if (level.includes('MEDIUM')) return 'medium';
    if (level.includes('LOW')) return 'low';
    return 'low';
}

function showError(message) {
    console.error('❌', message);
    // You could add a toast notification here
}

// Make functions globally available
window.showCompanyDetail = showCompanyDetail;
window.applyFilters = applyFilters;
window.resetFilters = resetFilters;

console.log('✅ Fraud Analysis JavaScript loaded successfully');
