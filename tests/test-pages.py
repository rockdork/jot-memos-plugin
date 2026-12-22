#!/usr/bin/env python3
"""Headless Chrome regression for Jot Memos for Mira pages.

Stubs `space.storage` in memory, drives the real pages, prints PASS/FAIL.
Usage: python3 tests/test-pages.py   (needs Google Chrome; override CHROME_BIN)
"""
import html
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN_VERSION = json.load(open(os.path.join(ROOT, "plugin.json"), encoding="utf-8"))["version"]
UI = os.path.join(ROOT, "pro.mira", "ui")
CHROME = os.environ.get(
    "CHROME_BIN",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
)

STUB = """
<script>
window.__errors = [];
window.addEventListener('error', function(e){ window.__errors.push(String(e.message||e.error)); });
window.addEventListener('unhandledrejection', function(e){ window.__errors.push('rejection:'+String(e.reason && e.reason.message || e.reason)); });
window.__store = new Map(Object.entries(%s));
window.__toasts = [];
window.__downloads = [];
window.__sessionCalls = [];
window.__sessionBound = !window.__store.has('__unbound');
window.__sessionError = null;
var __origClick = HTMLAnchorElement.prototype.click;
HTMLAnchorElement.prototype.click = function(){ if (this.download) { window.__downloads.push({ name: this.download }); return; } return __origClick.apply(this, arguments); };
window.space = {
  storage: {
    get: async function(k){ return window.__store.has(k) ? window.__store.get(k) : null; },
    set: async function(k, v){ window.__store.set(k, v); return { ok: true }; },
    remove: async function(k){ window.__store.delete(k); return { ok: true }; },
    keys: async function(){ return Array.from(window.__store.keys()); }
  },
  ui: { toast: function(t){ window.__toasts.push(t); }, title: function(){} },
  session: {
    bound: function(){ return window.__sessionBound; },
    send: async function(id, sel){
      if (window.__sessionError) { const e = new Error('stub'); e.code = window.__sessionError; throw e; }
      window.__sessionCalls.push({ id: id, selection: sel });
      return { ok: true };
    }
  }
};
</script>
"""

WRAP = """
window.addEventListener('load', async function(){
  const log = [];
  const errors = window.__errors;
  function assert(name, cond, extra){ log.push((cond ? 'PASS ' : 'FAIL ') + name + (extra ? ' :: ' + extra : '')); }
  const wait = (ms) => new Promise(r => setTimeout(r, ms));
  const q = (s) => document.querySelector(s);
  const qa = (s) => Array.from(document.querySelectorAll(s));
  function typeInto(input, text){ input.value = text; input.dispatchEvent(new Event('input', { bubbles: true })); }
  function press(el, key, opts){ el.dispatchEvent(new KeyboardEvent('keydown', Object.assign({ key: key, bubbles: true, cancelable: true }, opts || {}))); }
  try {
%s
  } catch (e) { log.push('EXCEPTION ' + (e && e.stack || e)); }
  const pre = document.createElement('pre');
  pre.id = 'results';
  pre.textContent = '@@' + log.join('\\n') + '\\nerrors=' + JSON.stringify(errors) + '\\ntoasts=' + JSON.stringify(window.__toasts) + '\\n@@';
  document.body.appendChild(pre);
});
"""

