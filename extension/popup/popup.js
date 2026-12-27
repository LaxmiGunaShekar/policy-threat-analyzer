const DEFAULT_API_BASE = 'http://localhost:8000';
const SETTINGS_KEY = 'ps_settings';
const HISTORY_KEY = 'ps_scan_history';

let apiBase = DEFAULT_API_BASE;

function escHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

async function loadSettings() {
  const stored = await chrome.storage.local.get(SETTINGS_KEY);
  apiBase = (stored[SETTINGS_KEY]?.apiBase || DEFAULT_API_BASE).replace(/\/+$/, '');
  document.getElementById('api-base-input').value = apiBase;
}

async function checkBackendHealth() {
  const badge = document.getElementById('status-badge');
  const scanBtn = document.getElementById('scan-btn');
  const pasteBtn = document.getElementById('paste-scan-btn');
  const versionLabel = document.getElementById('version-label');

  badge.textContent = 'Checking…';
  badge.className = 'status-badge checking';

  try {
    const response = await fetch(`${apiBase}/health`);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    badge.textContent = 'Online';
    badge.className = 'status-badge online';
    scanBtn.disabled = false;
    scanBtn.textContent = 'Scan Current Page';
    pasteBtn.disabled = false;
    if (data?.version) versionLabel.textContent = `v${data.version}`;
  } catch {
    badge.textContent = 'Offline';
    badge.className = 'status-badge offline';
    scanBtn.disabled = true;
    scanBtn.textContent = 'Backend Offline';
    pasteBtn.disabled = true;
  }
}

async function triggerTabScan() {
  const msgEl = document.getElementById('scan-msg');
  msgEl.className = 'msg';
  msgEl.textContent = '';

  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab?.id) {
      msgEl.textContent = 'No active tab found.';
      return;
    }
    await chrome.tabs.sendMessage(tab.id, { action: 'scan_now' });
    window.close();
  } catch {
    msgEl.textContent =
      'Cannot scan this page (restricted Chrome page or tab opened before reloading the extension). Try refreshing the tab or use the Paste Text tab.';
  }
}

async function analyzePastedText() {
  const text = document.getElementById('paste-text').value.trim();
  const contextOverride = document.getElementById('paste-context').value || null;
  const resultEl = document.getElementById('paste-result');
  const btn = document.getElementById('paste-scan-btn');

  if (!text) {
    resultEl.innerHTML = `<div class="msg">Please paste some policy or terms text first.</div>`;
    return;
  }

  btn.disabled = true;
  btn.textContent = 'Analyzing…';
  resultEl.innerHTML = '';

  try {
    const resp = await fetch(`${apiBase}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: text.slice(0, 50000),
        context_override: contextOverride,
      }),
    });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const report = await resp.json();
    const redCats = [...new Set(report.matches.filter((m) => m.severity === 'red').map((m) => m.category))];
    const warnCats = [...new Set(report.matches.filter((m) => m.severity === 'yellow').map((m) => m.category))];
    const cats = [...redCats.map((c) => `⛔ ${c}`), ...warnCats.map((c) => `▲ ${c}`)].slice(0, 5);

    resultEl.innerHTML = `
      <div class="paste-card ${escHtml(report.risk_level)}">
        <div class="paste-score">${report.overall_risk_score}/100 — ${escHtml(report.risk_level.toUpperCase())}</div>
        <div class="paste-meta">${escHtml(report.context_label)} · ${report.severity_counts.red} critical, ${report.severity_counts.yellow} warning · ${report.negated_clauses_skipped} safe negation(s) filtered</div>
        ${cats.length ? `<ul class="paste-cats">${cats.map((c) => `<li>${escHtml(c)}</li>`).join('')}</ul>` : '<div class="paste-meta" style="color:#047857;margin:0">No major red flags detected.</div>'}
      </div>
    `;
  } catch (err) {
    resultEl.innerHTML = `<div class="msg">Analysis failed: ${escHtml(err.message)}</div>`;
  } finally {
    btn.disabled = false;
    btn.textContent = 'Analyze Pasted Text';
  }
}

async function renderHistory() {
  const listEl = document.getElementById('history-list');
  const stored = await chrome.storage.local.get(HISTORY_KEY);
  const items = Object.values(stored[HISTORY_KEY] || {}).sort((a, b) => b.timestamp - a.timestamp);

  if (items.length === 0) {
    listEl.innerHTML = `<div class="history-empty">No scanned policies yet. Scan a Privacy Policy or Terms page to build history.</div>`;
    return;
  }

  listEl.innerHTML = items
    .map((item) => {
      const dateStr = new Date(item.timestamp).toLocaleDateString();
      const diffText =
        typeof item.previousScore === 'number' && item.previousScore !== item.score
          ? ` · was ${item.previousScore}`
          : '';
      return `
        <div class="history-item">
          <div style="min-width:0">
            <div class="history-domain" title="${escHtml(item.url || item.domain)}">${escHtml(item.domain)}</div>
            <div class="history-sub">${escHtml(item.contextLabel || 'General')} · ${escHtml(dateStr)}${escHtml(diffText)}</div>
          </div>
          <span class="history-score ${escHtml(item.level || 'safe')}">${Number(item.score)}/100</span>
        </div>`;
    })
    .join('');
}

function setupTabs() {
  const tabs = document.querySelectorAll('.tab');
  const panels = document.querySelectorAll('.panel');
  tabs.forEach((tab) => {
    tab.addEventListener('click', async () => {
      tabs.forEach((t) => {
        t.classList.remove('active');
        t.setAttribute('aria-selected', 'false');
      });
      panels.forEach((p) => p.classList.remove('active'));
      tab.classList.add('active');
      tab.setAttribute('aria-selected', 'true');
      document.getElementById(`panel-${tab.dataset.tab}`).classList.add('active');
      if (tab.dataset.tab === 'history') await renderHistory();
    });
  });
}

document.addEventListener('DOMContentLoaded', async () => {
  setupTabs();
  await loadSettings();
  await checkBackendHealth();

  document.getElementById('scan-btn').addEventListener('click', triggerTabScan);
  document.getElementById('paste-scan-btn').addEventListener('click', analyzePastedText);
  document.getElementById('clear-history-btn').addEventListener('click', async () => {
    await chrome.storage.local.remove(HISTORY_KEY);
    await renderHistory();
  });

  document.getElementById('save-api-btn').addEventListener('click', async () => {
    const raw = document.getElementById('api-base-input').value.trim().replace(/\/+$/, '');
    const msgEl = document.getElementById('scan-msg');
    if (!raw || !/^https?:\/\//i.test(raw)) {
      msgEl.className = 'msg';
      msgEl.textContent = 'Enter a valid http:// or https:// URL.';
      return;
    }
    apiBase = raw;
    await chrome.storage.local.set({ [SETTINGS_KEY]: { apiBase } });
    msgEl.className = 'msg ok';
    msgEl.textContent = 'Saved backend URL.';
    await checkBackendHealth();
  });
});
