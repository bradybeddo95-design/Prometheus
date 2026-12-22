/* Prometheus mailbox: holds change requests from crews until the plan manager's page picks them up.
   Set up once at script.google.com: New project, paste this in place of what is there, then
   Deploy > New deployment > Web app > Execute as: Me, Who has access: Anyone > Deploy. */
const KEY = '__KEY__';   // lets only the manager's page read requests
const MAX_WAITING = 200;

function doPost(e) {
  const lock = LockService.getScriptLock();
  try {
    lock.waitLock(10000);
    const q = JSON.parse(e.postData.contents), box = PropertiesService.getScriptProperties();
    if (q.action === 'add') {
      const text = String(q.text || '').trim().slice(0, 2000), name = String(q.name || '').trim().slice(0, 80);
      if (!/^r[a-z0-9]{8,24}$/.test(q.id) || !/^[a-z0-9-]{1,80}$/.test(q.plan) || !text || !name) return out({ ok: false, error: 'Incomplete request' });
      if (box.getKeys().length >= MAX_WAITING) return out({ ok: false, error: 'The mailbox is full' });
      box.setProperty(q.id, JSON.stringify({ id: q.id, plan: q.plan, text: text, name: name, at: new Date().toISOString() }));
      return out({ ok: true });
    }
    if (q.key !== KEY) return out({ ok: false, error: 'Not allowed' });
    if (q.action === 'list') return out({ ok: true, requests: Object.values(box.getProperties()).map(function (v) { return JSON.parse(v); }) });
    if (q.action === 'taken') { (q.ids || []).forEach(function (id) { box.deleteProperty(String(id)); }); return out({ ok: true }); }
    return out({ ok: false, error: 'Unknown action' });
  } catch (x) {
    return out({ ok: false, error: 'Mailbox error' });
  } finally {
    lock.releaseLock();
  }
}
function doGet() { return out({ ok: true, about: 'Prometheus mailbox is running' }); }
function out(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