APP_CORE = r"""
    await wait(400);
    assert('init loaded', !!window.__GM_APP__);
    assert('empty state', !!q('.gm-empty-title'), q('.gm-empty-title') && q('.gm-empty-title').textContent);

    const cap = q('.gm-capture-input');
    const cardMenu = async (card, label) => {
      const more = card.querySelector('button[aria-label="更多操作"]');
      if (!more) throw new Error('no card more button');
      more.click();
      await wait(60);
      const menu = q('.gm-card-menu');
      if (!menu) throw new Error('no card menu');
      return Array.from(menu.querySelectorAll('.gm-more-item')).find((b) => b.textContent.trim() === label);
    };
    const setCap = async (v) => {
      cap.value = v;
      cap.dispatchEvent(new Event('input', { bubbles: true }));
      await wait(40);
    };
    q('button[aria-label="无序列表"]').click();
    await wait(60);
    assert('ul button works on empty editor', cap.value === '- ', 'value=' + JSON.stringify(cap.value));
    assert('ul caret after prefix', cap.selectionStart === 2 && cap.selectionEnd === 2, 'sel=' + cap.selectionStart + ',' + cap.selectionEnd);
    await setCap('条目一');
    const olBtn = q('button[aria-label="有序列表"]');
    const ulBtn = q('button[aria-label="无序列表"]');
    ulBtn.click();
    await wait(60);
    assert('ul adds prefix', cap.value === '- 条目一', 'value=' + JSON.stringify(cap.value));
    ulBtn.click();
    await wait(60);
    assert('ul toggles off', cap.value === '条目一', 'value=' + JSON.stringify(cap.value));
    olBtn.click();
    await wait(60);
    assert('ol adds prefix', cap.value === '1. 条目一', 'value=' + JSON.stringify(cap.value));
    olBtn.click();
    await wait(60);
    assert('ol toggles off', cap.value === '条目一', 'value=' + JSON.stringify(cap.value));
    await setCap('');
    olBtn.click();
    await wait(60);
    assert('ol button works on empty editor', cap.value === '1. ', 'value=' + JSON.stringify(cap.value));
    await setCap('');
    typeInto(cap, '第一条 #测试 **重点**');
    press(cap, 'Enter');
    await wait(250);
    const allMemos = () => Array.from(window.__store.entries()).filter(([k]) => k.indexOf('jot-memos:memo:') === 0).map(([, v]) => v);
    assert('memo saved to storage', allMemos().length === 1);
    assert('card rendered', qa('.gm-card').length === 1, 'cards=' + qa('.gm-card').length);
    assert('light card is white', getComputedStyle(qa('.gm-card')[0]).backgroundColor === 'rgb(255, 255, 255)', getComputedStyle(qa('.gm-card')[0]).backgroundColor);
    assert('tag highlighted', !!q('.gm-inline-tag') && q('.gm-inline-tag').textContent === '#测试');
    assert('bold rendered', !!q('.gm-card-text strong') && q('.gm-card-text strong').textContent === '重点');
    assert('count updated', q('.gm-count').textContent.indexOf('1') === 0, q('.gm-count').textContent);

    typeInto(cap, '#工作 第二条\n- [ ] 待办');
    press(cap, 'Enter');
    await wait(250);
    assert('two cards', qa('.gm-card').length === 2, 'cards=' + qa('.gm-card').length);

    const box = q('.gm-md-task-box');
    assert('task box present', !!box);
    box.click();
    await wait(250);
    assert('task toggled in storage', allMemos().some(m => (m.body || '').indexOf('[x] 待办') >= 0), JSON.stringify(allMemos().map(m => m.body)));

    const card1 = qa('.gm-card').find(c => c.textContent.indexOf('第一条') >= 0);
    assert('card shows pin, archive, send and more outside menu', card1.querySelectorAll('.gm-card-actions button').length === 4, 'n=' + card1.querySelectorAll('.gm-card-actions button').length);
    const pinBtn = card1.querySelector('button[aria-label="置顶"]');
    assert('pin button outside menu', !!pinBtn);
    pinBtn.click();
    await wait(250);
    assert('pinned in storage', allMemos().some(m => m.pinned === true && m.body.indexOf('第一条') >= 0));
    assert('pinned card sorted first', qa('.gm-card')[0].textContent.indexOf('第一条') >= 0);

    q('button[aria-label="搜索小记"]').click();
    await wait(50);
    const si = q('.gm-search-input');
    typeInto(si, '工作');
    await wait(100);
    assert('search filters to 1', qa('.gm-card').length === 1, 'cards=' + qa('.gm-card').length);
    typeInto(si, '');
    await wait(100);
    assert('search cleared shows 2', qa('.gm-card').length === 2, 'cards=' + qa('.gm-card').length);
    q('button[aria-label="搜索小记"]').click();
    await wait(50);

    const card2 = qa('.gm-card').find(c => c.textContent.indexOf('第二条') >= 0);
    assert('archive button outside menu', !!card2.querySelector('button[aria-label="归档"]'));
    card2.querySelector('button[aria-label="归档"]').click();
    await wait(250);
    assert('archived in storage', allMemos().some(m => m.archived === true && m.body.indexOf('第二条') >= 0));
    assert('active list now 1', qa('.gm-card').length === 1, 'cards=' + qa('.gm-card').length);
    q('.gm-actions button[aria-label="查看归档"]').click();
    await wait(100);
    assert('archive view shows 1', qa('.gm-card').length === 1, 'cards=' + qa('.gm-card').length);
    qa('.gm-card')[0].querySelector('button[aria-label="取消归档"]').click();
    await wait(250);
    assert('unarchived', allMemos().every(m => m.archived !== true));
    q('.gm-actions button[aria-label="返回小记"]').click();
    await wait(100);
    assert('back to active 2', qa('.gm-card').length === 2, 'cards=' + qa('.gm-card').length);

    const editCard = qa('.gm-card').find(c => c.textContent.indexOf('第二条') >= 0);
    editCard.dispatchEvent(new MouseEvent('dblclick', { bubbles: true }));
    await wait(100);
    const editInput = q('.gm-card-editor-input');
    assert('editor opened', !!editInput);
    typeInto(editInput, '#工作 第二条已改');
    press(editInput, 'Enter');
    await wait(300);
    assert('body updated', allMemos().some(m => m.body === '#工作 第二条已改'), JSON.stringify(allMemos().map(m => m.body)));

    (await cardMenu(qa('.gm-card')[0], '分享')).click();
    await wait(200);
    assert('share modal open', !!q('.gm-share-modal'));
    const shareX = q('.gm-share-modal .gm-modal-x');
    assert('share close button exists', !!shareX, 'no close button');
    shareX.click();
    await wait(80);
    assert('share close button works', !q('.gm-share-modal'));
    (await cardMenu(qa('.gm-card')[0], '分享')).click();
    await wait(200);
    const canvas = q('.gm-share-canvas');
    assert('share canvas 1080', canvas && canvas.width === 1080, canvas && (canvas.width + 'x' + canvas.height));
    const tpls = qa('.gm-share-tpl');
    assert('4 templates', tpls.length === 4, 'n=' + tpls.length);
    if (tpls[1]) { tpls[1].click(); await wait(150); }
    const savedSettings = window.__store.get('jot-memos:settings');
    assert('template saved', savedSettings && savedSettings.shareTemplate === 'warm', JSON.stringify(savedSettings));
    press(document, 'Escape');
    await wait(100);
    assert('share modal closed', !q('.gm-share-modal'));

    q('button[aria-label="更多"]').click();
    await wait(50);
    assert('more menu open', q('.gm-more-menu').classList.contains('is-open'));
    const shortcutItem = qa('.gm-more-item').find(b => b.textContent.indexOf('快捷键') >= 0);
    shortcutItem.click();
    await wait(100);
    assert('shortcuts modal open', !!q('.gm-shortcuts-modal'));
    press(document, 'Escape');
    await wait(100);
    assert('shortcuts modal closed', !q('.gm-shortcuts-modal'));

    const delCard = qa('.gm-card')[0];
    (await cardMenu(delCard, '删除')).click();
    await wait(100);
    assert('confirm modal open', !!q('.gm-confirm-modal'));
    q('.gm-confirm-modal .mod-warning').click();
    await wait(300);
    assert('memo deleted', allMemos().length === 1, 'n=' + allMemos().length);
    assert('card count 1 after delete', qa('.gm-card').length === 1, 'cards=' + qa('.gm-card').length);
    assert('undo bar shown', !!q('.gm-undo-bar'));
    q('.gm-undo-btn').click();
    await wait(300);
    assert('undo restores memo', allMemos().length === 2 && qa('.gm-card').length === 2, 'n=' + allMemos().length + ' cards=' + qa('.gm-card').length);
    assert('undo bar gone after undo', !q('.gm-undo-bar'));
    const delCard2 = qa('.gm-card')[0];
    (await cardMenu(delCard2, '删除')).click();
    await wait(100);
    q('.gm-confirm-modal .mod-warning').click();
    await wait(6000);
    assert('delete persists after undo window', allMemos().length === 1 && !q('.gm-undo-bar'), 'n=' + allMemos().length + ' bar=' + !!q('.gm-undo-bar'));

    const manyLines = Array.from({ length: 12 }, (_, i) => '第' + (i + 1) + '行').join('\n');
    cap.value = manyLines;
    cap.setSelectionRange(manyLines.length, manyLines.length);
    cap.dispatchEvent(new Event('input', { bubbles: true }));
    await wait(100);
    assert('capture overflows with many lines', cap.scrollHeight > cap.clientHeight, 'sh=' + cap.scrollHeight + ' ch=' + cap.clientHeight);
    assert('capture auto-scrolls caret into view', cap.scrollTop > 0, 'scrollTop=' + cap.scrollTop);
    const capBack = q('.gm-editor-backdrop');
    assert('capture backdrop follows scroll', capBack && Math.abs(capBack.scrollTop - cap.scrollTop) <= 1, 'bd=' + (capBack && capBack.scrollTop) + ' ta=' + cap.scrollTop);
    cap.value = '';
    cap.dispatchEvent(new Event('input', { bubbles: true }));
    await wait(80);

    typeInto(q('.gm-capture-input'), '草稿内容');
    await wait(500);
    assert('draft saved', window.__store.get('jot-memos:draft') === '草稿内容', JSON.stringify(window.__store.get('jot-memos:draft')));
"""

