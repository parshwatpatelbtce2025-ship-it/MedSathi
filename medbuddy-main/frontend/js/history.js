const HISTORY_KEY = 'medbuddy_history';

function getHistory() {
    try { return JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]'); }
    catch { return []; }
}

function formatDate(iso) {
    const d = new Date(iso);
    return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
        + ' · ' + d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });
}

function esc(str) {
    if (typeof str !== 'string') return '';
    const p = document.createElement('p');
    p.appendChild(document.createTextNode(str));
    return p.innerHTML;
}

function renderHistory() {
    const history  = getHistory();
    const listEl   = document.getElementById('historyList');
    const emptyEl  = document.getElementById('historyEmpty');
    const clearBtn = document.getElementById('clearHistoryBtn');
    if (!listEl) return;

    if (history.length === 0) {
        listEl.innerHTML = '';
        emptyEl.classList.add('visible');
        if (clearBtn) clearBtn.style.display = 'none';
        return;
    }

    emptyEl.classList.remove('visible');
    if (clearBtn) clearBtn.style.display = 'flex';
    listEl.innerHTML = '';

    history.forEach((entry, idx) => {
        const card = document.createElement('div');
        card.className = 'history-card';
        card.innerHTML = `
            <div class="hc-top">
                <div class="hc-meta">
                    <span class="hc-num">#${history.length - idx}</span>
                    <span class="hc-date">${formatDate(entry.timestamp)}</span>
                    <span class="hc-lang ${entry.language === 'hindi' ? 'lang-hi' : 'lang-en'}">
                        ${entry.language === 'hindi' ? 'HI' : 'EN'}
                    </span>
                </div>
                <button class="hc-delete" data-id="${entry.id}" title="Delete">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                </button>
            </div>
            <div class="hc-diagnosis">${esc(entry.diagnosis)}</div>
            <p class="hc-summary">${esc(entry.summary)}</p>
            <div class="hc-footer">
                <span class="hc-meds">
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.5 20.5 4 14l6.5-6.5a7.78 7.78 0 0 1 11 11Z"/><path d="m14 4 6 6"/></svg>
                    ${entry.medCount} medicine${entry.medCount !== 1 ? 's' : ''}
                </span>
                <button class="hc-view-btn" data-idx="${idx}">
                    View Full Result
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
                </button>
            </div>
        `;

        card.querySelector('.hc-view-btn').addEventListener('click', () => {
            sessionStorage.setItem('medbuddy_data', JSON.stringify(entry.data));
            window.location.href = 'results.html';
        });

        card.querySelector('.hc-delete').addEventListener('click', (e) => {
            e.stopPropagation();
            const id = parseInt(e.currentTarget.dataset.id);
            const updated = getHistory().filter(h => h.id !== id);
            localStorage.setItem(HISTORY_KEY, JSON.stringify(updated));
            renderHistory();
        });

        listEl.appendChild(card);
    });
}

document.addEventListener('DOMContentLoaded', () => {
    renderHistory();

    document.getElementById('clearHistoryBtn')?.addEventListener('click', () => {
        if (confirm('Clear all history? This cannot be undone.')) {
            localStorage.removeItem(HISTORY_KEY);
            renderHistory();
        }
    });
});
