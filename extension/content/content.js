// ==========================================================================
// Policy Safeguard v3.1 — Precision Tabbed Shadow DOM Content Script
// Overview · Clauses · AI Lawyer · Ask Q&A · Compliance Checklist
// ==========================================================================

(() => {
  if (window.__POLICY_SAFEGUARD_INITIALIZED__) return;
  window.__POLICY_SAFEGUARD_INITIALIZED__ = true;

  const DEFAULT_API_BASE = 'http://localhost:8000';
  const MAX_PAYLOAD_CHARS = 50000;

  let hostEl = null;
  let shadowRoot = null;
  let currentText = '';
  let currentReport = null;
  let currentContextOverride = null;
  let currentDiffInfo = null;
  let previousBodyOverflow = null;
  let activeTab = 'overview';
  let aiCache = null;
  let qaHistory = [];
  let apiBase = DEFAULT_API_BASE;
  let contextOptions = [
    { key: 'general', label: 'General Web / App' },
    { key: 'lending_finance', label: 'Lending & Finance' },
    { key: 'communication_media', label: 'Video, Voice & Media' },
    { key: 'navigation_maps', label: 'Maps, Travel & Delivery' },
    { key: 'health_fitness', label: 'Health & Wellness' },
    { key: 'ecommerce', label: 'E-Commerce & Retail' },
    { key: 'social_media', label: 'Social Media & Community' },
    { key: 'productivity_saas', label: 'Productivity & SaaS' },
  ];

  // Crisp inline SVG icon library (zero OS emoji inconsistency)
  const ICONS = {
    shield: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2l8 4v6c0 5-3.4 9.7-8 11-4.6-1.3-8-6-8-11V6l8-4z"/><path d="M9 12l2 2 4-4"/></svg>`,
    shieldSm: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2l8 4v6c0 5-3.4 9.7-8 11-4.6-1.3-8-6-8-11V6l8-4z"/><path d="M9 12l2 2 4-4"/></svg>`,
    download: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>`,
    close: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>`,
    spark: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3z"/></svg>`,
    chat: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>`,
    search: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>`,
    chev: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>`,
    pin: `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>`,
    check: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#059669" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M9 12l2 2 4-4"/></svg>`,
    alert: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#d97706" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>`,
    error: `<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#dc2626" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>`,
    target: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#4f46e5" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>`,
    arrowRight: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>`,
  };

  function isPolicyPage() {
    const url = window.location.href.toLowerCase();
    const title = (document.title || '').toLowerCase();
    const patterns = [
      /privacy[\s_-]?policy/,
      /\/privacy(?:\/|$|\?|#)/,
      /terms[\s_-]?(?:of[\s_-]?(?:service|use)|and[\s_-]?conditions)?/,
      /\/terms(?:\/|$|\?|#)/,
      /\/legal(?:\/|$|\?|#)/,
      /\btos\b/,
      /\/gdpr(?:\/|$|\?|#)/,
      /cookie[\s_-]?policy/,
      /\/eula(?:\/|$|\?|#)/,
    ];
    return patterns.some((re) => re.test(url) || re.test(title));
  }

  function extractPageText() {
    if (!document.body) return '';
    const clone = document.body.cloneNode(true);
    ['script', 'style', 'noscript', 'nav', 'footer', 'header', 'svg'].forEach((tag) => {
      clone.querySelectorAll(tag).forEach((el) => el.remove());
    });
    const hostClone = clone.querySelector('#policy-safeguard-host');
    if (hostClone) hostClone.remove();
    return (clone.innerText || '').trim();
  }

  function escHtml(str) {
    if (!str) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  function highlightSnip(snippet, matched, severity) {
    if (!snippet) return '';
    const safe = escHtml(snippet);
    if (!matched) return safe;
    const escaped = escHtml(matched.trim()).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const cls =
      severity === 'red'
        ? 'ps-mark-red'
        : severity === 'green'
          ? 'ps-mark-green'
          : 'ps-mark-yellow';
    try {
      return safe.replace(new RegExp(`(${escaped})`, 'i'), `<mark class="${cls}">$1</mark>`);
    } catch {
      return safe;
    }
  }

  function groupMatches(matches) {
    const groups = {};
    const rank = { red: 0, yellow: 1, green: 2 };
    for (const m of matches || []) {
      const cat = m.category || 'Other';
      if (!groups[cat]) {
        groups[cat] = {
          category: cat,
          severity: m.severity,
          contextNote: '',
          wasAdjusted: false,
          descriptions: new Set(),
          recommendations: new Set(),
          snippets: [],
        };
      }
      if ((rank[m.severity] ?? 9) < (rank[groups[cat].severity] ?? 9)) {
        groups[cat].severity = m.severity;
      }
      if (m.context_note && !groups[cat].contextNote) {
        groups[cat].contextNote = m.context_note;
        groups[cat].wasAdjusted = Boolean(m.severity_adjusted);
      }
      if (m.description) groups[cat].descriptions.add(m.description);
      if (m.recommendation) groups[cat].recommendations.add(m.recommendation);
      const ctx = m.context_snippet || m.matched_text;
      if (ctx && !groups[cat].snippets.some((s) => s.ctx === ctx)) {
        groups[cat].snippets.push({ ctx, matched: m.matched_text || '', severity: m.severity });
      }
    }
    return Object.values(groups).sort((a, b) => (rank[a.severity] ?? 9) - (rank[b.severity] ?? 9));
  }

  async function loadSettings() {
    try {
      const resp = await chrome.runtime.sendMessage({ action: 'get_settings' });
      if (resp?.apiBase) apiBase = resp.apiBase.replace(/\/+$/, '');
    } catch {
      apiBase = DEFAULT_API_BASE;
    }
  }

  async function loadContextOptions() {
    try {
      const resp = await fetch(`${apiBase}/contexts`);
      if (resp.ok) {
        const data = await resp.json();
        if (Array.isArray(data?.contexts) && data.contexts.length > 0) {
          contextOptions = data.contexts;
        }
      }
    } catch {
      // Keep fallback options
    }
  }

  function showToast(msg) {
    const el = shadowRoot?.getElementById('ps-toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('visible');
    clearTimeout(el.__timer);
    el.__timer = setTimeout(() => el.classList.remove('visible'), 2300);
  }

  function locatePhraseOnPage(phrase, severity) {
    const clean = (phrase || '').replace(/\s+/g, ' ').trim();
    if (!clean || clean.length < 4) {
      showToast('Phrase too short to locate');
      return;
    }
    const probe = clean.slice(0, Math.min(clean.length, 40)).toLowerCase();
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        const p = node.parentElement;
        if (!p) return NodeFilter.FILTER_REJECT;
        if (p.tagName === 'SCRIPT' || p.tagName === 'STYLE' || p.tagName === 'NOSCRIPT') return NodeFilter.FILTER_REJECT;
        if (p.closest('#policy-safeguard-host')) return NodeFilter.FILTER_REJECT;
        return node.nodeValue && node.nodeValue.toLowerCase().replace(/\s+/g, ' ').includes(probe)
          ? NodeFilter.FILTER_ACCEPT
          : NodeFilter.FILTER_SKIP;
      },
    });
    const node = walker.nextNode();
    if (!node?.parentElement) {
      showToast('Exact text not found on page');
      return;
    }
    const el = node.parentElement;
    el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    const prev = { bg: el.style.backgroundColor, out: el.style.outline, rad: el.style.borderRadius, tr: el.style.transition };
    const bg = severity === 'red' ? '#fee2e2' : severity === 'green' ? '#d1fae5' : '#fef3c7';
    const out = severity === 'red' ? '#ef4444' : severity === 'green' ? '#10b981' : '#f59e0b';
    el.style.transition = 'background-color 0.3s ease, outline 0.3s ease';
    el.style.backgroundColor = bg;
    el.style.outline = `2px solid ${out}`;
    el.style.borderRadius = '4px';
    showToast('Scrolled to flagged clause');
    setTimeout(() => {
      el.style.backgroundColor = prev.bg;
      el.style.outline = prev.out;
      el.style.borderRadius = prev.rad;
      el.style.transition = prev.tr;
    }, 3200);
  }

  function exportReportMarkdown() {
    if (!currentReport) {
      showToast('Scan a policy first to export');
      return;
    }
    const r = currentReport;
    const lines = [
      `# Policy Safeguard Report`,
      `**URL:** ${window.location.href}`,
      `**Date:** ${new Date().toLocaleString()}`,
      `**App Context:** ${r.context_label}`,
      `**Risk Score:** ${r.overall_risk_score}/100 (${r.risk_level.toUpperCase()})`,
      `**Breakdown:** ${r.severity_counts.red} Critical, ${r.severity_counts.yellow} Warning, ${r.severity_counts.green} Info`,
      `**Safe Negations Filtered:** ${r.negated_clauses_skipped}`,
      ``,
      `## Summary`,
      r.summary,
      ``,
      `## Flagged Clauses`,
    ];
    for (const m of r.matches) {
      lines.push(`- **[${m.severity.toUpperCase()}] ${m.category}**: ${m.description}`);
      lines.push(`  - Excerpt: "${m.matched_text}"`);
      if (m.context_note) lines.push(`  - Context: ${m.context_note}`);
      lines.push(`  - Recommendation: ${m.recommendation}`);
    }
    lines.push('', '## Compliance Checklist');
    for (const c of r.compliance_checks || []) {
      lines.push(`- [${c.present ? 'x' : ' '}] ${c.title} (${c.regulation})`);
    }
    const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `policy-report-${window.location.hostname || 'page'}.md`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast('Downloaded Markdown report');
  }

  function openSidebar() {
    const sb = shadowRoot?.getElementById('ps-sidebar');
    const bd = shadowRoot?.getElementById('ps-backdrop');
    if (!sb) return;
    if (previousBodyOverflow === null) previousBodyOverflow = document.body.style.overflow;
    sb.classList.add('open');
    bd?.classList.add('open');
    document.body.style.overflow = 'hidden';
    shadowRoot?.getElementById('ps-close')?.focus();
  }

  function closeSidebar() {
    const sb = shadowRoot?.getElementById('ps-sidebar');
    const bd = shadowRoot?.getElementById('ps-backdrop');
    if (!sb) return;
    sb.classList.remove('open');
    bd?.classList.remove('open');
    if (previousBodyOverflow !== null) {
      document.body.style.overflow = previousBodyOverflow;
      previousBodyOverflow = null;
    }
  }

  function switchTab(tabKey) {
    activeTab = tabKey;
    shadowRoot?.querySelectorAll('.ps-tab').forEach((btn) => {
      const on = btn.dataset.tab === tabKey;
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-selected', String(on));
    });
    shadowRoot?.querySelectorAll('.ps-panel').forEach((panel) => {
      panel.classList.toggle('active', panel.dataset.panel === tabKey);
    });
    const body = shadowRoot?.getElementById('ps-body');
    if (body) body.scrollTop = 0;
  }

  function ensureUI(showTrigger = true) {
    if (hostEl && document.body.contains(hostEl)) {
      const trig = shadowRoot.getElementById('ps-trigger');
      if (trig) trig.style.display = showTrigger ? 'inline-flex' : 'none';
      return;
    }

    hostEl = document.createElement('div');
    hostEl.id = 'policy-safeguard-host';
    // Important: do NOT set inline `all: initial` (it overrides stylesheet font-family with serif!)
    hostEl.style.cssText = 'position:fixed;top:0;right:0;width:0;height:0;z-index:2147483647;border:0;margin:0;padding:0;';
    shadowRoot = hostEl.attachShadow({ mode: 'open' });

    const cssLink = document.createElement('link');
    cssLink.rel = 'stylesheet';
    cssLink.href = chrome.runtime.getURL('content/content.css');
    shadowRoot.appendChild(cssLink);

    const root = document.createElement('div');
    root.className = 'ps-root';
    root.innerHTML = `
      <div class="ps-backdrop" id="ps-backdrop"></div>

      <aside class="ps-sidebar" id="ps-sidebar" role="dialog" aria-modal="true" aria-label="Policy Safeguard Analysis">
        <header class="ps-header">
          <div class="ps-brand">
            <div class="ps-brand-mark" aria-hidden="true">${ICONS.shield}</div>
            <div>
              <div class="ps-title">Policy Safeguard</div>
              <div class="ps-subtitle">Context-Aware Threat Analyzer</div>
            </div>
          </div>
          <div class="ps-header-actions">
            <button class="ps-icon-btn" id="ps-export" type="button" title="Download Markdown report" aria-label="Download report">${ICONS.download}</button>
            <button class="ps-icon-btn close" id="ps-close" type="button" title="Close (Esc)" aria-label="Close sidebar">${ICONS.close}</button>
          </div>
        </header>

        <nav class="ps-tabs" id="ps-tabs" role="tablist" aria-label="Report sections">
          <button class="ps-tab active" role="tab" aria-selected="true" data-tab="overview" type="button">Overview</button>
          <button class="ps-tab" role="tab" aria-selected="false" data-tab="clauses" type="button">Clauses <span class="ps-tab-count" id="ps-tab-clauses-n">0</span></button>
          <button class="ps-tab" role="tab" aria-selected="false" data-tab="ai" type="button">AI Lawyer</button>
          <button class="ps-tab" role="tab" aria-selected="false" data-tab="ask" type="button">Ask</button>
          <button class="ps-tab" role="tab" aria-selected="false" data-tab="checklist" type="button">Checklist <span class="ps-tab-count" id="ps-tab-comp-n">0/0</span></button>
        </nav>

        <div class="ps-toast" id="ps-toast" role="status" aria-live="polite"></div>

        <main class="ps-body" id="ps-body" aria-live="polite">
          <div class="ps-loading">
            <div class="ps-spinner"></div>
            <div class="ps-loading-title">Analyzing policy…</div>
            <div class="ps-loading-sub">Running 42 context-aware rules with negation filtering</div>
          </div>
        </main>

        <footer class="ps-footer">
          <div class="ps-footer-brand"><span class="ps-live-dot"></span><span>Policy Safeguard v3.1</span></div>
          <div class="ps-host-chip">${escHtml(window.location.hostname || 'local')}</div>
        </footer>
      </aside>

      <button class="ps-trigger" id="ps-trigger" type="button" style="display:${showTrigger ? 'inline-flex' : 'none'}">
        <span class="ps-trigger-icon" aria-hidden="true">${ICONS.shieldSm}</span>
        <span>Analyze Policy</span>
      </button>
    `;

    shadowRoot.appendChild(root);
    document.body.appendChild(hostEl);

    shadowRoot.getElementById('ps-close').addEventListener('click', closeSidebar);
    shadowRoot.getElementById('ps-backdrop').addEventListener('click', closeSidebar);
    shadowRoot.getElementById('ps-export').addEventListener('click', exportReportMarkdown);
    shadowRoot.getElementById('ps-trigger').addEventListener('click', () => {
      openSidebar();
      runAnalysis();
    });
    shadowRoot.querySelectorAll('.ps-tab').forEach((btn) => {
      btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && shadowRoot?.getElementById('ps-sidebar')?.classList.contains('open')) {
        closeSidebar();
      }
    });
  }

  function renderAIResultHTML(data) {
    if (!data) return '';
    if (data.source === 'unavailable') {
      return `
        <div class="ps-ai-err">
          <strong>AI analysis unavailable:</strong> ${escHtml(data.summary)}
          ${data.error ? `<div style="margin-top:5px;font-size:11px;opacity:.85">${escHtml(data.error)}</div>` : ''}
        </div>
      `;
    }
    const v = data.verdict || 'unknown';
    const vBadge =
      v === 'safe' || v === 'caution' || v === 'dangerous'
        ? `<span class="ps-verdict-pill ${v}" style="margin:0">${v.toUpperCase()}</span>`
        : '';

    const listBlock = (title, items, cls) =>
      Array.isArray(items) && items.length > 0
        ? `<div class="ps-ai-section"><div class="ps-kicker">${title}</div><ul class="ps-ai-list ${cls}">${items.map((x) => `<li>${escHtml(x)}</li>`).join('')}</ul></div>`
        : '';

    return `
      <div class="ps-card">
        <div class="ps-card-head">
          <div class="ps-card-head-title">${ICONS.spark}<span>Gemini Plain-English TL;DR</span></div>
          ${vBadge}
        </div>
        <div class="ps-card-pad">
          <div class="ps-ai-tldr">${escHtml(data.summary)}</div>
          ${listBlock('Top Red Flags', data.top_red_flags, 'red')}
          ${listBlock('Missing Protections', data.missing_protections, 'amber')}
          ${listBlock('Good Signs', data.good_signs, 'green')}
        </div>
      </div>
    `;
  }

  function renderQAThreadHTML() {
    if (qaHistory.length === 0) {
      return `<div class="ps-bubble bot">Ask anything about this document — for example, data deletion, hidden charges, or third-party sharing.</div>`;
    }
    return qaHistory
      .map((item) => `<div class="ps-bubble ${item.role}">${escHtml(item.text)}</div>`)
      .join('');
  }

  function renderReport(report, diffInfo = null) {
    currentReport = report;
    const body = shadowRoot?.getElementById('ps-body');
    if (!body) return;

    const lvl = report.risk_level || 'safe';
    const score = report.overall_risk_score || 0;
    const sc = report.severity_counts || { red: 0, yellow: 0, green: 0 };
    const offset = Math.round(283 - (score / 100) * 283);
    const groups = groupMatches(report.matches);
    const checks = report.compliance_checks || [];
    const passedCount = checks.filter((c) => c.present).length;
    const compPct = checks.length > 0 ? Math.round((passedCount / checks.length) * 100) : 0;

    // Update tab badges
    const clauseBadge = shadowRoot.getElementById('ps-tab-clauses-n');
    if (clauseBadge) {
      clauseBadge.textContent = String(groups.length);
      clauseBadge.className = sc.red > 0 ? 'ps-tab-count danger' : 'ps-tab-count';
    }
    const compBadge = shadowRoot.getElementById('ps-tab-comp-n');
    if (compBadge) compBadge.textContent = `${passedCount}/${checks.length}`;

    const titles = {
      safe: 'Looks Safe',
      caution: 'Caution Advised',
      dangerous: 'High Risk Detected',
    };
    const descs = {
      safe: 'No major predatory clauses detected for this app category.',
      caution: 'Several clauses need review before you agree.',
      dangerous: 'Serious privacy or financial risks detected. Review carefully.',
    };

    const diffNotice =
      diffInfo && typeof diffInfo.diff === 'number' && diffInfo.diff !== 0
        ? `<div class="ps-notice ${diffInfo.diff > 0 ? 'diff-up' : 'diff-down'}">
            ${ICONS.alert}
            <span><strong>Changed since last scan:</strong> ${diffInfo.previousScore} → ${score} (${diffInfo.diff > 0 ? '+' : ''}${diffInfo.diff} pts)</span>
          </div>`
        : '';

    const shortNotice = report.policy_warning
      ? `<div class="ps-notice warn">${ICONS.alert}<span>${escHtml(report.policy_warning)}</span></div>`
      : '';

    const contextOptsHtml = contextOptions
      .map(
        (opt) =>
          `<option value="${escHtml(opt.key)}" ${opt.key === report.app_context ? 'selected' : ''}>${escHtml(opt.label)}</option>`
      )
      .join('');

    // ── Panel 1: Overview ───────────────────────────────────────────
    const topPreviewHtml =
      groups.length > 0
        ? `<div class="ps-card">
            <div class="ps-card-head">
              <div class="ps-card-head-title">Key Findings</div>
              <button class="ps-locate-btn" id="ps-goto-clauses" type="button" style="margin:0">View all ${groups.length}</button>
            </div>
            <div>
              ${groups
                .slice(0, 4)
                .map(
                  (g, i) => `
                <button class="ps-preview-item" type="button" data-open-cat="${i}">
                  <div class="ps-preview-left">
                    <span class="ps-dot ${g.severity}"></span>
                    <div style="min-width:0">
                      <div class="ps-preview-name">${escHtml(g.category)}</div>
                      <div class="ps-preview-sub">${g.snippets.length} excerpt${g.snippets.length === 1 ? '' : 's'} · ${g.severity === 'red' ? 'Critical' : g.severity === 'yellow' ? 'Warning' : 'Info'}</div>
                    </div>
                  </div>
                  <span style="color:#94a3b8">${ICONS.arrowRight}</span>
                </button>`
                )
                .join('')}
            </div>
          </div>`
        : `<div class="ps-card"><div class="ps-card-pad" style="text-align:center;color:#059669;font-weight:600">No risky clauses flagged in this document.</div></div>`;

    const overviewHTML = `
      <section class="ps-panel ${activeTab === 'overview' ? 'active' : ''}" data-panel="overview">
        ${diffNotice}
        ${shortNotice}

        <div class="ps-hero ${lvl}">
          <div class="ps-hero-top">
            <div class="ps-ring-wrap">
              <svg viewBox="0 0 108 108" aria-hidden="true">
                <circle class="ps-ring-bg" cx="54" cy="54" r="45"></circle>
                <circle class="ps-ring-fill ${lvl}" cx="54" cy="54" r="45" id="ps-score-ring"></circle>
              </svg>
              <div class="ps-ring-center">
                <div class="ps-ring-num">${score}</div>
                <div class="ps-ring-of">/ 100</div>
              </div>
            </div>
            <div class="ps-hero-meta">
              <span class="ps-verdict-pill ${lvl}">${lvl === 'safe' ? 'Safe' : lvl === 'caution' ? 'Caution' : 'Dangerous'}</span>
              <div class="ps-hero-title">${titles[lvl] || 'Scan Complete'}</div>
              <div class="ps-hero-desc">${descs[lvl] || ''}</div>
            </div>
          </div>

          <div class="ps-stat-grid">
            <div class="ps-stat-tile red">
              <div class="ps-stat-num">${sc.red}</div>
              <div class="ps-stat-lbl">Critical</div>
            </div>
            <div class="ps-stat-tile yellow">
              <div class="ps-stat-num">${sc.yellow}</div>
              <div class="ps-stat-lbl">Warning</div>
            </div>
            <div class="ps-stat-tile green">
              <div class="ps-stat-num">${sc.green}</div>
              <div class="ps-stat-lbl">Info</div>
            </div>
          </div>

          <div class="ps-hero-foot">
            <span>${report.word_count || 0} words scanned</span>
            <span>·</span>
            <span>${report.negated_clauses_skipped || 0} safe negation(s) filtered</span>
            <span>·</span>
            <span>${passedCount}/${checks.length} protections</span>
          </div>
        </div>

        <div class="ps-context-card">
          <label class="ps-context-label" for="ps-context-select">${ICONS.target}<span>App Context</span></label>
          <select class="ps-context-select" id="ps-context-select">${contextOptsHtml}</select>
        </div>

        <div class="ps-cta-row">
          <button class="ps-btn-primary" id="ps-cta-ai" type="button">${ICONS.spark}<span>AI Lawyer TL;DR</span></button>
          <button class="ps-btn-secondary" id="ps-cta-ask" type="button">${ICONS.chat}<span>Ask Policy</span></button>
        </div>

        ${topPreviewHtml}
      </section>
    `;

    // ── Panel 2: Clauses ────────────────────────────────────────────
    const clausesCardsHtml =
      groups.length === 0
        ? `<div class="ps-empty">${ICONS.check}<div class="ps-empty-title">No Risky Clauses Found</div><div class="ps-muted">No red or warning clauses matched in this policy.</div></div>`
        : groups
            .map((g, i) => {
              const badgeLbl = g.severity === 'red' ? 'Critical' : g.severity === 'yellow' ? 'Warning' : 'Info';
              const ctxPill = g.contextNote
                ? `<div class="ps-ctx-pill">${ICONS.target}<span>${g.wasAdjusted ? 'Adjusted:' : 'Context:'} ${escHtml(g.contextNote)}</span></div>`
                : '';
              const snippets = g.snippets
                .map(
                  (s) => `
                <blockquote class="ps-quote">
                  ${highlightSnip(s.ctx, s.matched, s.severity)}
                  <div>
                    <button class="ps-locate-btn" type="button" data-phrase="${escHtml(s.matched)}" data-sev="${escHtml(s.severity)}">
                      ${ICONS.pin}<span>Locate on page</span>
                    </button>
                  </div>
                </blockquote>`
                )
                .join('');

              return `
                <article class="ps-clause-card ${g.severity} ${i < 2 ? 'open' : ''}" data-severity="${g.severity}" data-cat-idx="${i}" data-search="${escHtml((g.category + ' ' + [...g.descriptions].join(' ')).toLowerCase())}">
                  <button class="ps-clause-head" type="button" aria-expanded="${i < 2 ? 'true' : 'false'}">
                    <div class="ps-clause-title-group">
                      <div class="ps-clause-cat">${escHtml(g.category)}</div>
                      <div class="ps-clause-sub">${g.snippets.length} excerpt${g.snippets.length === 1 ? '' : 's'} matched</div>
                    </div>
                    <div class="ps-clause-right">
                      <span class="ps-sev-badge ${g.severity}">${badgeLbl}</span>
                      <span class="ps-chev">${ICONS.chev}</span>
                    </div>
                  </button>
                  <div class="ps-clause-body">
                    ${ctxPill}
                    ${[...g.descriptions].map((d) => `<div class="ps-clause-desc">${escHtml(d)}</div>`).join('')}
                    <div class="ps-rec-box ${g.severity}">
                      <div class="ps-rec-label">Recommendation</div>
                      ${[...g.recommendations].map((r) => `<div>${escHtml(r)}</div>`).join('')}
                    </div>
                    <div class="ps-kicker" style="margin-bottom:6px">Policy Excerpts</div>
                    ${snippets}
                  </div>
                </article>`;
            })
            .join('');

    const clausesHTML = `
      <section class="ps-panel ${activeTab === 'clauses' ? 'active' : ''}" data-panel="clauses">
        ${
          groups.length > 0
            ? `<div class="ps-toolbar">
                <div class="ps-search-wrap">
                  <span class="ps-search-icon">${ICONS.search}</span>
                  <input class="ps-search-input" id="ps-clause-search" type="search" placeholder="Filter categories or descriptions…" />
                </div>
                <div class="ps-filter-row" role="group" aria-label="Filter by severity">
                  <button class="ps-filter-btn active" type="button" data-filter="all">All (${groups.length})</button>
                  ${groups.some((g) => g.severity === 'red') ? `<button class="ps-filter-btn" type="button" data-filter="red">Critical (${groups.filter((g) => g.severity === 'red').length})</button>` : ''}
                  ${groups.some((g) => g.severity === 'yellow') ? `<button class="ps-filter-btn" type="button" data-filter="yellow">Warning (${groups.filter((g) => g.severity === 'yellow').length})</button>` : ''}
                  ${groups.some((g) => g.severity === 'green') ? `<button class="ps-filter-btn" type="button" data-filter="green">Info (${groups.filter((g) => g.severity === 'green').length})</button>` : ''}
                </div>
              </div>`
            : ''
        }
        ${clausesCardsHtml}
      </section>
    `;

    // ── Panel 3: AI Lawyer ──────────────────────────────────────────
    const aiHTML = `
      <section class="ps-panel ${activeTab === 'ai' ? 'active' : ''}" data-panel="ai">
        <div class="ps-ai-hero">
          <div class="ps-ai-hero-title">${ICONS.spark}<span>Hybrid AI Policy Lawyer</span></div>
          <div class="ps-ai-hero-sub">Cross-checks the full policy text with all ${report.total_matches} rule findings and the <strong>${escHtml(report.context_label)}</strong> context using Google Gemini.</div>
          <button class="ps-btn-primary ps-btn-full" id="ps-ai-btn" type="button">
            ${ICONS.spark}<span>${aiCache ? 'Regenerate AI Summary' : 'Generate Structured Summary'}</span>
          </button>
        </div>

        <div class="ps-thinking" id="ps-ai-thinking">
          <div class="ps-dots"><span></span><span></span><span></span></div>
          <span>Reading policy &amp; verifying flagged clauses…</span>
        </div>

        <div id="ps-ai-output">${aiCache ? renderAIResultHTML(aiCache) : ''}</div>
      </section>
    `;

    // ── Panel 4: Ask This Policy ────────────────────────────────────
    const askHTML = `
      <section class="ps-panel ${activeTab === 'ask' ? 'active' : ''}" data-panel="ask">
        <div class="ps-kicker">Suggested Questions</div>
        <div class="ps-ask-chips">
          <button class="ps-ask-chip" type="button" data-q="Can they sell or share my personal data?">Sell my data?</button>
          <button class="ps-ask-chip" type="button" data-q="How can I delete my account and personal data?">Delete account?</button>
          <button class="ps-ask-chip" type="button" data-q="Are there automatic debits, penalties, or hidden fees?">Auto-debit / fees?</button>
          <button class="ps-ask-chip" type="button" data-q="Can they contact my friends, family, or employer?">Contact my family?</button>
        </div>

        <div class="ps-qa-thread" id="ps-qa-thread">${renderQAThreadHTML()}</div>

        <form class="ps-ask-form" id="ps-ask-form">
          <input class="ps-ask-input" id="ps-ask-input" type="text" placeholder="Ask about these terms…" maxlength="300" />
          <button class="ps-btn-primary" id="ps-ask-submit" type="submit" style="padding:10px 16px">Ask</button>
        </form>
      </section>
    `;

    // ── Panel 5: Checklist ──────────────────────────────────────────
    const checklistHTML = `
      <section class="ps-panel ${activeTab === 'checklist' ? 'active' : ''}" data-panel="checklist">
        <div class="ps-card">
          <div class="ps-card-pad">
            <div style="display:flex;justify-content:space-between;align-items:center">
              <div>
                <div style="font-size:14px;font-weight:800;color:#0f172a">Privacy Protections</div>
                <div style="font-size:12px;color:#64748b">${passedCount} of ${checks.length} GDPR / CCPA / DPDPA signals found</div>
              </div>
              <div style="font-size:22px;font-weight:800;color:${compPct >= 65 ? '#059669' : '#d97706'}">${compPct}%</div>
            </div>
            <div class="ps-comp-meter"><div class="ps-comp-fill" style="width:${compPct}%"></div></div>
          </div>
        </div>
        ${checks
          .map(
            (c) => `
          <div class="ps-comp-item ${c.present ? 'ok' : 'miss'}">
            <span class="ps-comp-icon">${c.present ? ICONS.check : ICONS.alert}</span>
            <div>
              <div class="ps-comp-title">${escHtml(c.title)}<span class="ps-comp-reg">${escHtml(c.regulation)}</span></div>
              <div class="ps-comp-desc">${escHtml(c.present && c.evidence ? `Detected: "${c.evidence}"` : c.description)}</div>
            </div>
          </div>`
          )
          .join('')}
      </section>
    `;

    body.innerHTML = overviewHTML + clausesHTML + aiHTML + askHTML + checklistHTML;

    // Animate ring
    requestAnimationFrame(() => {
      const ring = shadowRoot.getElementById('ps-score-ring');
      if (ring) ring.style.strokeDashoffset = String(offset);
    });

    // Context override
    shadowRoot.getElementById('ps-context-select')?.addEventListener('change', (e) => {
      currentContextOverride = e.target.value;
      aiCache = null;
      runAnalysis(currentText, currentContextOverride);
    });

    // Quick navigation buttons on Overview
    shadowRoot.getElementById('ps-goto-clauses')?.addEventListener('click', () => switchTab('clauses'));
    shadowRoot.getElementById('ps-cta-ai')?.addEventListener('click', () => {
      switchTab('ai');
      if (!aiCache) shadowRoot.getElementById('ps-ai-btn')?.click();
    });
    shadowRoot.getElementById('ps-cta-ask')?.addEventListener('click', () => switchTab('ask'));
    shadowRoot.querySelectorAll('[data-open-cat]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const idx = btn.dataset.openCat;
        switchTab('clauses');
        const targetCard = shadowRoot.querySelector(`.ps-clause-card[data-cat-idx="${idx}"]`);
        if (targetCard) {
          targetCard.classList.add('open');
          targetCard.querySelector('.ps-clause-head')?.setAttribute('aria-expanded', 'true');
          targetCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    });

    // Accordion expand/collapse
    shadowRoot.querySelectorAll('.ps-clause-head').forEach((btn) => {
      btn.addEventListener('click', () => {
        const card = btn.closest('.ps-clause-card');
        const isOpen = card.classList.toggle('open');
        btn.setAttribute('aria-expanded', String(isOpen));
      });
    });

    // Severity filters + live search
    let activeFilter = 'all';
    const applyClauseFilters = () => {
      const q = (shadowRoot.getElementById('ps-clause-search')?.value || '').trim().toLowerCase();
      shadowRoot.querySelectorAll('.ps-clause-card').forEach((card) => {
        const sevMatch = activeFilter === 'all' || card.dataset.severity === activeFilter;
        const txtMatch = !q || (card.dataset.search || '').includes(q);
        card.classList.toggle('hidden', !(sevMatch && txtMatch));
      });
    };
    shadowRoot.querySelectorAll('.ps-filter-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        shadowRoot.querySelectorAll('.ps-filter-btn').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        activeFilter = btn.dataset.filter;
        applyClauseFilters();
      });
    });
    shadowRoot.getElementById('ps-clause-search')?.addEventListener('input', applyClauseFilters);

    // Locate on page buttons
    shadowRoot.querySelectorAll('.ps-locate-btn[data-phrase]').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        locatePhraseOnPage(btn.dataset.phrase, btn.dataset.sev);
      });
    });

    // AI Summary handler
    const aiBtn = shadowRoot.getElementById('ps-ai-btn');
    const aiThinking = shadowRoot.getElementById('ps-ai-thinking');
    const aiOutput = shadowRoot.getElementById('ps-ai-output');
    aiBtn?.addEventListener('click', async () => {
      aiBtn.disabled = true;
      aiThinking.classList.add('active');
      try {
        const resp = await fetch(`${apiBase}/ai-summary`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            text: currentText.slice(0, MAX_PAYLOAD_CHARS),
            url: window.location.href,
            context_override: currentContextOverride,
          }),
        });
        if (!resp.ok) throw new Error(`Server error ${resp.status}`);
        const data = await resp.json();
        aiCache = data;
        aiOutput.innerHTML = renderAIResultHTML(data);
        aiBtn.innerHTML = `${ICONS.spark}<span>Regenerate AI Summary</span>`;
      } catch (err) {
        aiOutput.innerHTML = `<div class="ps-ai-err"><strong>Request failed:</strong> ${escHtml(err.message)}</div>`;
      } finally {
        aiThinking.classList.remove('active');
        aiBtn.disabled = false;
      }
    });

    // Multi-turn Ask Q&A handler
    const askForm = shadowRoot.getElementById('ps-ask-form');
    const askInput = shadowRoot.getElementById('ps-ask-input');
    const askSubmit = shadowRoot.getElementById('ps-ask-submit');
    const qaThread = shadowRoot.getElementById('ps-qa-thread');

    async function askQuestion(qRaw) {
      const q = (qRaw || '').trim();
      if (!q) return;
      askInput.value = '';
      askSubmit.disabled = true;
      qaHistory.push({ role: 'user', text: q });
      qaHistory.push({ role: 'bot', text: 'Checking policy text…' });
      qaThread.innerHTML = renderQAThreadHTML();
      qaThread.scrollTop = qaThread.scrollHeight;

      try {
        const resp = await fetch(`${apiBase}/ask`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            text: currentText.slice(0, MAX_PAYLOAD_CHARS),
            question: q,
            url: window.location.href,
            context_override: currentContextOverride,
          }),
        });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const data = await resp.json();
        qaHistory[qaHistory.length - 1] = {
          role: data.source === 'unavailable' ? 'err' : 'bot',
          text: data.answer,
        };
      } catch (err) {
        qaHistory[qaHistory.length - 1] = {
          role: 'err',
          text: `Could not answer right now: ${err.message}`,
        };
      } finally {
        qaThread.innerHTML = renderQAThreadHTML();
        askSubmit.disabled = false;
      }
    }

    askForm?.addEventListener('submit', (e) => {
      e.preventDefault();
      askQuestion(askInput.value);
    });
    shadowRoot.querySelectorAll('.ps-ask-chip').forEach((chip) => {
      chip.addEventListener('click', () => askQuestion(chip.dataset.q));
    });
  }

  async function runAnalysis(customText = null, contextOverride = null) {
    const body = shadowRoot?.getElementById('ps-body');
    if (body) {
      body.innerHTML = `
        <div class="ps-loading">
          <div class="ps-spinner"></div>
          <div class="ps-loading-title">Analyzing policy…</div>
          <div class="ps-loading-sub">Running 42 context-aware rules with negation filtering</div>
        </div>
      `;
    }

    await loadSettings();
    await loadContextOptions();

    currentText = customText !== null ? customText : extractPageText();
    if (customText !== null) {
      aiCache = null;
      qaHistory = [];
    }

    try {
      const response = await fetch(`${apiBase}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: currentText.slice(0, MAX_PAYLOAD_CHARS),
          url: window.location.href,
          context_override: contextOverride,
        }),
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const report = await response.json();

      let diffInfo = currentDiffInfo;
      if (customText === null) {
        try {
          await chrome.runtime.sendMessage({
            action: 'update_badge',
            score: report.overall_risk_score,
            level: report.risk_level,
          });
          diffInfo = await chrome.runtime.sendMessage({
            action: 'save_scan',
            record: {
              domain: window.location.hostname || 'local',
              url: window.location.href,
              score: report.overall_risk_score,
              level: report.risk_level,
              context: report.app_context,
              contextLabel: report.context_label,
              red: report.severity_counts?.red || 0,
              yellow: report.severity_counts?.yellow || 0,
              green: report.severity_counts?.green || 0,
            },
          });
          currentDiffInfo = diffInfo;
        } catch {
          // Ignore if extension context reloaded
        }
      }

      renderReport(report, diffInfo);
    } catch (error) {
      if (body) {
        body.innerHTML = `
          <div class="ps-error">
            ${ICONS.error}
            <div class="ps-error-title">Connection Failed</div>
            <div class="ps-muted">Could not reach the backend at <strong>${escHtml(apiBase)}</strong> (${escHtml(error.message)}).</div>
            <button class="ps-btn-primary" id="ps-retry" type="button">Retry Scan</button>
          </div>
        `;
        shadowRoot.getElementById('ps-retry')?.addEventListener('click', () => runAnalysis(customText, contextOverride));
      }
    }
  }

  if (isPolicyPage()) {
    ensureUI(true);
  }

  chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request?.action === 'scan_now') {
      currentContextOverride = null;
      activeTab = 'overview';
      aiCache = null;
      qaHistory = [];
      ensureUI(true);
      openSidebar();
      runAnalysis();
      sendResponse({ status: 'started' });
      return false;
    }
    if (request?.action === 'scan_selection' && request.text) {
      currentContextOverride = null;
      activeTab = 'overview';
      ensureUI(true);
      openSidebar();
      runAnalysis(request.text);
      showToast('Scanning selected text');
      sendResponse({ status: 'started' });
      return false;
    }
    return false;
  });
})();