APP_EXTRA = r"""
    await wait(500);
    assert('backup nudge shown when never backed up', !!q('.gm-backup-nudge'));
    q('.gm-backup-nudge-close').click();
    await wait(200);
    assert('backup nudge dismissed', !q('.gm-backup-nudge'));
    const stN = window.__store.get('jot-memos:settings');
    assert('backup snooze saved', stN && stN.backupSnoozedUntil > Date.now(), JSON.stringify(stN));
    const longCard = qa('.gm-card').find(c => c.textContent.indexOf('第1行') >= 0);
    assert('long card collapsed by default', longCard && longCard.classList.contains('is-collapsed'), longCard && longCard.className);
    const expandBtn = longCard && longCard.querySelector('.gm-card-expand');
    assert('expand button exists', !!expandBtn);
    expandBtn.click();
    await wait(120);
    const longCard2 = qa('.gm-card').find(c => c.textContent.indexOf('第1行') >= 0);
    assert('expanded after click', longCard2.classList.contains('is-expanded'), longCard2.className);
    longCard2.querySelector('.gm-card-collapse').click();
    await wait(120);
    const longCard3 = qa('.gm-card').find(c => c.textContent.indexOf('第1行') >= 0);
    assert('collapsed again', longCard3.classList.contains('is-collapsed'), longCard3.className);

    q('button[aria-label="更多"]').click();
    await wait(60);
    qa('.gm-more-item').find(b => b.textContent.indexOf('默认全文') >= 0).click();
    await wait(300);
    const longCard4 = qa('.gm-card').find(c => c.textContent.indexOf('第1行') >= 0);
    assert('default full text expands long card', longCard4.classList.contains('is-expanded'), longCard4.className);
    const st = window.__store.get('jot-memos:settings');
    assert('defaultFullText saved', st && st.defaultFullText === true, JSON.stringify(st));

    const cap = q('.gm-capture-input');
    cap.value = '写点东西 #测';
    cap.dispatchEvent(new Event('input', { bubbles: true }));
    cap.setSelectionRange(cap.value.length, cap.value.length);
    cap.dispatchEvent(new Event('click', { bubbles: true }));
    await wait(120);
    const pop = document.querySelector('.gm-tag-pop');
    assert('tag popup shown', pop && pop.style.display !== 'none' && pop.textContent.indexOf('测试') >= 0, pop && pop.textContent);
    press(cap, 'Enter');
    await wait(120);
    assert('tag completed', cap.value === '写点东西 #测试 ', JSON.stringify(cap.value));

    const normalCard = qa('.gm-card').find(c => c.textContent.indexOf('普通小记') >= 0);
    normalCard.querySelector('button[aria-label="更多操作"]').click();
    await wait(60);
    const delItem = qa('.gm-card-menu .gm-more-item').find((b) => b.textContent.trim() === '删除');
    assert('delete item in card menu', !!delItem);
    delItem.click();
    await wait(100);
    q('.gm-confirm-modal .gm-confirm-cancel').click();
    await wait(150);
    assert('cancel keeps memo', !!qa('.gm-card').find(c => c.textContent.indexOf('普通小记') >= 0));

    const hoverCard = qa('.gm-card').find(c => c.textContent.indexOf('普通小记') >= 0);
    hoverCard.querySelector('button[aria-label="更多操作"]').click();
    await wait(60);
    const hoverMenu = q('.gm-card-menu');
    assert('card menu opens before hover-close test', !!hoverMenu);
    hoverMenu.dispatchEvent(new MouseEvent('mouseleave'));
    await wait(320);
    assert('card menu closes after pointer leaves', !q('.gm-card-menu'));

    hoverCard.querySelector('button[aria-label="更多操作"]').click();
    await wait(60);
    const editItem = qa('.gm-card-menu .gm-more-item').find((b) => b.textContent.trim() === '编辑');
    assert('edit item in card menu', !!editItem);
    editItem.click();
    await wait(180);
    const editInput = q('.gm-card-editor-input');
    assert('edit menu opens editor', !!editInput && editInput.value.indexOf('普通小记') >= 0, editInput && editInput.value);
    assert('card menu closed after edit', !q('.gm-card-menu'));
    const cancelEditBtn = qa('.gm-edit-btn').find((b) => b.textContent.trim() === '取消');
    cancelEditBtn.click();
    await wait(120);
    assert('cancel closes editor', !q('.gm-card-editor-input'));
"""

APP_FRESH_BACKUP = r"""
    await wait(400);
    assert('no nudge when backup is fresh', !q('.gm-backup-nudge'));
"""

CAPTURE_TEST = r"""
    await wait(400);
    const input = q('#qm-input');
    assert('title zh', q('#qm-title').textContent === '记一条', q('#qm-title').textContent);
    assert('saved arrow icon', q('#qm-save').innerHTML.indexOf('<svg') >= 0);
    input.value = '弹层速记 #灵感';
    input.dispatchEvent(new Event('input', { bubbles: true }));
    await wait(450);
    assert('draft saved', window.__store.get('jot-memos:draft:capture') === '弹层速记 #灵感', JSON.stringify(window.__store.get('jot-memos:draft:capture')));
    assert('app draft key untouched', !window.__store.has('jot-memos:draft'));
    assert('save button active', q('#qm-save').classList.contains('has-value'));
    press(input, 'Enter');
    await wait(300);
    const memos = Array.from(window.__store.entries()).filter(([k]) => k.indexOf('jot-memos:memo:') === 0).map(([, v]) => v);
    assert('memo stored', memos.length === 1 && memos[0].body === '弹层速记 #灵感', JSON.stringify(memos));
    assert('input cleared', input.value === '');
    assert('draft cleared', window.__store.get('jot-memos:draft:capture') === '', JSON.stringify(window.__store.get('jot-memos:draft:capture')));
    assert('recent shown', !!q('.qm-recent-card'), q('.qm-recent') && q('.qm-recent').textContent.slice(0, 40));
    assert('saved toast', window.__toasts.indexOf('已记下') >= 0, JSON.stringify(window.__toasts));
    input.value = '#灵';
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.setSelectionRange(3, 3);
    await wait(150);
    const tpop = document.querySelector('.qm-tag-pop');
    assert('capture tag popup shown', tpop && tpop.style.display !== 'none' && tpop.textContent.indexOf('灵感') >= 0, tpop && tpop.textContent);
    press(input, 'Enter');
    await wait(150);
    assert('capture tag completed', input.value === '#灵感 ', JSON.stringify(input.value));
    const memosAfterPick = Array.from(window.__store.entries()).filter(([k]) => k.indexOf('jot-memos:memo:') === 0);
    assert('tag pick did not save memo', memosAfterPick.length === 1, 'n=' + memosAfterPick.length);
    input.value = 'x'; input.dispatchEvent(new Event('input', { bubbles: true }));
    press(input, 'Enter', { shiftKey: true });
    await wait(200);
    const memos2 = Array.from(window.__store.entries()).filter(([k]) => k.indexOf('jot-memos:memo:') === 0);
    assert('shift+enter does not save', memos2.length === 1, 'n=' + memos2.length);
"""

