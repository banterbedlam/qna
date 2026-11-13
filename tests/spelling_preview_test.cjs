const assert = require('node:assert/strict');
const test = require('node:test');
const {word, dataset, setup, settle} = require('./support/spelling_harness.cjs');

test('preview uses every word once, counts recordings, and reuses the fetched dataset', async () => {
  const words = [word('sb-0001', 'queue'), word('sb-0002', 'February'), word('sb-0003', 'neighbour')];
  words[0].audio = {available: true, url: '/practice/audio/spelling/sb-0001/word.mp3'};
  const initialOrder = words.map(entry => entry.id);
  const page = setup([dataset(words)]);
  await settle();
  const preview = page.nodes['[data-spelling-word-list]'];
  assert.deepEqual(preview.children.map(item => item.textContent).sort(), words.map(entry => entry.word).sort());
  assert.match(page.nodes['#spelling-availability'].textContent, /3 words · 1 with pronunciation/);
  page.nodes['[data-spelling-retry]'].click();
  await settle();
  assert.deepEqual(page.requests, ['/practice/spelling/part-01/words.json']);
  assert.deepEqual(words.map(entry => entry.id), initialOrder);
});

test('preview text never becomes executable markup', async () => {
  const payload = '<img src=x onerror="throw 1">';
  const page = setup([dataset([word('sb-0001', payload)])]);
  await settle();
  assert.equal(page.nodes['[data-spelling-word-list]'].children[0].textContent, payload);
});

test('failed fetch can retry without reloading the page', async () => {
  const page = setup([new Error('offline'), dataset([word('sb-0001', 'queue')])]);
  await settle();
  assert.equal(page.nodes['[data-spelling-retry]'].hidden, false);
  page.nodes['[data-spelling-retry]'].click();
  await settle();
  assert.equal(page.requests.length, 2);
  assert.equal(page.nodes['[data-spelling-retry]'].hidden, true);
  assert.equal(page.nodes['[data-spelling-word-list]'].children.length, 1);
});

test('wrong part, duplicate IDs, and malformed envelopes are rejected', async () => {
  for (const response of [null, {schema_version: 2}, dataset([word('sb-0001', 'queue'), word('sb-0001', 'other')]),
    dataset([{...word('sb-0001', 'queue'), part_id: 'part-02'}]), dataset([{...word('sb-0001', 'queue'), word: ''}])]) {
    const page = setup([response]);
    await settle();
    assert.equal(page.nodes['[data-spelling-retry]'].hidden, false);
    assert.equal(page.nodes['[data-spelling-word-list]'].children.length, 0);
  }
});

test('empty parts display a clear message', async () => {
  const page = setup([dataset([])]);
  await settle();
  assert.match(page.nodes['#spelling-availability'].textContent, /No words are available/);
});

test('teacher changes update role without re-fetching the word bank', async () => {
  const page = setup([dataset([word('sb-0001', 'queue')])], {teacher: true});
  await settle();
  assert.equal(page.part.dataset.spellingRole, 'teacher');
  page.setTeacher(false);
  page.listeners.storage({key: 'math-practice.teacher-auth'});
  assert.equal(page.part.dataset.spellingRole, 'student');
  page.setTeacher(true);
  page.listeners.storage({key: null});
  assert.equal(page.part.dataset.spellingRole, 'teacher');
  assert.equal(page.requests.length, 1);
});

test('blocked local storage defaults to student while still loading the preview', async () => {
  const page = setup([dataset([word('sb-0001', 'queue')])], {blockStorage: true});
  await settle();
  assert.equal(page.part.dataset.spellingRole, 'student');
  assert.equal(page.nodes['[data-spelling-word-list]'].children.length, 1);
});
