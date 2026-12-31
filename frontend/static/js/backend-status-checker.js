/**
 * Backend Status Checker
 * Checks if backend is ready with data loaded before allowing frontend to proceed
 * Shows loading screen and handles errors gracefully
 */

const BackendStatusChecker = {
    // Configuration
    config: {
        statusEndpoint: '/api/status',
        checkInterval: 2000, // Check every 2 seconds
        maxRetries: 30, // Max 60 seconds of waiting
        retryCount: 0
    },

    // State
    state: {
        isReady: false,
        isChecking: false,
        lastStatus: null,
        onReadyCallbacks: []
    },

    /**
     * Initialize the status checker and show loading screen
     */
    init() {
        console.log('[BackendStatus] Initializing status checker...');
        this.createLoadingScreen();
        this.startChecking();
    },

    /**
     * Create and show loading screen
     */
    createLoadingScreen() {
        // Check if loading screen already exists
        if (document.getElementById('backend-loading-screen')) {
            return;
        }

        const loadingHTML = `
            <div id="backend-loading-screen" class="backend-loading-overlay">
                <div class="backend-loading-container">
                    <div class="backend-loading-logo">
                        <div class="loading-spinner"></div>
                        <h1>NETRATAX</h1>
                    </div>
                    <div class="backend-loading-content">
                        <h2 id="loading-title">Initializing System</h2>
                        <p id="loading-message">Loading fraud detection model and data...</p>
                        <div class="loading-progress">
                            <div class="loading-progress-bar" id="loading-progress-bar"></div>
                        </div>
                        <div class="loading-details" id="loading-details">
                            <div class="loading-detail-item">
                                <span class="loading-icon" id="icon-model">⏳</span>
                                <span>Model</span>
                            </div>
                            <div class="loading-detail-item">
                                <span class="loading-icon" id="icon-graph">⏳</span>
                                <span>Graph Data</span>
                            </div>
                            <div class="loading-detail-item">
                                <span class="loading-icon" id="icon-companies">⏳</span>
                                <span>Companies</span>
                            </div>
                            <div class="loading-detail-item">
                                <span class="loading-icon" id="icon-fraud">⏳</span>
                                <span>Fraud Analysis</span>
                            </div>
                        </div>
                        <div class="loading-error" id="loading-error" style="display: none;">
                            <p id="error-message"></p>
                            <button id="retry-button" class="btn btn-primary">Retry</button>
                        </div>
                    </div>
                </div>
            </div>
        `;

        document.body.insertAdjacentHTML('afterbegin', loadingHTML);

        // Add styles
        this.addLoadingStyles();

        // Add retry button handler
        const retryBtn = document.getElementById('retry-button');
        if (retryBtn) {
            retryBtn.addEventListener('click', () => {
                this.config.retryCount = 0;
                this.hideError();
                this.startChecking();
            });
        }
    },

    /**
     * Add CSS styles for loading screen
     */
    addLoadingStyles() {
        if (document.getElementById('backend-loading-styles')) {
            return;
        }

        const styles = `
            <style id="backend-loading-styles">
                .backend-loading-overlay {
                    position: fixed;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    background: linear-gradient(135deg, #2F4156 0%, #1B1616 100%);
                    z-index: 10000;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    animation: fadeIn 0.3s ease-in;
                }

                .backend-loading-container {
                    text-align: center;
                    max-width: 600px;
                    padding: 40px;
                }

                .backend-loading-logo {
                    margin-bottom: 40px;
                    position: relative;
                }

                .backend-loading-logo h1 {
                    color: #F7F2F0;
                    font-size: 48px;
                    font-weight: 700;
                    margin: 20px 0 0 0;
                    letter-spacing: 4px;
                }

                .loading-spinner {
                    width: 80px;
                    height: 80px;
                    margin: 0 auto 20px;
                    border: 4px solid rgba(247, 242, 240, 0.1);
                    border-top: 4px solid #700034;
                    border-radius: 50%;
                    animation: spin 1s linear infinite;
                }

                @keyframes spin {
                    0% { transform: rotate(0deg); }
                    100% { transform: rotate(360deg); }
                }

                @keyframes fadeIn {
                    from { opacity: 0; }
                    to { opacity: 1; }
                }

                .backend-loading-content {
                    background: rgba(247, 242, 240, 0.05);
                    border: 1px solid rgba(247, 242, 240, 0.1);
                    border-radius: 12px;
                    padding: 30px;
                    backdrop-filter: blur(10px);
                }

                .backend-loading-content h2 {
                    color: #F7F2F0;
                    font-size: 24px;
                    margin: 0 0 10px 0;
                    font-weight: 600;
                }

                .backend-loading-content p {
                    color: #C3A582;
                    font-size: 16px;
                    margin: 0 0 30px 0;
                }

                .loading-progress {
                    width: 100%;
                    height: 6px;
                    background: rgba(247, 242, 240, 0.1);
                    border-radius: 3px;
                    overflow: hidden;
                    margin-bottom: 30px;
                }

                .loading-progress-bar {
                    height: 100%;
                    background: linear-gradient(90deg, #700034, #C3A582);
                    border-radius: 3px;
                    width: 0%;
                    transition: width 0.5s ease;
                    animation: progressPulse 2s ease-in-out infinite;
                }

                @keyframes progressPulse {
                    0%, 100% { opacity: 1; }
                    50% { opacity: 0.7; }
                }

                .loading-details {
                    display: grid;
                    grid-template-columns: repeat(2, 1fr);
                    gap: 15px;
                    margin-bottom: 20px;
                }

                .loading-detail-item {
                    display: flex;
                    align-items: center;
                    gap: 10px;
                    padding: 12px;
                    background: rgba(247, 242, 240, 0.03);
                    border: 1px solid rgba(247, 242, 240, 0.1);
                    border-radius: 8px;
                    color: #F7F2F0;
                    font-size: 14px;
                }

                .loading-icon {
                    font-size: 20px;
                    min-width: 24px;
                    text-align: center;
                }

                .loading-error {
                    margin-top: 20px;
                    padding: 20px;
                    background: rgba(112, 0, 52, 0.2);
                    border: 1px solid #700034;
                    border-radius: 8px;
                }

                .loading-error p {
                    color: #F7F2F0;
                    margin: 0 0 15px 0;
                }

                .loading-error .btn {
                    background: #700034;
                    color: #F7F2F0;
                    border: none;
                    padding: 10px 24px;
                    border-radius: 6px;
                    cursor: pointer;
                    font-size: 14px;
                    font-weight: 600;
                    transition: all 0.3s ease;
                }

                .loading-error .btn:hover {
                    background: #8f0044;
                    transform: translateY(-2px);
                }

                .backend-loading-overlay.fade-out {
                    animation: fadeOut 0.5s ease-out forwards;
                }

                @keyframes fadeOut {
                    from { opacity: 1; }
                    to { opacity: 0; }
                }
            </style>
        `;

        document.head.insertAdjacentHTML('beforeend', styles);
    },

    /**
     * Start checking backend status
     */
    startChecking() {
        if (this.state.isChecking) {
            return;
        }

        this.state.isChecking = true;
        this.checkStatus();
    },

    /**
     * Check backend status
     */
    async checkStatus() {
        try {
            console.log(`[BackendStatus] Checking status (attempt ${this.config.retryCount + 1}/${this.config.maxRetries})...`);
            
            const response = await fetch(this.config.statusEndpoint);
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const status = await response.json();
            this.state.lastStatus = status;

            console.log('[BackendStatus] Status received:', status);

            // Update UI with status
            this.updateLoadingUI(status);

            if (status.ready) {
                console.log('[BackendStatus] Backend is ready!');
                this.onBackendReady(status);
            } else {
                // Not ready yet, retry
                this.config.retryCount++;
                
                if (this.config.retryCount >= this.config.maxRetries) {
                    this.showError('Backend is taking too long to initialize. Please refresh the page or contact support.');
                } else {
                    // Schedule next check
                    setTimeout(() => this.checkStatus(), this.config.checkInterval);
                }
            }

        } catch (error) {
            console.error('[BackendStatus] Error checking status:', error);
            
            this.config.retryCount++;
            
            if (this.config.retryCount >= this.config.maxRetries) {
                this.showError(`Cannot connect to backend: ${error.message}. Please check if the server is running.`);
            } else {
                // Retry on error
                setTimeout(() => this.checkStatus(), this.config.checkInterval);
            }
        }
    },

    /**
     * Update loading UI with status information
     */
    updateLoadingUI(status) {
        // Update progress bar
        const progressBar = document.getElementById('loading-progress-bar');
        let progress = 0;
        
        if (status.model_loaded) progress += 25;
        if (status.graph_loaded) progress += 25;
        if (status.companies_loaded) progress += 25;
        if (status.fraud_proba_loaded) progress += 25;
        
        if (progressBar) {
            progressBar.style.width = progress + '%';
        }

        // Update icons
        this.updateIcon('icon-model', status.model_loaded);
        this.updateIcon('icon-graph', status.graph_loaded);
        this.updateIcon('icon-companies', status.companies_loaded);
        this.updateIcon('icon-fraud', status.fraud_proba_loaded);

        // Update message
        const messageEl = document.getElementById('loading-message');
        if (messageEl) {
            if (status.ready) {
                messageEl.textContent = `Loaded ${status.total_companies} companies and ${status.total_invoices} invoices`;
            } else {
                const loading = [];
                if (!status.model_loaded) loading.push('model');
                if (!status.graph_loaded) loading.push('graph');
                if (!status.companies_loaded) loading.push('companies');
                if (!status.fraud_proba_loaded) loading.push('fraud analysis');
                
                messageEl.textContent = `Loading ${loading.join(', ')}...`;
            }
        }
    },

    /**
     * Update status icon
     */
    updateIcon(iconId, isLoaded) {
        const icon = document.getElementById(iconId);
        if (icon) {
            icon.textContent = isLoaded ? '✅' : '⏳';
        }
    },

    /**
     * Show error message
     */
    showError(message) {
        this.state.isChecking = false;
        
        const titleEl = document.getElementById('loading-title');
        const errorEl = document.getElementById('loading-error');
        const errorMsgEl = document.getElementById('error-message');
        
        if (titleEl) titleEl.textContent = 'Connection Error';
        if (errorMsgEl) errorMsgEl.textContent = message;
        if (errorEl) errorEl.style.display = 'block';
    },

    /**
     * Hide error message
     */
    hideError() {
        const titleEl = document.getElementById('loading-title');
        const errorEl = document.getElementById('loading-error');
        
        if (titleEl) titleEl.textContent = 'Initializing System';
        if (errorEl) errorEl.style.display = 'none';
    },

    /**
     * Called when backend is ready
     */
    onBackendReady(status) {
        this.state.isReady = true;
        this.state.isChecking = false;

        // Update UI to show success
        const titleEl = document.getElementById('loading-title');
        const messageEl = document.getElementById('loading-message');
        
        if (titleEl) titleEl.textContent = 'System Ready';
        if (messageEl) messageEl.textContent = 'Loading dashboard...';

        // Hide loading screen after a short delay
        setTimeout(() => {
            this.hideLoadingScreen();
            
            // Execute all registered callbacks
            this.state.onReadyCallbacks.forEach(callback => {
                try {
                    callback(status);
                } catch (error) {
                    console.error('[BackendStatus] Error in ready callback:', error);
                }
            });
        }, 500);
    },

    /**
     * Hide loading screen
     */
    hideLoadingScreen() {
        const loadingScreen = document.getElementById('backend-loading-screen');
        if (loadingScreen) {
            loadingScreen.classList.add('fade-out');
            setTimeout(() => {
                loadingScreen.remove();
            }, 500);
        }
    },

    /**
     * Register a callback to be called when backend is ready
     */
    onReady(callback) {
        if (this.state.isReady) {
            // Already ready, call immediately
            callback(this.state.lastStatus);
        } else {
            // Register for later
            this.state.onReadyCallbacks.push(callback);
        }
    },

    /**
     * Check if backend is ready (synchronous)
     */
    isReady() {
        return this.state.isReady;
    },

    /**
     * Get last status
     */
    getLastStatus() {
        return this.state.lastStatus;
    }
};

// Auto-initialize on DOM ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        BackendStatusChecker.init();
    });
} else {
    BackendStatusChecker.init();
}