SETTINGS_TEST = r"""
    await wait(500);
    assert('rendered h1 zh', q('.st-h1') && q('.st-h1').textContent === '小记设置', q('.st-h1') && q('.st-h1').textContent);
    assert('settings version shown', q('.st-foot') && q('.st-foot').textContent.indexOf('v' + window.__pluginVersion) >= 0, q('.st-foot') && q('.st-foot').textContent);
    assert('3 selects', qa('select.st-select').length === 3, 'n=' + qa('select.st-select').length);
    assert('default language auto', qa('select.st-select')[0].value === 'auto');
    assert('never-backed-up status is warn', q('.st-backup-status') && q('.st-backup-status').classList.contains('is-warn'), q('.st-backup-status') && q('.st-backup-status').textContent);

    const sel = qa('select.st-select')[0];
    sel.value = 'en'; sel.dispatchEvent(new Event('change', { bubbles: true }));
    await wait(300);
    assert('ui switched to en', q('.st-h1') && q('.st-h1').textContent === 'Jot Memos settings', q('.st-h1') && q('.st-h1').textContent);
    const st = window.__store.get('jot-memos:settings');
    assert('language saved', st && st.language === 'en', JSON.stringify(st));

    const btns = qa('button.st-btn');
    btns.find(b => /Export JSON/.test(b.textContent)).click(); await wait(100);
    btns.find(b => /Export Markdown/.test(b.textContent)).click(); await wait(100);
    assert('2 downloads triggered', window.__downloads.length === 2, JSON.stringify(window.__downloads.map(d => d.name)));
    assert('export toast', window.__toasts.some(t => /Exported 2 memos/.test(t)), JSON.stringify(window.__toasts));
    assert('json download named', window.__downloads[0] && /jot-memos-backup-.*\.json/.test(window.__downloads[0].name), window.__downloads[0] && window.__downloads[0].name);
    assert('md download named', window.__downloads[1] && /jot-memos-backup-.*\.md/.test(window.__downloads[1].name), window.__downloads[1] && window.__downloads[1].name);
    const stAfterExport = window.__store.get('jot-memos:settings');
    assert('lastBackupAt saved', stAfterExport && typeof stAfterExport.lastBackupAt === 'number' && stAfterExport.lastBackupAt > 0, JSON.stringify(stAfterExport));
    assert('status fresh after export', q('.st-backup-status') && !q('.st-backup-status').classList.contains('is-warn'), q('.st-backup-status') && q('.st-backup-status').textContent);

    const paste = q('.st-paste');
    const importBtn = qa('button.st-btn').find(b => /Import text/.test(b.textContent));
    const memosNow = () => Array.from(window.__store.entries()).filter(([k]) => k.indexOf('jot-memos:memo:') === 0).map(([, v]) => v);
    paste.value = JSON.stringify({ app: 'jot-memos', format: 1, memos: [
      { createdMs: 1766000000000, body: '导入的一条 #测试', pinned: true, archived: false },
      { createdMs: 1766000000001, body: '第二条导入', pinned: false, archived: false }
    ]});
    importBtn.click(); await wait(400);
    assert('imported 2 memos', memosNow().length === 4, 'n=' + memosNow().length);
    assert('import kept pinned', memosNow().some(m => m.pinned === true && m.body === '导入的一条 #测试'));
    assert('import toast', window.__toasts.some(t => /Imported 2/.test(t)), JSON.stringify(window.__toasts));

    paste.value = '<!-- memo:{"createdMs":1766000000009,"pinned":false,"archived":false} -->\n来自 Markdown 的一条 #备份\n';
    importBtn.click(); await wait(400);
    assert('md import added 1', memosNow().length === 5 && memosNow().some(m => m.body === '来自 Markdown 的一条 #备份'), 'n=' + memosNow().length);
    importBtn.click(); await wait(300);
    assert('duplicate skipped', memosNow().length === 5, 'n=' + memosNow().length);
    paste.value = 'not a backup';
    importBtn.click(); await wait(200);
    assert('bad input toast', window.__toasts.some(t => /No importable memos/.test(t)), JSON.stringify(window.__toasts));

    const sel2 = qa('select.st-select')[1];
    sel2.value = 'full'; sel2.dispatchEvent(new Event('change', { bubbles: true }));
    await wait(200);
    assert('defaultFullText saved', window.__store.get('jot-memos:settings').defaultFullText === true, JSON.stringify(window.__store.get('jot-memos:settings')));
    assert('lastBackupAt kept after later save', window.__store.get('jot-memos:settings').lastBackupAt > 0, JSON.stringify(window.__store.get('jot-memos:settings')));
"""


SETTINGS_EMPTY = r"""
    await wait(400);
    const status = q('.st-backup-status');
    assert('empty library status is neutral', status && !status.classList.contains('is-warn'), status && status.className);
    assert('empty library status copy', status && status.textContent.indexOf('暂无小记') >= 0, status && status.textContent);
    const btns = qa('button.st-btn');
    btns.find(b => /导出 JSON/.test(b.textContent)).click(); await wait(120);
    assert('no download when empty', window.__downloads.length === 0, JSON.stringify(window.__downloads));
    assert('empty export toast', window.__toasts.some(t => /还没有小记可导出/.test(t)), JSON.stringify(window.__toasts));
    const st = window.__store.get('jot-memos:settings');
    assert('empty export does not mark backed up', !st || !st.lastBackupAt, JSON.stringify(st));
"""

