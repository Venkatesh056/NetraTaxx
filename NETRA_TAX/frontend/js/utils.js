/**
 * Utility Functions for NETRA TAX Frontend
 */

/**
 * Format currency in Indian Rupees
 */
function formatCurrency(amount) {
    if (typeof amount !== 'number') {
        amount = parseFloat(amount) || 0;
    }
    
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        maximumFractionDigits: 0
    }).format(amount);
}

/**
 * Format date
 */
function formatDate(dateString) {
    if (!dateString || dateString === 'Unknown') return 'Unknown';
    
    try {
        const date = new Date(dateString);
        return date.toLocaleDateString('en-IN', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        });
    } catch (error) {
        return dateString;
    }
}

/**
 * Get risk level badge with color and icon
 */
function getRiskLevelBadge(riskScore) {
    if (typeof riskScore !== 'number') {
        riskScore = parseFloat(riskScore) || 0;
    }
    
    if (riskScore > 0.7) {
        return {
            level: 'HIGH',
            color: 'var(--nt-blue)',
            icon: '🔴'
        };
    } else if (riskScore > 0.3) {
        return {
            level: 'MEDIUM',
            color: 'var(--nt-medium)',
            icon: '🟡'
        };
    } else {
        return {
            level: 'LOW',
            color: 'var(--nt-green)',
            icon: '🟢'
        };
    }
}

/**
 * Show notification
 */
function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 16px 24px;
        background: ${type === 'error' ? 'var(--nt-blue)' : type === 'success' ? 'var(--nt-green)' : type === 'warning' ? 'var(--nt-warning-ink)' : 'var(--nt-navy)'};
        color: white;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        z-index: 10000;
        animation: slideIn 0.3s ease;
        max-width: 400px;
    `;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    // Auto remove after 3 seconds
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

/**
 * Show spinner
 */
function showSpinner(container) {
    if (!container) return;
    
    const spinner = document.createElement('div');
    spinner.className = 'loading-spinner';
    spinner.style.cssText = `
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        width: 40px;
        height: 40px;
        border: 4px solid var(--nt-paper);
        border-top: 4px solid var(--nt-navy);
        border-radius: 50%;
        animation: spin 1s linear infinite;
        z-index: 1000;
    `;
    
    container.style.position = 'relative';
    container.appendChild(spinner);
}

/**
 * Hide spinner
 */
function hideSpinner() {
    document.querySelectorAll('.loading-spinner').forEach(spinner => spinner.remove());
}

// Authentication helpers are supplied by api.js.

/**
 * Toggle theme
 */
function toggleTheme() {
    const currentTheme = document.body.getAttribute('data-theme') || 'light';
    const newTheme = currentTheme === 'light' ? 'dark' : 'light';
    document.body.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    showNotification(`Switched to ${newTheme} theme`, 'info');
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(400px);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(400px);
            opacity: 0;
        }
    }
    
    @keyframes spin {
        0% { transform: translate(-50%, -50%) rotate(0deg); }
        100% { transform: translate(-50%, -50%) rotate(360deg); }
    }
`;
document.head.appendChild(style);

// Export for use in other files
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        formatCurrency,
        formatDate,
        getRiskLevelBadge,
        showNotification,
        showSpinner,
        hideSpinner,
        toggleTheme
    };
}
