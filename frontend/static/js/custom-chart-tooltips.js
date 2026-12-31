/* ============================================================================
   Custom Chart Tooltips - ANTI-FLICKER Solution
   Completely disables Plotly's hover and uses debounced custom tooltips
   ============================================================================ */

// Navy color palette
const TOOLTIP_COLORS = {
    navy: '#2F4156',
    crimson: '#700034',
    sand: '#C3A582',
    pearl: '#F7F2F0',
    black: '#1B1616'
};

// Global tooltip state
let currentTooltip = null;
let tooltipTimeout = null;
let lastPointData = null;

function addCustomTooltips(chartId) {
    const plotDiv = document.getElementById(chartId);
    if (!plotDiv) {
        console.warn(`⚠️ Chart element not found: ${chartId}`);
        return;
    }
    
    console.log(`✓ Adding custom tooltips to: ${chartId}`);
    
    // Create custom tooltip element (shared across all charts)
    if (!currentTooltip) {
        currentTooltip = document.createElement('div');
        currentTooltip.id = 'custom-chart-tooltip';
        currentTooltip.style.cssText = `
            position: fixed;
            display: none;
            background: linear-gradient(135deg, ${TOOLTIP_COLORS.pearl} 0%, white 100%);
            border: 2px solid ${TOOLTIP_COLORS.crimson};
            border-radius: 12px;
            padding: 12px 18px;
            font-size: 14px;
            font-family: 'Segoe UI', sans-serif;
            box-shadow: 0 8px 24px rgba(0,0,0,0.2);
            z-index: 10000;
            pointer-events: none;
            max-width: 320px;
            line-height: 1.6;
        `;
        document.body.appendChild(currentTooltip);
        console.log('✓ Custom tooltip element created');
    }
    
    // Debounced hover handler to prevent flickering
    plotDiv.on('plotly_hover', function(data) {
        if (!data.points || data.points.length === 0) return;
        
        const point = data.points[0];
        
        // Create a unique identifier for this point
        const pointId = `${point.data.type}-${point.pointIndex}-${point.x}-${point.y}`;
        
        // If we're already showing this exact point, don't update
        if (lastPointData === pointId && currentTooltip.style.display === 'block') {
            return;
        }
        
        // Clear any pending timeout
        if (tooltipTimeout) {
            clearTimeout(tooltipTimeout);
        }
        
        // Debounce the tooltip display
        tooltipTimeout = setTimeout(() => {
            showTooltip(point, data.event, chartId);
            lastPointData = pointId;
        }, 50); // 50ms debounce
    });
    
    plotDiv.on('plotly_unhover', function() {
        // Clear any pending timeout
        if (tooltipTimeout) {
            clearTimeout(tooltipTimeout);
            tooltipTimeout = null;
        }
        
        // Hide tooltip after a short delay
        setTimeout(() => {
            currentTooltip.style.display = 'none';
            currentTooltip.style.opacity = '0';
            lastPointData = null;
        }, 100);
    });
}