SEND_TEST = r"""
    await wait(350);
    const toggleBtn = q('.gm-actions button[aria-label="发给智能体"]');
    assert('send button visible when bound', !!toggleBtn && getComputedStyle(toggleBtn).display !== 'none');
    assert('send bar hidden initially', q('.gm-send-bar').style.display === 'none');
    toggleBtn.click();
    await wait(100);
    let boxes = qa('.gm-card-check');
    assert('send mode shows checkboxes for active memos', boxes.length === 3, boxes.length);
    assert('send mode hides card action buttons', getComputedStyle(q('.gm-card-actions')).display === 'none');
    assert('send bar visible in send mode', q('.gm-send-bar').style.display !== 'none');
    assert('send submit disabled initially', q('.gm-send-submit').disabled === true);
    boxes[0].click(); boxes[2].click();
    await wait(30);
    assert('send selection enables submit', q('.gm-send-submit').disabled === false);
    assert('send submit counts selection', /2/.test(q('.gm-send-submit').textContent), q('.gm-send-submit').textContent);
    assert('send selected card class', qa('.gm-card.is-selected').length === 2);
    assert('send count shows chars', /已选 2 条/.test(q('.gm-send-count').textContent) && /\/ 4000/.test(q('.gm-send-count').textContent), q('.gm-send-count').textContent);
    q('.gm-send-submit').click();
    await wait(120);
    assert('send uses prompt id', window.__sessionCalls.length === 1 && window.__sessionCalls[0].id === 'send-memos', JSON.stringify(window.__sessionCalls));
    const sent = window.__sessionCalls[0] && window.__sessionCalls[0].selection || '';
    assert('send joins selected bodies', sent.indexOf('置顶小记') >= 0 && sent.indexOf('第二条小记') >= 0 && sent.indexOf('\n\n') >= 0, sent.slice(0, 80));
    assert('send skips unselected long memo', sent.indexOf('超长') < 0);
    assert('send toast after send', window.__toasts.some(t => /已发送到当前会话/.test(t)), JSON.stringify(window.__toasts));
    assert('send exits selection mode after send', q('.gm-send-bar').style.display === 'none' && qa('.gm-card-check').length === 0);

    q('.gm-actions button[aria-label="发给智能体"]').click();
    await wait(80);
    boxes = qa('.gm-card-check');
    boxes[1].click();
    await wait(30);
    assert('send blocks over 4000 chars', q('.gm-send-submit').disabled === true && /4000/.test(q('.gm-send-warn').textContent), q('.gm-send-warn').textContent);
    q('.gm-send-submit').click();
    await wait(60);
    assert('send does not send over limit', window.__sessionCalls.length === 1);
    boxes[1].click();
    await wait(20);
    qa('.gm-card')[0].click();
    await wait(20);
    assert('clicking card toggles selection', qa('.gm-card-check:checked').length === 1);
    assert('card click does not open editor in send mode', !q('.gm-card-editor-input'));
    q('.gm-send-cancel').click();
    await wait(60);
    assert('send cancel exits selection mode', q('.gm-send-bar').style.display === 'none' && qa('.gm-card.is-selectable').length === 0);

    q('.gm-actions button[aria-label="发给智能体"]').click();
    await wait(80);
    qa('.gm-card-check')[0].click();
    await wait(20);
    window.__sessionError = 'not_granted';
    q('.gm-send-submit').click();
    await wait(100);
    assert('send maps permission error', window.__sessionCalls.length === 1 && window.__toasts.some(t => /权限/.test(t)), JSON.stringify(window.__toasts));
    window.__sessionError = null;
    assert('send keeps selection after failure', qa('.gm-card-check:checked').length === 1 && q('.gm-send-bar').style.display !== 'none');
    q('.gm-send-submit').click();
    await wait(120);
    assert('send retry succeeds', window.__sessionCalls.length === 2);

    q('.gm-actions button[aria-label="发给智能体"]').click();
    await wait(80);
    qa('.gm-card-check')[0].click();
    await wait(20);
    window.__sessionError = 'no_session';
    q('.gm-send-submit').click();
    await wait(100);
    assert('send no_session exits mode and hides button', q('.gm-send-bar').style.display === 'none' && q('.gm-actions button[aria-label="发给智能体"]').style.display === 'none');
"""

CARD_SEND_TEST = r"""
    await wait(350);
    const cards = qa('.gm-card');
    assert('each active card has single send action', cards.length === 2 && cards.every(c => !!c.querySelector('button[aria-label="发送智能体"]')));
    const shortCard = cards.find(c => c.textContent.indexOf('第一条小记') >= 0);
    const longCard = cards.find(c => c.textContent.indexOf('超长') >= 0);
    shortCard.querySelector('button[aria-label="发送智能体"]').click();
    await wait(100);
    assert('single card send uses prompt id', window.__sessionCalls.length === 1 && window.__sessionCalls[0].id === 'send-memos', JSON.stringify(window.__sessionCalls));
    assert('single card sends only its body', window.__sessionCalls[0].selection === '第一条小记 #测试', window.__sessionCalls[0].selection);
    assert('single card send toast', window.__toasts.some(t => /已发送到当前会话/.test(t)), JSON.stringify(window.__toasts));
    assert('single card send stays in normal mode', qa('.gm-card-check').length === 0 && q('.gm-send-bar').style.display === 'none');
    longCard.querySelector('button[aria-label="发送智能体"]').click();
    await wait(80);
    assert('single card blocks over 4000 chars', window.__sessionCalls.length === 1 && window.__toasts.some(t => /4000/.test(t)), JSON.stringify(window.__toasts));
    q('.gm-actions button[aria-label="发给智能体"]').click();
    await wait(80);
    assert('send mode hides per-card send', qa('button[aria-label="发送智能体"]').length === 0);
    q('.gm-send-cancel').click();
    await wait(60);
    q('.gm-actions button[aria-label="查看归档"]').click();
    await wait(100);
    assert('archived cards have no send action', qa('.gm-card button[aria-label="发送智能体"]').length === 0 && qa('.gm-card').length === 1);
"""

SEND_UNBOUND = r"""
    await wait(350);
    const sendBtn = q('.gm-actions button[aria-label="发给智能体"]');
    assert('unbound hides send button', !!sendBtn && sendBtn.style.display === 'none');
    assert('unbound still shows memos', qa('.gm-card').length === 1, qa('.gm-card').length);
    assert('unbound has no checkboxes', qa('.gm-card-check').length === 0);
    assert('unbound send bar hidden', q('.gm-send-bar').style.display === 'none');
    assert('unbound no send calls', window.__sessionCalls.length === 0);
    assert('unbound hides per-card send', qa('.gm-card button[aria-label="发送智能体"]').length === 0);
"""

