/**
 * API Client for NETRA TAX Frontend
 * Connects to tax-fraud-gnn backend
 */

const API_BASE_URL = '/api';

class APIClient {
    /**
     * Make API request
     */
    async request(endpoint, options = {}) {
        const url = `${API_BASE_URL}${endpoint}`;
        
        try {
            const response = await fetch(url, {
                ...options,
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                }
            });
            
            if (!response.ok) {
                const error = await response.json().catch(() => ({ error: response.statusText }));
                throw new Error(error.error || `HTTP ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error(`API Error [${endpoint}]:`, error);
            throw error;
        }
    }
    
    /**
     * Search companies
     */
    async searchCompanies(query, page = 0, pageSize = 20, riskThreshold = 0.0) {
        const params = new URLSearchParams({
            query,
            page: page.toString(),
            page_size: pageSize.toString(),
            risk_threshold: riskThreshold.toString()
        });
        
        return this.request(`/search/companies?${params}`);
    }
    
    /**
     * Search invoices
     */
    async searchInvoices(query, page = 0, pageSize = 20, status = '') {
        const params = new URLSearchParams({
            query,
            page: page.toString(),
            page_size: pageSize.toString()
        });
        
        if (status) {
            params.append('status', status);
        }
        
        return this.request(`/search/invoices?${params}`);
    }
    
    /**
     * Get network analysis for a company
     */
    async getNetworkAnalysis(gstin) {
        return this.request(`/network/analysis/${encodeURIComponent(gstin)}`);
    }
    
    /**
     * Generate report for a company
     */
    async generateReport(gstin) {
        return this.request(`/report/generate/${encodeURIComponent(gstin)}`);
    }
    
    /**
     * Get backend status
     */
    async getStatus() {
        return this.request('/status');
    }
    
    /**
     * Get statistics
     */
    async getStatistics() {
        return this.request('/statistics');
    }
    
    /**
     * Get company details
     */
    async getCompanyDetail(companyId) {
        return this.request(`/company/${encodeURIComponent(companyId)}`);
    }
    
    /**
     * Get all companies with filters
     */
    async getCompanies(riskThreshold = 0.5, location = '', search = '') {
        const params = new URLSearchParams({
            risk_threshold: riskThreshold.toString()
        });
        
        if (location) params.append('location', location);
        if (search) params.append('search', search);
        
        return this.request(`/companies?${params}`);
    }
}

// Create global API instance
const api = new APIClient();

// Export for use in other files
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { api, APIClient };
}
