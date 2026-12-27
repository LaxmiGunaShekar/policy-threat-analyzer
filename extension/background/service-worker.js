// Policy Safeguard v3.0 — MV3 Service Worker
// Stateless/ephemeral-safe: persists all data in chrome.storage.local.

const DEFAULT_API_BASE = 'http://localhost:8000';
const HISTORY_KEY = 'ps_scan_history';
const SETTINGS_KEY = 'ps_settings';
const MENU_ID = 'ps-analyze-selection';

chrome.runtime.onInstalled.addListener(async () => {
  try {
    const existing = await chrome.storage.local.get(SETTINGS_KEY);
    if (!existing[SETTINGS_KEY]) {
      await chrome.storage.local.set({ [SETTINGS_KEY]: { apiBase: DEFAULT_API_BASE } });
    }
    chrome.contextMenus.removeAll(() => {
      chrome.contextMenus.create({
        id: MENU_ID,
        title: 'Analyze selected policy text with Policy Safeguard',
        contexts: ['selection'],
      });
    });
  } catch (err) {
    console.error('[PolicySafeguard SW] onInstalled error:', err);
  }
});

// Right-click context menu handler — sends selection to content script (with toast confirmation)
chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  if (info.menuItemId !== MENU_ID || !tab?.id || !info.selectionText) return;
  try {
    await chrome.tabs.sendMessage(tab.id, {
      action: 'scan_selection',
      text: info.selectionText,
    });
  } catch (err) {
    console.warn('[PolicySafeguard SW] Could not send selection to tab:', err?.message);
    await chrome.action.setBadgeText({ text: '!', tabId: tab.id });
    await chrome.action.setBadgeBackgroundColor({ color: '#ef4444', tabId: tab.id });
  }
});

// Messages from content script / popup
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  (async () => {
    try {
      if (message?.action === 'update_badge' && sender.tab?.id) {
        const score = Number(message.score);
        const level = message.level || 'safe';
        const badgeText = Number.isFinite(score) ? String(score) : '';
        const color =
          level === 'dangerous' ? '#dc2626' : level === 'caution' ? '#d97706' : '#059669';
        await chrome.action.setBadgeText({ text: badgeText, tabId: sender.tab.id });
        await chrome.action.setBadgeBackgroundColor({ color, tabId: sender.tab.id });
        sendResponse({ ok: true });
        return;
      }

      if (message?.action === 'save_scan') {
        const record = message.record;
        if (!record?.domain) {
          sendResponse({ ok: false });
          return;
        }
        const stored = await chrome.storage.local.get(HISTORY_KEY);
        const history = stored[HISTORY_KEY] || {};
        const prev = history[record.domain] || null;

        history[record.domain] = {
          domain: record.domain,
          url: record.url,
          score: record.score,
          level: record.level,
          context: record.context,
          contextLabel: record.contextLabel,
          red: record.red,
          yellow: record.yellow,
          green: record.green,
          timestamp: Date.now(),
          previousScore: prev ? prev.score : null,
          previousTimestamp: prev ? prev.timestamp : null,
        };

        // Keep the 40 most recent domains
        const entries = Object.values(history).sort((a, b) => b.timestamp - a.timestamp).slice(0, 40);
        const trimmed = {};
        for (const e of entries) trimmed[e.domain] = e;

        await chrome.storage.local.set({ [HISTORY_KEY]: trimmed });
        sendResponse({
          ok: true,
          diff: prev ? record.score - prev.score : null,
          previousScore: prev ? prev.score : null,
          previousTimestamp: prev ? prev.timestamp : null,
        });
        return;
      }

      if (message?.action === 'get_settings') {
        const stored = await chrome.storage.local.get(SETTINGS_KEY);
        sendResponse({ apiBase: stored[SETTINGS_KEY]?.apiBase || DEFAULT_API_BASE });
        return;
      }

      sendResponse({ ok: false, error: 'Unknown action' });
    } catch (err) {
      console.error('[PolicySafeguard SW] Message error:', err);
      sendResponse({ ok: false, error: err?.message || 'Internal error' });
    }
  })();
  return true; // keep message channel open for async response
});