TAG_MANAGE_TEST = r"""
    await wait(350);
    const tagArrow = q('.gm-tagbar button[aria-label="全部标签"]');
    assert('tag dropdown arrow always visible', !!tagArrow && getComputedStyle(tagArrow).display !== 'none');
    assert('no separate tag manage button', !q('.gm-tagbar button[aria-label="管理标签"]'));
    tagArrow.click();
    await wait(80);
    let menu = q('.gm-tag-menu');
    assert('tag menu opens', menu && menu.classList.contains('is-open'));
    let rows = qa('.gm-tag-menu .gm-tag-row');
    assert('tag menu lists tags', rows.length === 2, rows.length);
    let workRow = rows.find(r => r.querySelector('.gm-tag-row-name').textContent === '#工作');
    assert('tag menu shows count', workRow && workRow.querySelector('.gm-tag-row-count').textContent === '2');
    workRow.querySelector('button[aria-label="编辑标签"]').click();
    await wait(80);
    const editInput = q('.gm-tag-edit-input');
    assert('tag rename modal prefilled', !!editInput && editInput.value === '工作', editInput && editInput.value);
    assert('tag menu closed before rename modal', !q('.gm-tag-menu.is-open'));
    editInput.value = '';
    q('.gm-tag-edit-save').click();
    await wait(40);
    assert('tag rename rejects empty name', !!q('.gm-tag-edit-error').textContent.trim() && !!q('.gm-tag-edit-input'));
    editInput.value = '#测试';
    q('.gm-tag-edit-save').click();
    await wait(220);
    assert('tag rename modal closes', !q('.gm-tag-edit-modal'));
    const memoA = window.__store.get('jot-memos:memo:a');
    const memoB = window.__store.get('jot-memos:memo:b');
    const memoC = window.__store.get('jot-memos:memo:c');
    assert('tag rename updates active memos', memoA.body === '第一条 #测试 #项目' && memoB.body === '第二条 #测试， 后面', JSON.stringify([memoA.body, memoB.body]));
    assert('tag rename updates archived memo', memoC.body === '归档 #测试', memoC.body);
    assert('tag rename updates tag bar', qa('.gm-tag-chip').some(c => c.textContent.indexOf('#测试') >= 0) && !qa('.gm-tag-chip').some(c => c.textContent.indexOf('#工作') >= 0));

    q('.gm-tagbar button[aria-label="全部标签"]').click();
    await wait(80);
    rows = qa('.gm-tag-menu .gm-tag-row');
    const testRow = rows.find(r => r.querySelector('.gm-tag-row-name').textContent === '#测试');
    assert('renamed tag appears in dropdown', !!testRow);
    testRow.querySelector('button[aria-label="删除标签"]').click();
    await wait(80);
    const confirm = q('.gm-confirm-modal');
    assert('tag delete shows confirm with total count', confirm && confirm.textContent.indexOf('删除标签 #测试') >= 0 && /3 条/.test(confirm.textContent), confirm && confirm.textContent);
    q('.gm-confirm-modal button.mod-warning').click();
    await wait(220);
    const afterA = window.__store.get('jot-memos:memo:a');
    const afterB = window.__store.get('jot-memos:memo:b');
    const afterC = window.__store.get('jot-memos:memo:c');
    assert('tag delete removes tag from active memos', afterA.body === '第一条 #项目' && afterB.body === '第二条， 后面', JSON.stringify([afterA.body, afterB.body]));
    assert('tag delete removes tag from archived memo', afterC.body === '归档', afterC.body);
    assert('tag delete keeps memos and removes chip', qa('.gm-card').length === 2 && !qa('.gm-tag-chip').some(c => c.textContent.indexOf('#测试') >= 0));

    q('.gm-tagbar button[aria-label="全部标签"]').click();
    await wait(80);
    rows = qa('.gm-tag-menu .gm-tag-row');
    assert('tag dropdown reflects deletion', rows.length === 1 && rows[0].querySelector('.gm-tag-row-name').textContent === '#项目', rows.map(r => r.textContent).join(','));
"""

LIST_MARK_TEST = r"""
    await wait(350);
    const rendered = q('.gm-md-marker');
    const renderedColor = getComputedStyle(rendered).color;
    q('.gm-card').dispatchEvent(new MouseEvent('dblclick', { bubbles: true }));
    await wait(150);
    const marks = qa('.gm-card-editor .gm-editor-list-mark');
    assert('ordered markers highlighted while editing', marks.length === 2, marks.length);
    assert('editor marker color matches rendered card', marks.every(m => getComputedStyle(m).color === renderedColor), marks.map(m => getComputedStyle(m).color).join(',') + ' vs ' + renderedColor);
    assert('editor marker fully opaque', marks.every(m => getComputedStyle(m).opacity === '1'));
"""

UNORDERED_TEST = r"""
    await wait(350);
    const uls = qa('.gm-md-ul-item');
    assert('unordered list rows rendered', uls.length === 2, uls.length);
    assert('unordered bullet uses styled dot', uls[0].querySelector('.gm-md-marker').textContent === '');
    assert('nested unordered item indented', uls[1].style.paddingLeft === '16px', uls[1].style.paddingLeft);
    assert('ordered marker still shows number', q('.gm-md-ol-item .gm-md-marker').textContent === '1.');
"""

TOOLTIP_TEST = r"""
    await wait(350);
    const searchBtn = q('.gm-actions button[aria-label="搜索小记"]');
    const archiveBtn = q('.gm-actions button[aria-label="查看归档"]');
    const moreBtn = q('.gm-actions button[aria-label="更多"]');
    assert('header search has tooltip', searchBtn && searchBtn.getAttribute('data-tip') === '搜索小记');
    assert('header archive has tooltip', archiveBtn && archiveBtn.getAttribute('data-tip') === '查看归档');
    assert('header more has tooltip', moreBtn && moreBtn.getAttribute('data-tip') === '更多');
    const pinBtn = q('.gm-card button[aria-label="置顶"]');
    const cardArchiveBtn = q('.gm-card button[aria-label="归档"]');
    const cardMoreBtn = q('.gm-card button[aria-label="更多操作"]');
    assert('card pin has tooltip', pinBtn && pinBtn.getAttribute('data-tip') === '置顶');
    assert('card archive has tooltip', cardArchiveBtn && cardArchiveBtn.getAttribute('data-tip') === '归档');
    assert('card more has tooltip', cardMoreBtn && cardMoreBtn.getAttribute('data-tip') === '更多操作');
    assert('format buttons have tooltip', qa('.gm-format-bar button').length >= 5 && qa('.gm-format-bar button').every(b => !!b.getAttribute('data-tip')));
    const tipContent = getComputedStyle(searchBtn, '::after').content;
    assert('tooltip bubble css renders label', tipContent.indexOf('搜索小记') >= 0, tipContent);
    assert('tooltip hidden until hover', getComputedStyle(searchBtn, '::after').opacity === '0');
    archiveBtn.click();
    await wait(200);
    assert('archive toggle updates tooltip', archiveBtn.getAttribute('data-tip') === '返回小记' && archiveBtn.getAttribute('aria-label') === '返回小记', archiveBtn.getAttribute('data-tip'));
    assert('card unarchive has tooltip', q('.gm-card button[aria-label="取消归档"]').getAttribute('data-tip') === '取消归档');
"""

