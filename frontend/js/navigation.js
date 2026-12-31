// The same header runs on every signed-in page, including Flask route aliases.
(() => {
    const nav = document.currentScript.parentElement;
    const page = document.body.dataset.page;
    const tabs = [
        ['index', 'Dashboard', 'Home'],
        ['upload', 'Upload'],
        ['fraud-analysis', 'Company Fraud Analysis', 'Analysis'],
        ['graph-visualizer', 'Network Graph', 'Graph'],
        ['reports', 'Reports'],
        ['chatbot', 'AI Assistant', 'AI Chat']
    ];
    const paths = {
        index: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
        upload: 'M12 16V3m-5 5 5-5 5 5 M4 14v5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5',
        'fraud-analysis': 'M15 11a6 6 0 1 1-12 0 6 6 0 0 1 12 0ZM13.5 15.5 20 22M9 8.5v2.8M9 13.5h.01M16 3h5v5',
        'graph-visualizer': 'M15 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0ZM8 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0ZM22 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0ZM10.5 8l-4 7M13.5 8l4 7M8 18h8',
        reports: 'M5 2.5h9l5 5v14H5zM14 3v5h5M8.5 16v1.5M12 12v5.5M15.5 14v3.5',
        chatbot: 'M21 13v3a3 3 0 0 1-3 3H9l-5 3v-4a3 3 0 0 1-1-2V8a3 3 0 0 1 3-3h5M16.5 1.5l1.3 4.2L22 7l-4.2 1.3-1.3 4.2-1.3-4.2L11 7l4.2-1.3zM7 11h3M7 15h8',
        user: 'M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM4 21v-2a6 6 0 0 1 6-5h4a6 6 0 0 1 6 5v2',
        down: 'm6 9 6 6 6-6',
        moon: 'M21 13A9 9 0 1 1 11 3a8 8 0 0 0 10 10Z',
        sun: 'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0ZM12 1v2m0 18v2M1 12h2m18 0h2M4 4l1.5 1.5m13 13L20 20M4 20l1.5-1.5m13-13L20 4',
        database: 'M20 5.5a8 3.5 0 1 1-16 0 8 3.5 0 1 1 16 0ZM4 5.5v13a8 3.5 0 0 0 16 0v-13M4 12a8 3.5 0 0 0 16 0',
        alert: 'M10.3 4a2 2 0 0 1 3.4 0L22 18a2 2 0 0 1-1.7 3H3.7A2 2 0 0 1 2 18ZM12 9v4m0 4h.01',
        shield: 'M12 2 4 5v6q0 7 8 11 8-4 8-11V5zM12 7v5m0 4h.01',
        check: 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM8 12l3 3 5-6',
        building: 'M3 21h18M5 21V3h10v18m0-12h4v12M8.5 7H11m-2.5 4H11m-2.5 4H11',
        invoice: 'M5 2h14v20l-3.5-2-3.5 2-3.5-2L5 22zM9 7h6m-6 4h6m-6 4h3',
        refresh: 'M20 9a8.5 8.5 0 1 0-1 8M20 4v5h-5',
        download: 'M12 3v13m-5-5 5 5 5-5M4 15v5h16v-5',
        send: 'M2 10 22 2l-8 20-3-9zM11 13 22 2',
        summary: 'M4 6h2m4 0h10M4 12h2m4 0h10M4 18h2m4 0h10',
        plus: 'M12 4v16M4 12h16',
        more: 'M12 5h.01M12 12h.01M12 19h.01'
    };
    const icon = name => `<svg class="nt-icon" aria-hidden="true" viewBox="0 0 24 24" fill="none"
        stroke="currentColor" stroke-width="${name === 'more' ? 3.2 : 1.8}" stroke-linecap="round"
        stroke-linejoin="round"><path d="${paths[name]}"/></svg>`;
    const current = key => page === key ? 'aria-current="page"' : '';

    nav.innerHTML = `
        <div class="nt-bar">
            <div class="nt-brand">
                <img src="/static/images/logo.png" width="50" height="42" alt="">
                <div><strong>NETRA TAX</strong><span>AI-Powered Tax Fraud Detection</span></div>
            </div>
            <div class="nt-links">
                ${tabs.map(([key, label, short = label]) => `
                    <a href="/${key}.html" class="nt-tab" ${current(key)} aria-label="${label}">
                        ${icon(key)}<span class="nt-full">${label.replace('Company ', '')}</span>
                        <span class="nt-short" aria-hidden="true">${short}</span>
                    </a>`).join('')}
            </div>
            <div class="nt-tools">
                <button class="nt-theme" type="button" title="Toggle theme" aria-label="Toggle dark theme">
                    ${icon('moon')}${icon('sun')}<span>Theme</span>
                </button>
                <div class="nt-account">
                    <a class="nt-user" href="/admin.html" ${current('admin')} aria-label="Account" aria-controls="accountMenu" aria-expanded="false">
                        ${icon('user')}<span id="userDisplay" class="user-name">Administrator</span>${icon('down')}
                    </a>
                    <div class="nt-menu" id="accountMenu">
                        <a href="/admin.html">Admin Panel</a>
                        <a href="#" data-action="viewProfile">My Profile</a>
                        <a href="#" data-action="changePassword">Change Password</a>
                        <a href="#" data-action="logoutUser">Logout</a>
                    </div>
                </div>
            </div>
        </div>`;

    if (page !== 'chatbot') {
        nav.insertAdjacentHTML('afterend', `
            <a class="nt-chat-launcher" href="/chatbot.html" aria-label="Open AI Assistant" title="Open AI Assistant">
                ${icon('chatbot')}
            </a>`);
    }

    // Keep the decorative renderer independent of account and navigation events.
    const backdrop = document.createElement('script');
    backdrop.src = '/js/transaction-wave.js';
    document.head.append(backdrop);

    const theme = nav.querySelector('.nt-theme');
    const syncTheme = () => theme.setAttribute('aria-pressed', String(document.body.dataset.theme === 'dark'));
    document.body.dataset.theme = localStorage.getItem('theme') === 'dark' ? 'dark' : 'light';
    syncTheme();
    theme.addEventListener('click', () => {
        if (window.toggleTheme) {
            window.toggleTheme();
        } else {
            const next = document.body.dataset.theme === 'dark' ? 'light' : 'dark';
            document.body.dataset.theme = next;
            localStorage.setItem('theme', next);
        }
        syncTheme();
    });

    // When the tabs wrap, open below the entire bar so the menu can't cover a tab.
    const account = nav.querySelector('.nt-account');
    const trigger = account.querySelector('.nt-user');
    const compact = matchMedia('(max-width: 1090px), (hover: none)');
    const setMenu = open => trigger.setAttribute('aria-expanded', String(open));
    account.addEventListener('pointerenter', () => {
        if (!compact.matches) setMenu(true);
    });
    account.addEventListener('pointerleave', () => {
        if (!compact.matches && !account.contains(document.activeElement)) setMenu(false);
    });
    trigger.addEventListener('click', event => {
        if (!compact.matches) return;
        event.preventDefault();
        setMenu(trigger.getAttribute('aria-expanded') !== 'true');
    });
    trigger.addEventListener('keydown', event => {
        if (event.key !== 'ArrowDown') return;
        event.preventDefault();
        setMenu(true);
        account.querySelector('.nt-menu a').focus();
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && trigger.getAttribute('aria-expanded') === 'true') {
            setMenu(false);
            trigger.focus();
        }
    });
    const closeOutside = event => {
        if (!account.contains(event.target)) setMenu(false);
    };
    document.addEventListener('pointerdown', closeOutside);
    document.addEventListener('focusin', closeOutside);
    account.querySelector('.nt-menu').addEventListener('click', event => {
        setMenu(false);
        const action = event.target.dataset.action;
        if (!action) return;
        event.preventDefault();
        if (typeof window[action] === 'function') window[action]();
        else window.showNotification(action === 'viewProfile' ? 'Profile page coming soon' : 'Password change coming soon', 'info');
    });

    document.addEventListener('DOMContentLoaded', () => {
        const user = window.getCurrentUser?.();
        const name = user?.full_name || user?.username;
        if (name) {
            nav.querySelector('#userDisplay').textContent = name;
            trigger.title = name;
            trigger.setAttribute('aria-label', name + ' account');
        }
        const symbols = {
            database: 'ledger', building: 'ledger', 'graph-visualizer': 'network',
            index: 'network', alert: 'warning', shield: 'shield', check: 'verified',
            reports: 'document', invoice: 'document', summary: 'ledger'
        };
        const illustrated = '.metric-icon-circle, .stat-icon, .metric-stat .metric-icon, .nt-template-icon, .drop-zone .icon';
        document.querySelectorAll('[data-nt-icon]').forEach(el => {
            const key = el.dataset.ntIcon;
            const symbol = el.closest(illustrated) && symbols[key];
            el.innerHTML = symbol
                ? `<svg class="nt-sculpture" aria-hidden="true" viewBox="0 0 100 100"><use href="/images/ledger-glass.svg#${symbol}"/></svg>`
                : icon(key);
        });
    });
})();