function showTooltip(point, event, chartId) {
    let content = '';
    
    console.log('Showing tooltip for', chartId, ':', point);
    
    // Format content based on chart type
    if (point.data.type === 'pie') {
        const label = point.label || 'Unknown';
        const value = point.value || 0;
        const percent = point.percent ? point.percent.toFixed(1) : '0.0';
        content = `
            <div style="color: ${TOOLTIP_COLORS.navy}; font-weight: 600; margin-bottom: 6px; font-size: 15px;">
                ${label}
            </div>
            <div style="color: ${TOOLTIP_COLORS.black};">
                Count: <strong>${value.toLocaleString()}</strong>
            </div>
            <div style="color: ${TOOLTIP_COLORS.crimson};">
                Percentage: <strong>${percent}%</strong>
            </div>
        `;
    } else if (point.data.type === 'bar') {
        const xVal = point.x;
        const yVal = point.y;
        
        if (typeof xVal === 'number' && typeof yVal === 'string') {
            content = `
                <div style="color: ${TOOLTIP_COLORS.navy}; font-weight: 600; margin-bottom: 6px; font-size: 15px;">
                    ${yVal}
                </div>
                <div style="color: ${TOOLTIP_COLORS.black};">
                    Total Received: <strong>₹${xVal.toLocaleString()}</strong>
                </div>
            `;
        } else {
            const label = typeof xVal === 'string' ? xVal : (typeof yVal === 'string' ? yVal : 'Unknown');
            const value = typeof yVal === 'number' ? yVal : (typeof xVal === 'number' ? xVal : 0);
            content = `
                <div style="color: ${TOOLTIP_COLORS.navy}; font-weight: 600; margin-bottom: 6px; font-size: 15px;">
                    ${label}
                </div>
                <div style="color: ${TOOLTIP_COLORS.black};">
                    Count: <strong>${value.toLocaleString()}</strong>
                </div>
            `;
        }
    } else if (point.data.type === 'histogram') {
        const binStart = point.x || 0;
        const count = point.y || 0;
        content = `
            <div style="color: ${TOOLTIP_COLORS.navy}; font-weight: 600; margin-bottom: 6px; font-size: 15px;">
                Fraud Probability: ${binStart.toFixed(2)}
            </div>
            <div style="color: ${TOOLTIP_COLORS.black};">
                Count: <strong>${count.toLocaleString()}</strong>
            </div>
        `;
    } else if (point.data.type === 'box') {
        const location = point.x || 'Unknown';
        const probability = point.y ? point.y.toFixed(3) : '0.000';
        content = `
            <div style="color: ${TOOLTIP_COLORS.navy}; font-weight: 600; margin-bottom: 6px; font-size: 15px;">
                ${location}
            </div>
            <div style="color: ${TOOLTIP_COLORS.black};">
                Fraud Probability: <strong>${probability}</strong>
            </div>
        `;
    } else if (point.data.type === 'scatter' || point.data.type === 'scattergl') {
        const companyId = point.customdata?.[0] || point.text || `Point ${point.pointIndex}`;
        const location = point.customdata?.[1] || 'Unknown';
        const turnover = point.x ? point.x.toLocaleString() : '0';
        const riskScore = point.y ? point.y.toFixed(3) : '0.000';
        content = `
            <div style="color: ${TOOLTIP_COLORS.navy}; font-weight: 600; margin-bottom: 6px; font-size: 15px;">
                ${companyId}
            </div>
            <div style="color: ${TOOLTIP_COLORS.black};">
                Location: <strong>${location}</strong><br>
                Turnover: <strong>₹${turnover}</strong>
            </div>
            <div style="color: ${TOOLTIP_COLORS.crimson};">
                Fraud Probability: <strong>${riskScore}</strong>
            </div>
        `;
    } else {
        const xVal = point.x !== undefined ? (typeof point.x === 'number' ? point.x.toLocaleString() : point.x) : 'N/A';
        const yVal = point.y !== undefined ? (typeof point.y === 'number' ? point.y.toLocaleString() : point.y) : 'N/A';
        content = `
            <div style="color: ${TOOLTIP_COLORS.navy}; font-weight: 600; margin-bottom: 6px;">
                ${point.data.name || 'Data Point'}
            </div>
            <div style="color: ${TOOLTIP_COLORS.black};">
                X: <strong>${xVal}</strong><br>
                Y: <strong>${yVal}</strong>
            </div>
        `;
    }
    
    // Update content
    currentTooltip.innerHTML = content;
    
    // Calculate position relative to the chart container so the tooltip
    // remains visually inside the card instead of spilling out of it.
    const offsetX = 12;
    const offsetY = 12;

    // Default to viewport bounds
    let left = event.clientX + offsetX;
    let top = event.clientY + offsetY;

    // Show tooltip to measure it
    currentTooltip.style.display = 'block';
    currentTooltip.style.opacity = '1';

    // Measure tooltip
    const tooltipRect = currentTooltip.getBoundingClientRect();

    // Find containing chart card to constrain the tooltip inside it
    const chartDiv = document.getElementById(chartId);
    let containerRect = null;
    if (chartDiv) {
        const chartCard = chartDiv.closest('.chart-container') || chartDiv.closest('.metric-card');
        if (chartCard) containerRect = chartCard.getBoundingClientRect();
    }

    // Use container bounds if available, otherwise fall back to window
    const boundLeft = containerRect ? containerRect.left + 8 : 8;
    const boundTop = containerRect ? containerRect.top + 8 : 8;
    const boundRight = containerRect ? containerRect.right - 8 : window.innerWidth - 8;
    const boundBottom = containerRect ? containerRect.bottom - 8 : window.innerHeight - 8;

    // Prefer placing tooltip to the right/below the cursor, but flip if it would overflow
    if (left + tooltipRect.width > boundRight) {
        left = event.clientX - tooltipRect.width - offsetX;
    }

    if (top + tooltipRect.height > boundBottom) {
        top = event.clientY - tooltipRect.height - offsetY;
    }

    if (top < boundTop) top = boundTop;
    if (left < boundLeft) left = boundLeft;

    // Set final position
    currentTooltip.style.left = left + 'px';
    currentTooltip.style.top = top + 'px';
}

// Initialize custom tooltips for all charts
function initializeCustomTooltips() {
    console.log('🎨 Initializing custom chart tooltips...');
    
    const chartIds = [
        'fraudDistributionChart',
        'riskDistributionChart',
        'riskByLocationChart',
        'turnoverVsRiskChart'
    ];
    
    chartIds.forEach(chartId => {
        const element = document.getElementById(chartId);
        if (element) {
            addCustomTooltips(chartId);
        } else {
            console.warn(`⚠️ Chart not found: ${chartId}`);
        }
    });
    
    console.log('✓ Custom tooltips initialized');
}

// Auto-apply to all charts after they're loaded
if (typeof Plotly !== 'undefined') {
    document.addEventListener('DOMContentLoaded', function() {
        // Wait for charts to be rendered first
        setTimeout(initializeCustomTooltips, 2000);
    });
} else {
    console.error('❌ Plotly not loaded - custom tooltips cannot be initialized');
}

// Initialize custom tooltips for all charts
function initializeCustomTooltips() {
    console.log('🎨 Initializing custom chart tooltips...');
    
    const chartIds = [
        'fraudDistributionChart',
        'riskDistributionChart',
        'riskByLocationChart',
        'turnoverVsRiskChart'
    ];
    
    chartIds.forEach(chartId => {
        const element = document.getElementById(chartId);
        if (element) {
            addCustomTooltips(chartId);
        } else {
            console.warn(`⚠️ Chart not found: ${chartId}`);
        }
    });
    
    console.log('✓ Custom tooltips initialized');
}

// Auto-apply to all charts after they're loaded
if (typeof Plotly !== 'undefined') {
    document.addEventListener('DOMContentLoaded', function() {
        // Wait for charts to be rendered first
        setTimeout(initializeCustomTooltips, 2000);
    });
} else {
    console.error('❌ Plotly not loaded - custom tooltips cannot be initialized');
}