SETTINGS_MODAL_TEST = r"""
    await wait(350);
    const openSettings = async () => {
      q('button[aria-label="更多"]').click();
      await wait(60);
      const item = qa('.gm-more-item').find(b => b.textContent.trim() === '设置');
      if (!item) throw new Error('no settings menu item');
      item.click();
      await wait(140);
    };
    await openSettings();
    assert('settings entry opens modal', !!q('.gm-settings-modal'));
    assert('modal version shown', q('.gm-set-about') && q('.gm-set-about').textContent.indexOf('v' + window.__pluginVersion) >= 0, q('.gm-set-about') && q('.gm-set-about').textContent);
    const selects = qa('.gm-settings-modal select');
    assert('settings modal has three selects', selects.length === 3, 'n=' + selects.length);
    selects[1].value = 'full';
    selects[1].dispatchEvent(new Event('change', { bubbles: true }));
    await wait(220);
    const st1 = window.__store.get('jot-memos:settings');
    assert('display setting saves from modal', st1 && st1.defaultFullText === true, JSON.stringify(st1));
    assert('modal stays open after display change', !!q('.gm-settings-modal'));
    selects[2].value = 'mint';
    selects[2].dispatchEvent(new Event('change', { bubbles: true }));
    await wait(160);
    const st2 = window.__store.get('jot-memos:settings');
    assert('share template saves from modal', st2 && st2.shareTemplate === 'mint', JSON.stringify(st2));
    const exportBtn = qa('.gm-settings-modal button').find(b => b.textContent.trim() === '导出 JSON');
    exportBtn.click();
    await wait(260);
    const st3 = window.__store.get('jot-memos:settings');
    assert('export from modal downloads json', window.__downloads.some(d => /\.json$/.test(d.name)), JSON.stringify(window.__downloads));
    assert('export from modal marks backup', st3 && st3.lastBackupAt > 0, JSON.stringify(st3));
    const paste = q('.gm-set-paste');
    paste.value = '<!-- memo:{"createdMs":1766010000000,"pinned":false,"archived":false} -->\n原有小记 #测试\n\n<!-- memo:{"createdMs":1766011000000,"pinned":false,"archived":false} -->\n导入的新小记 #导入\n';
    const importBtn = qa('.gm-settings-modal button').find(b => b.textContent.trim() === '从文本导入');
    importBtn.click();
    await wait(400);
    const memos = () => Array.from(window.__store.entries()).filter(([k]) => k.indexOf('jot-memos:memo:') === 0).map(([, v]) => v);
    assert('import adds new and skips duplicate', memos().length === 2 && memos().some(m => m.body === '导入的新小记 #导入'), 'n=' + memos().length);
    assert('imported memo rendered', qa('.gm-card').length === 2, 'cards=' + qa('.gm-card').length);
    q('.gm-settings-modal .gm-modal-x').click();
    await wait(90);
    assert('settings modal closes with x', !q('.gm-settings-modal'));
    await openSettings();
    const langSelect = q('.gm-settings-modal select');
    langSelect.value = 'en';
    langSelect.dispatchEvent(new Event('change', { bubbles: true }));
    await wait(400);
    const st4 = window.__store.get('jot-memos:settings');
    assert('language saves from modal', st4 && st4.language === 'en', JSON.stringify(st4));
    assert('language change rebuilds panel', q('.gm-title') && q('.gm-title').textContent === 'Jot Memos', q('.gm-title') && q('.gm-title').textContent);
    assert('language change closes modal', !q('.gm-settings-modal'));
    q('button[aria-label="More"]').click();
    await wait(60);
    const enSettings = qa('.gm-more-item').find(b => b.textContent.trim() === 'Settings');
    enSettings.click();
    await wait(140);
    assert('settings modal opens in english', !!q('.gm-settings-modal'));
    press(document, 'Escape');
    await wait(90);
    assert('settings modal closes with escape', !q('.gm-settings-modal'));
"""

CARD_MENU_HOVER_TEST = r"""
    await wait(350);
    const more = q('.gm-card button[aria-label="更多操作"]');
    more.dispatchEvent(new MouseEvent('mouseenter', { bubbles: false }));
    await wait(180);
    assert('hover opens card menu', !!q('.gm-card-menu'));
    assert('hover menu has actions', qa('.gm-card-menu .gm-more-item').length === 3, qa('.gm-card-menu .gm-more-item').length);
    assert('card more tooltip hidden while menu open', getComputedStyle(more, '::after').opacity === '0');
    more.click();
    await wait(60);
    assert('click after hover keeps menu open', !!q('.gm-card-menu'));
    more.click();
    await wait(60);
    assert('second click closes menu', !q('.gm-card-menu'));
    more.dispatchEvent(new MouseEvent('mouseenter', { bubbles: false }));
    await wait(180);
    assert('hover opens menu again', !!q('.gm-card-menu'));
    more.dispatchEvent(new MouseEvent('mouseleave', { bubbles: false }));
    await wait(320);
    assert('mouseleave closes hover menu', !q('.gm-card-menu'));
"""


def run_suite(title, page, store, body):
    harness = (
        open(os.path.join(UI, page), encoding="utf-8").read()
        .replace("<body>", "<body>" + "<script>window.__pluginVersion=%s;</script>" % json.dumps(PLUGIN_VERSION) + STUB % json.dumps(store), 1)
        .replace("</body>", "<script>" + WRAP % body + "</script></body>", 1)
    )
    tmp = tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8")
    tmp.write(harness)
    tmp.close()
    try:
        res = subprocess.run(
            [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--allow-file-access-from-files",
             "--window-size=900,760", "--virtual-time-budget=25000", "--dump-dom", "file://" + tmp.name],
            capture_output=True, text=True, timeout=120,
        )
    finally:
        os.unlink(tmp.name)
    m = re.search(r"<pre id=\"results\">@@(.*?)@@</pre>", res.stdout, flags=re.S)
    if not m:
        print("== %s: NO RESULTS ==" % title)
        print(res.stdout[-1500:])
        print(res.stderr[-800:])
        return 0, 1
    text = html.unescape(m.group(1)).strip()
    lines = text.splitlines()
    passed = sum(1 for l in lines if l.startswith("PASS "))
    failed = [l for l in lines if l.startswith("FAIL ") or l.startswith("EXCEPTION")]
    printed_errors = [l for l in lines if l.startswith("errors=")]
    if printed_errors and printed_errors[0] != "errors=[]":
        failed.append(printed_errors[0])
    print("== %s: %d passed, %d failed ==" % (title, passed, len(failed)))
    for l in failed:
        print("  " + l)
    return passed, len(failed)


