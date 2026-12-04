// plugins.js: a plugin page read after its catalog snapshot's expiry hides the install steps and shows the stale note.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const script = fs.readFileSync(path.join(path.resolve(__dirname, '..'), 'plugins.js'), 'utf8');

function run(expires, now) {
  const install = { hidden: false };
  const note = { hidden: true };
  const document = {
    documentElement: { getAttribute: (name) => (name === 'data-catalog-expires' ? expires : null) },
    querySelectorAll: (selector) => (selector === '[data-install-steps]' ? [install] : selector === '[data-stale-note]' ? [note] : [])
  };
  vm.runInNewContext(script, { document, Date: { now: () => now, parse: Date.parse } });
  return { install, note };
}

const at = Date.parse('2027-01-03T04:43:19.817Z');
// Past its expiry: install steps hidden, the note shown
let page = run('2027-01-03T04:43:19.817Z', at + 1);
assert.equal(page.install.hidden, true);
assert.equal(page.note.hidden, false);
// Before it: nothing changes
page = run('2027-01-03T04:43:19.817Z', at - 1);
assert.equal(page.install.hidden, false);
assert.equal(page.note.hidden, true);
// No expiry on the page: nothing changes
page = run(null, at + 1);
assert.equal(page.install.hidden, false);
assert.equal(page.note.hidden, true);
console.log('plugins.js checks passed');
