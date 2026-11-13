const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const source = fs.readFileSync(path.join(__dirname, '../assets/js/auth.js'), 'utf8');
const authKey = 'math-practice.teacher-auth';

function page(options = {}) {
  const callbacks = new Map();
  const storage = options.storage || new Map();
  const rendered = [];
  function element(hidden = true) {
    return {
      hidden, value: '', type: 'password', attributes: {},
      addEventListener(name, callback) { this[name] = callback; },
      setAttribute(name, value) { this.attributes[name] = value; },
      focus() { this.focused = true; },
    };
  }
  const nodes = {
    teacher: element(), logout: element(), form: element(false), error: element(),
    already: element(), toggle: element(false), password: element(false),
  };
  nodes.password.value = 'typed password';
  const selectors = {
    '[data-login-form]': nodes.form, '[data-login-error]': nodes.error,
    '[data-already-logged-in]': nodes.already, '[data-toggle-password]': nodes.toggle,
    '.brand': {getAttribute() { return options.base || '/'; }},
  };
  const location = {
    assign(url) { this.assigned = url; },
    reload() { this.reloaded = true; },
  };
  const window = {
    location,
    get localStorage() {
      if (options.blockStorage) throw new Error('Storage blocked');
      return {
        getItem: storage.get.bind(storage), setItem: storage.set.bind(storage),
        removeItem: storage.delete.bind(storage),
      };
    },
    renderMathInElement(root, settings) { rendered.push({root, settings}); },
  };
  if (options.noRenderer) delete window.renderMathInElement;
  const document = {
    body: {}, addEventListener: callbacks.set.bind(callbacks),
    querySelector(selector) { return selectors[selector] || null; },
    querySelectorAll(selector) { return selector === '[data-teacher-only]' ? [nodes.teacher] : [nodes.logout]; },
    getElementById() { return nodes.password; },
  };
  const credentials = {username: 'bebek', password: 'kwekkwek', ...options.credentials};
  vm.runInNewContext(source, {
    window, document,
    FormData: class { get(name) { return credentials[name]; } },
  });
  callbacks.get('DOMContentLoaded')();
  return {nodes, location, storage, rendered, document};
}

test('valid login retains existing credentials, key, and root/subpath redirects', () => {
  for (const base of ['/', '/practice/']) {
    const current = page({base});
    let prevented = false;
    current.nodes.form.submit({preventDefault() { prevented = true; }});
    assert.equal(prevented, true);
    assert.equal(current.storage.get(authKey), 'true');
    assert.equal(current.location.assigned, base + 'exercises/');
    assert.equal(current.nodes.password.value, '');
    const restored = page({storage: current.storage});
    assert.equal(restored.nodes.teacher.hidden, false);
    assert.equal(restored.nodes.form.hidden, true);
    assert.equal(restored.nodes.already.hidden, false);
  }
});

test('invalid login remains logged out, clears password and focuses it', () => {
  const current = page({credentials: {password: 'wrong'}});
  current.nodes.form.submit({preventDefault() {}});
  assert.equal(current.storage.has(authKey), false);
  assert.equal(current.location.assigned, undefined);
  assert.equal(current.nodes.teacher.hidden, true);
  assert.equal(current.nodes.error.hidden, false);
  assert.equal(current.nodes.password.value, '');
  assert.equal(current.nodes.password.focused, true);
});

test('logout clears persisted teacher state and reloads the current page', () => {
  const current = page({storage: new Map([[authKey, 'true']])});
  assert.equal(current.nodes.logout.hidden, false);
  current.nodes.logout.click();
  assert.equal(current.storage.has(authKey), false);
  assert.equal(current.location.reloaded, true);
  assert.equal(page({storage: current.storage}).nodes.teacher.hidden, true);
});

test('blocked storage safely defaults to student and password toggle stays accessible', () => {
  const current = page({blockStorage: true});
  assert.equal(current.nodes.teacher.hidden, true);
  assert.equal(current.nodes.logout.hidden, true);
  current.nodes.toggle.click();
  assert.equal(current.nodes.password.type, 'text');
  assert.equal(current.nodes.toggle.attributes['aria-pressed'], 'true');
  current.nodes.toggle.click();
  assert.equal(current.nodes.password.type, 'password');
  assert.equal(current.nodes.toggle.attributes['aria-pressed'], 'false');
});

test('math rendering keeps all existing delimiters and tolerates unavailable renderer', () => {
  const current = page();
  assert.equal(current.rendered[0].root, current.document.body);
  assert.deepEqual(JSON.parse(JSON.stringify(current.rendered[0].settings)), {
    delimiters: [
      {left: '$$', right: '$$', display: true},
      {left: '\\[', right: '\\]', display: true},
      {left: '\\(', right: '\\)', display: false},
    ],
    throwOnError: false,
  });
  assert.equal(page({noRenderer: true}).rendered.length, 0);
});