def main():
    long_body = "\n".join("第%d行：这是一条用来测试折叠的长小记内容。" % i for i in range(1, 31))
    app_store = {}
    extra_store = {
        "jot-memos:settings": {"language": "auto", "defaultFullText": False, "shareTemplate": "paper"},
        "jot-memos:memo:20261218-100000-aaaaaa": {"id": "20261218-100000-aaaaaa", "createdMs": 1797580000000, "body": "普通小记 #测试", "pinned": False, "archived": False},
        "jot-memos:memo:20261218-100000-bbbbbb": {"id": "20261218-100000-bbbbbb", "createdMs": 1797579000000, "body": long_body, "pinned": False, "archived": False},
    }
    settings_store = {
        "jot-memos:settings": {"language": "auto", "defaultFullText": False, "shareTemplate": "paper"},
        "jot-memos:memo:20261218-100000-aaaaaa": {"id": "20261218-100000-aaaaaa", "createdMs": 1766010000000, "body": "第一条 #测试", "pinned": True, "archived": False},
        "jot-memos:memo:20261218-100100-bbbbbb": {"id": "20261218-100100-bbbbbb", "createdMs": 1766010060000, "body": "第二条", "pinned": False, "archived": True},
    }
    import time
    fresh_store = {
        "jot-memos:settings": {"language": "auto", "defaultFullText": False, "shareTemplate": "paper", "lastBackupAt": int(time.time() * 1000)},
        "jot-memos:memo:20261218-100000-aaaaaa": {"id": "20261218-100000-aaaaaa", "createdMs": 1797580000000, "body": "刚备份过的小记", "pinned": False, "archived": False},
    }
    suites = [
        ("app core", "app.html", app_store, APP_CORE),
        ("app extras", "app.html", extra_store, APP_EXTRA),
        ("app fresh backup", "app.html", fresh_store, APP_FRESH_BACKUP),
        ("capture", "capture.html", {}, CAPTURE_TEST),
        ("settings", "settings.html", settings_store, SETTINGS_TEST),
        ("settings empty", "settings.html", {"jot-memos:settings": {"language": "auto"}}, SETTINGS_EMPTY),
        ("send to agent", "app.html", {
            "jot-memos:settings": {"language": "zh", "lastBackupAt": 9999999999999},
            "jot-memos:memo:20261218-100000-aaaaaa": {"id": "20261218-100000-aaaaaa", "createdMs": 1766010000000, "body": "置顶小记 #标签", "pinned": True, "archived": False},
            "jot-memos:memo:20261218-100100-bbbbbb": {"id": "20261218-100100-bbbbbb", "createdMs": 1766010060000, "body": "第二条小记", "pinned": False, "archived": False},
            "jot-memos:memo:20261218-100200-cccccc": {"id": "20261218-100200-cccccc", "createdMs": 1766010120000, "body": "超长" + "很长" * 2100, "pinned": False, "archived": False},
            "jot-memos:memo:20261218-100300-dddddd": {"id": "20261218-100300-dddddd", "createdMs": 1766010180000, "body": "归档的不该出现", "pinned": False, "archived": True},
        }, SEND_TEST),
        ("send unbound", "app.html", {
            "__unbound": True,
            "jot-memos:settings": {"language": "zh", "lastBackupAt": 9999999999999},
            "jot-memos:memo:20261218-100000-aaaaaa": {"id": "20261218-100000-aaaaaa", "createdMs": 1766010000000, "body": "未绑定会话也能用主面板", "pinned": True, "archived": False},
        }, SEND_UNBOUND),
        ("send single card", "app.html", {
            "jot-memos:settings": {"language": "zh", "lastBackupAt": 9999999999999},
            "jot-memos:memo:20261218-100000-aaaaaa": {"id": "20261218-100000-aaaaaa", "createdMs": 1766010000000, "body": "第一条小记 #测试", "pinned": False, "archived": False},
            "jot-memos:memo:20261218-100100-bbbbbb": {"id": "20261218-100100-bbbbbb", "createdMs": 1766010060000, "body": "超长" + "很长" * 2100, "pinned": False, "archived": False},
            "jot-memos:memo:20261218-100200-cccccc": {"id": "20261218-100200-cccccc", "createdMs": 1766010120000, "body": "归档小记", "pinned": False, "archived": True},
        }, CARD_SEND_TEST),
        ("tag manage", "app.html", {
            "jot-memos:settings": {"language": "zh", "lastBackupAt": 9999999999999},
            "jot-memos:memo:a": {"id": "a", "createdMs": 1766010000000, "body": "第一条 #工作 #项目", "pinned": False, "archived": False},
            "jot-memos:memo:b": {"id": "b", "createdMs": 1766010060000, "body": "第二条 #工作， 后面", "pinned": False, "archived": False},
            "jot-memos:memo:c": {"id": "c", "createdMs": 1766010120000, "body": "归档 #工作", "pinned": False, "archived": True},
        }, TAG_MANAGE_TEST),
        ("list marker color", "app.html", {
            "jot-memos:settings": {"language": "zh"},
            "jot-memos:memo:20261218-100000-aaaaaa": {"id": "20261218-100000-aaaaaa", "createdMs": 1766010000000, "body": "1. 第一项\n2. 第二项", "pinned": False, "archived": False},
        }, LIST_MARK_TEST),
        ("unordered list rendering", "app.html", {
            "jot-memos:settings": {"language": "zh", "lastBackupAt": 9999999999999},
            "jot-memos:memo:20261218-100000-aaaaaa": {"id": "20261218-100000-aaaaaa", "createdMs": 1766010000000, "body": "- 无序项\n  - 嵌套项\n1. 有序项", "pinned": False, "archived": False},
        }, UNORDERED_TEST),
        ("tooltips", "app.html", {
            "jot-memos:settings": {"language": "zh"},
            "jot-memos:memo:20261218-100000-aaaaaa": {"id": "20261218-100000-aaaaaa", "createdMs": 1766010000000, "body": "带悬浮提示的小记", "pinned": False, "archived": False},
            "jot-memos:memo:20261218-100100-bbbbbb": {"id": "20261218-100100-bbbbbb", "createdMs": 1766010060000, "body": "已归档的小记", "pinned": False, "archived": True},
        }, TOOLTIP_TEST),
        ("settings modal", "app.html", {
            "jot-memos:settings": {"language": "zh", "defaultFullText": False, "shareTemplate": "paper", "lastBackupAt": 9999999999999},
            "jot-memos:memo:a": {"id": "a", "createdMs": 1766010000000, "body": "原有小记 #测试", "pinned": False, "archived": False},
        }, SETTINGS_MODAL_TEST),
        ("card menu hover", "app.html", {
            "jot-memos:settings": {"language": "zh", "lastBackupAt": 9999999999999},
            "jot-memos:memo:a": {"id": "a", "createdMs": 1766010000000, "body": "悬浮三点的小记 #测试", "pinned": False, "archived": False},
        }, CARD_MENU_HOVER_TEST),
    ]
    total_pass, total_fail = 0, 0
    for title, page, store, body in suites:
        p, f = run_suite(title, page, store, body)
        total_pass += p
        total_fail += f
    print("\nTOTAL: %d passed, %d failed" % (total_pass, total_fail))
    sys.exit(1 if total_fail else 0)


if __name__ == "__main__":
    main()