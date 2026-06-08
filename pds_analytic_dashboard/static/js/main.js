/**
 * PDS Analysis Dashboard — Main JavaScript
 * Handles navigation toggle, filter auto-submit, and general UI enhancements.
 */

// ─── Mobile Navigation Toggle ─────────────────────────────────────────────
const navToggle = document.getElementById('nav-toggle');
const mainNav   = document.getElementById('main-nav');

if (navToggle && mainNav) {
    navToggle.addEventListener('click', () => {
        mainNav.classList.toggle('open');
        navToggle.textContent = mainNav.classList.contains('open') ? '✕' : '☰';
    });

    // Close nav when a link is clicked
    mainNav.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', () => {
            mainNav.classList.remove('open');
            navToggle.textContent = '☰';
        });
    });
}

// ─── Lazy-load chart images feedback ─────────────────────────────────────
document.querySelectorAll('.chart-img').forEach(img => {
    img.addEventListener('load', () => {
        img.style.opacity = '1';
    });
    img.addEventListener('error', () => {
        // Show a placeholder if chart image fails to load
        const container = img.closest('.chart-container');
        if (container) {
            container.innerHTML =
                '<div style="padding:2rem;text-align:center;color:#94a3b8;font-size:0.875rem;">' +
                '⚠ Chart could not be loaded. Please regenerate charts.' +
                '</div>';
        }
    });
    // Trigger immediately if already loaded (cached)
    if (img.complete) img.dispatchEvent(new Event('load'));
});

// ─── Table Search / Highlight ─────────────────────────────────────────────
/**
 * Adds a real-time text search to a table.
 * @param {string} inputId - ID of the search input element.
 * @param {string} tableId - ID of the table to search.
 */
function addTableSearch(inputId, tableId) {
    const input = document.getElementById(inputId);
    const table = document.getElementById(tableId);
    if (!input || !table) return;

    input.addEventListener('input', () => {
        const query = input.value.toLowerCase();
        table.querySelectorAll('tbody tr').forEach(row => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(query) ? '' : 'none';
        });
    });
}

// Initialize table search on EDA page
addTableSearch('state-search', 'state-summary-table');
addTableSearch('district-search', 'district-table');

// ─── Smooth scroll for anchor links ──────────────────────────────────────
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            e.preventDefault();
            target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    });
});

// ─── Auto-dismiss alerts ──────────────────────────────────────────────────
setTimeout(() => {
    const banner = document.getElementById('no-data-banner');
    if (banner) {
        banner.style.transition = 'opacity 0.5s';
        banner.style.opacity = '0';
        setTimeout(() => banner.remove(), 500);
    }
}, 8000);

// ─── Utility: Get CSRF Cookie ─────────────────────────────────────────────
function getCookie(name) {
    let value = null;
    if (document.cookie && document.cookie !== '') {
        document.cookie.split(';').forEach(cookie => {
            const trimmed = cookie.trim();
            if (trimmed.startsWith(name + '=')) {
                value = decodeURIComponent(trimmed.substring(name.length + 1));
            }
        });
    }
    return value;
}

// ─── Print support ────────────────────────────────────────────────────────
window.addEventListener('beforeprint', () => {
    document.querySelectorAll('.chart-img').forEach(img => {
        img.style.maxWidth = '100%';
    });
});
