const assert = require('node:assert/strict');
const test = require('node:test');
const {word, dataset, setup, settle} = require('./support/spelling_harness.cjs');

function bank(count, playable = true) {
  return Array.from({length: count}, (_, index) => word('sb-' + String(index + 1).padStart(4, '0'), 'practiceword-' + (index + 1), playable));
}

async function ready(words, options) {
  const page = setup([dataset(words)], options);
  await settle();
  return page;
}

function advance(page, milliseconds = 1000) {
  page.elapse(milliseconds);
  page.unlock();
  page.part.querySelector('[data-spelling-next]').click({detail: 0});
}

function rows(page) {
  return page.part.querySelector('tbody').children.map(row => row.children.map(cell => cell.textContent));
}

test('shared language playback is separate from teacher-only unspoken explanation and sources', async () => {
  const entry = word('sb-0001', 'suite', true);
  entry.origins = [
    {id: 'french', text: 'French', audio: {available: true, url: '/practice/audio/spelling/shared/origins/french.mp3'}},
    {id: 'latin', text: 'Latin', audio: {available: false}},
  ];
  entry.origin_explanation = 'Borrowed from French <suite>, with Latin ancestry.';
  entry.origin_sources = ['https://example.org/suite'];
  const page = await ready([entry]);
  page.nodes['[data-spelling-start]'].click();
  assert.equal(page.part.textContent.includes(entry.origin_explanation), false);
  assert.equal(page.part.querySelectorAll('a').length, 0);
  assert.equal(page.part.querySelectorAll('.spelling__teacher').every(node => node.children.length === 0), true);
  const originButtons = page.part.querySelectorAll('button').filter(control => control.textContent.startsWith('Play origin'));
  assert.equal(originButtons.length, 2);
  originButtons[0].click();
  assert.equal(page.audio[0].src, entry.origins[0].audio.url);
  assert.equal(originButtons[1].disabled, true);
  page.setTeacher(true);
  page.listeners.storage({key: 'math-practice.teacher-auth'});
  assert.equal(page.part.textContent.includes(entry.origin_explanation), true);
  assert.equal(page.part.querySelector('[data-spelling-origin-explanation]').className, 'spelling__teacher');
  assert.equal(page.part.querySelector('[data-spelling-teacher-word]').className, 'spelling__teacher');
  assert.equal(page.part.dataset.spellingRole, 'teacher');
  assert.equal(page.part.querySelectorAll('a')[0].href, entry.origin_sources[0]);
  assert.equal(page.part.querySelectorAll('button').filter(control => control.textContent.includes('explanation')).length, 0);
  page.setTeacher(false);
  page.listeners.storage({key: 'math-practice.teacher-auth'});
  assert.equal(page.part.textContent.includes(entry.origin_explanation), false);
  assert.equal(page.part.querySelectorAll('a').length, 0);
  assert.equal(page.part.querySelectorAll('.spelling__teacher').every(node => node.children.length === 0), true);
  assert.equal(page.part.dataset.spellingRole, 'student');
});

test('invalid origin explanation and unsafe source URLs reject the word bank', async () => {
  for (const change of [{origin_explanation: []}, {origin_sources: ['javascript:alert(1)']}, {origin_sources: 'https://example.org'}]) {
    const entry = {...word('sb-0001', 'suite', true), ...change};
    const page = await ready([entry]);
    assert.equal(page.nodes['[data-spelling-start]'].disabled, true);
  }
});

test('ten distinct playable questions hide all student answers and record ordered results', async () => {
  const words = bank(12);
  words.push(word('sb-0099', 'unrecorded', false));
  const page = await ready(words);
  page.nodes['[data-spelling-start]'].click();
  assert.equal(page.audio.length, 0);
  assert.equal(page.part.querySelector('[data-spelling-preview]'), null);
  assert.equal(page.part.querySelector('input, textarea'), null);
  const selected = [];
  for (let index = 0; index < 10; index += 1) {
    assert.equal(page.part.querySelector('h2').textContent, `Question ${index + 1} of 10`);
    for (const entry of words) assert.equal(page.part.textContent.includes(entry.word), false);
    const control = page.control('Play word');
    control.click();
    const identity = page.audio.at(-1).src.match(/(sb-\d+)\/word/)[1];
    selected.push(words.find(entry => entry.id === identity).word);
    assert.equal(page.part.querySelector('[data-spelling-next]').textContent, index === 9 ? 'Finish Quiz' : 'Next Question');
    advance(page, (index + 1) * 1000);
    assert.equal(page.audio.at(-1).paused, true);
  }
  const result = rows(page);
  assert.equal(new Set(selected).size, 10);
  assert.deepEqual(result.map(row => row[1]), selected);
  assert.deepEqual(result.map(row => row[2]), Array.from({length: 10}, (_, index) => '00:' + String(index + 1).padStart(2, '0') + '.0'));
  assert.equal(page.part.querySelector('[data-spelling-total]').textContent, 'Total time: 00:55.0');
  assert.equal(page.part.querySelector('[data-spelling-results]').children.at(-1).dataset.spellingTotal, '');
  assert.equal(page.intervals.size, 0);
  assert.equal(page.document.activeElement.textContent, 'Practice summary');
  page.elapse(60000);
  page.tick();
  assert.deepEqual(rows(page), result);
});

test('short banks use the available count and no recordings keep start disabled', async () => {
  const page = await ready(bank(1));
  assert.match(page.nodes['#spelling-availability'].textContent, /all 1 available word instead of 10/);
  page.nodes['[data-spelling-start]'].click();
  assert.equal(page.part.querySelector('[data-spelling-next]').textContent, 'Finish Quiz');
  advance(page, 0);
  assert.deepEqual(rows(page)[0].slice(1), ['practiceword-1', '00:00.0']);
  const unavailable = await ready(bank(2, false));
  assert.equal(unavailable.nodes['[data-spelling-start]'].disabled, true);
  unavailable.nodes['[data-spelling-start]'].click();
  assert.equal(unavailable.part.querySelector('[data-spelling-question]'), null);
  assert.match(unavailable.nodes['#spelling-availability'].textContent, /when pronunciation recordings are ready/);
});

test('teacher sees every transcript and role changes remove text without resetting time', async () => {
  const entry = bank(1)[0];
  entry.definitions.push({id: 'second', text: 'A second meaning.', audio: {available: false}});
  entry.origins = [{id: 'primary', text: 'A supplied origin clue.', audio: {available: false}}];
  const page = await ready([entry], {teacher: true});
  page.nodes['[data-spelling-start]'].click();
  assert.equal(page.part.querySelector('[data-spelling-teacher-word]').textContent, entry.word);
  for (const field of ['definitions', 'sentences', 'parts_of_speech', 'origins']) {
    for (const clue of entry[field]) assert.equal(page.part.textContent.includes(clue.text), true);
  }
  page.elapse(2200);
  page.tick();
  page.setTeacher(false);
  page.listeners.storage({key: 'math-practice.teacher-auth'});
  assert.equal(page.part.textContent.includes(entry.word), false);
  assert.equal(page.part.textContent.includes('A second meaning.'), false);
  assert.equal(page.part.textContent.includes('A supplied origin clue.'), false);
  assert.equal(page.part.querySelector('[data-spelling-timer]').textContent, '00:02.2');
  page.setTeacher(true);
  page.listeners.storage({key: null});
  assert.equal(page.part.textContent.includes(entry.word), true);
  advance(page, 1800);
  assert.equal(rows(page)[0][2], '00:04.0');
});

test('blocked storage stays student during active questions', async () => {
  const page = await ready(bank(1), {blockStorage: true});
  page.nodes['[data-spelling-start]'].click();
  assert.equal(page.part.dataset.spellingRole, 'student');
  assert.equal(page.part.textContent.includes('practiceword-1'), false);
});

test('timer uses elapsed timestamps, includes hidden suspension, and ignores foreground clock jumps', async () => {
  const page = await ready(bank(1));
  page.nodes['[data-spelling-start]'].click();
  page.elapse(1000, 61000);
  page.tick();
  assert.equal(page.part.querySelector('[data-spelling-timer]').textContent, '00:01.0');
  page.setHidden(true);
  page.elapse(0, 9000);
  page.setHidden(false);
  assert.equal(page.part.querySelector('[data-spelling-timer]').textContent, '00:10.0');
  page.elapse(500, -100000);
  page.tick();
  assert.equal(page.part.querySelector('[data-spelling-timer]').textContent, '00:10.5');
  advance(page, 0);
  assert.equal(rows(page)[0][2], '00:10.5');
});

test('cumulative rounding makes displayed question times add up to total', async () => {
  const page = await ready(bank(3));
  page.nodes['[data-spelling-start]'].click();
  for (let index = 0; index < 3; index += 1) advance(page, 50);
  assert.deepEqual(rows(page).map(row => row[2]), ['00:00.1', '00:00.0', '00:00.1']);
  assert.equal(page.part.querySelector('[data-spelling-total]').textContent, 'Total time: 00:00.2');
});

test('repeat clicks and held keys cannot consume adjacent questions', async () => {
  const page = await ready(bank(3));
  page.nodes['[data-spelling-start]'].click();
  const oldNext = page.part.querySelector('[data-spelling-next]');
  oldNext.click();
  oldNext.click();
  const next = page.part.querySelector('[data-spelling-next]');
  next.click({detail: 0});
  assert.equal(page.part.querySelector('h2').textContent, 'Question 2 of 3');
  page.unlock();
  next.click({detail: 2});
  assert.equal(page.part.querySelector('h2').textContent, 'Question 2 of 3');
  assert.equal(next.dispatch('keydown', {key: 'Enter', repeat: true}).defaultPrevented, true);
  next.click({detail: 0});
  page.unlock();
  const finish = page.part.querySelector('[data-spelling-next]');
  finish.click();
  finish.click();
  assert.equal(rows(page).length, 3);
});

test('restart reuses data, restores preview, and starts with a fresh timer', async () => {
  const page = await ready(bank(2));
  page.nodes['[data-spelling-start]'].click();
  const previousNext = page.part.querySelector('[data-spelling-next]');
  const previousPlay = page.control('Play word');
  advance(page, 1000);
  advance(page, 2000);
  page.part.querySelector('[data-spelling-restart]').click();
  await settle();
  assert.equal(page.nodes['[data-spelling-word-list]'].children.length, 2);
  assert.equal(page.requests.length, 1);
  assert.equal(page.part.querySelector('[data-spelling-results]'), null);
  assert.equal(page.document.activeElement, page.nodes['[data-spelling-start]']);
  page.nodes['[data-spelling-start]'].click();
  assert.equal(page.part.querySelector('[data-spelling-timer]').textContent, '00:00.0');
  assert.equal(page.part.querySelector('h2').textContent, 'Question 1 of 2');
  previousNext.click();
  previousPlay.click();
  assert.equal(page.part.querySelector('h2').textContent, 'Question 1 of 2');
  assert.equal(page.audio.length, 0);
});

test('audio is on demand, replay replaces playback, and stale events cannot replace new status', async () => {
  const page = await ready(bank(2));
  assert.equal(page.audio.length, 0);
  page.nodes['[data-spelling-start]'].click();
  assert.equal(page.audio.length, 0);
  page.control('Play word').click();
  const previous = page.audio[0];
  await settle();
  assert.match(page.part.querySelector('.spelling__audio-status').textContent, /Playing word/);
  page.elapse(2000);
  page.control('Play definition 1').click();
  const current = page.audio[1];
  assert.equal(previous.paused, true);
  assert.equal(previous.src, '');
  previous.emit('error');
  await settle();
  assert.match(page.part.querySelector('.spelling__audio-status').textContent, /Playing definition 1/);
  previous.emit('ended');
  assert.equal(current.paused, false);
  page.control('Stop audio').click();
  assert.equal(current.paused, true);
  page.control('Play word').click();
  const latest = page.audio[2];
  const oldControl = page.control('Play word');
  advance(page, 1000);
  assert.equal(latest.paused, true);
  oldControl.click();
  assert.equal(page.audio.length, 3);
  advance(page, 500);
  assert.equal(rows(page)[0][2], '00:03.0');
});

test('late playback promise rejection does not clobber the next clip', async () => {
  const pending = [];
  const page = await ready(bank(1), {play: () => new Promise((resolve, reject) => pending.push({resolve, reject}))});
  page.nodes['[data-spelling-start]'].click();
  page.control('Play word').click();
  page.control('Play definition 1').click();
  pending[0].reject(new Error('Old request failed'));
  pending[1].resolve();
  await settle();
  assert.match(page.part.querySelector('.spelling__audio-status').textContent, /Playing definition 1/);
  assert.equal(page.audio[1].paused, false);
});

test('broken and rejected audio allows retry and does not reset timing or reveal text', async () => {
  let calls = 0;
  const page = await ready(bank(1), {play: () => ++calls === 1 ? Promise.reject(new Error('Unavailable')) : Promise.resolve()});
  page.nodes['[data-spelling-start]'].click();
  page.elapse(1500);
  page.control('Play word').click();
  await settle();
  assert.match(page.part.querySelector('.spelling__audio-status').textContent, /could not be played/);
  assert.equal(page.part.textContent.includes('practiceword-1'), false);
  page.control('Play word').click();
  await settle();
  page.audio.at(-1).emit('error');
  page.tick();
  assert.equal(page.part.querySelector('[data-spelling-timer]').textContent, '00:01.5');
  advance(page, 500);
  assert.equal(rows(page)[0][2], '00:02.0');
});

test('missing clue audio keeps teacher text while student gets only neutral controls', async () => {
  const entry = bank(1)[0];
  entry.definitions[0].audio = {available: false};
  const page = await ready([entry], {teacher: true});
  page.nodes['[data-spelling-start]'].click();
  assert.equal(page.control('Play definition 1').disabled, true);
  assert.equal(page.part.textContent.includes(entry.definitions[0].text), true);
  page.setTeacher(false);
  page.listeners.storage({key: 'math-practice.teacher-auth'});
  assert.equal(page.part.textContent.includes(entry.definitions[0].text), false);
  assert.equal(page.part.textContent.includes('Recording unavailable.'), true);
});

test('synchronous audio failure still permits completing the question', async () => {
  const page = await ready(bank(1), {play() { throw new Error('Audio unsupported'); }});
  page.nodes['[data-spelling-start]'].click();
  page.control('Play word').click();
  assert.match(page.part.querySelector('.spelling__audio-status').textContent, /Audio is unavailable/);
  assert.equal(page.audio[0].paused, true);
  advance(page);
  assert.equal(rows(page).length, 1);
});

test('end of playback permits replay and finishing invalidates pending audio promises', async () => {
  const pending = [];
  const page = await ready(bank(1), {play: () => new Promise(resolve => pending.push(resolve))});
  page.nodes['[data-spelling-start]'].click();
  page.control('Play word').click();
  pending[0]();
  await settle();
  page.audio[0].emit('ended');
  assert.match(page.part.querySelector('.spelling__audio-status').textContent, /Playback finished/);
  assert.equal(page.control('Stop audio').disabled, true);
  page.control('Play word').click();
  advance(page);
  pending[1]();
  await settle();
  assert.equal(page.audio[1].paused, true);
  assert.equal(page.part.querySelector('.spelling__audio-status'), null);
  assert.equal(rows(page).length, 1);
});

test('teacher text and result words are rendered literally rather than as markup', async () => {
  const entry = word('sb-0001', '<img src=x onerror="throw 1">', true);
  const page = await ready([entry], {teacher: true});
  page.nodes['[data-spelling-start]'].click();
  assert.equal(page.part.querySelector('[data-spelling-teacher-word]').textContent, entry.word);
  assert.equal(page.part.querySelector('img'), null);
  advance(page);
  assert.equal(rows(page)[0][1], entry.word);
  assert.equal(page.part.querySelector('img'), null);
});

test('history restoration abandons the old session and stops audio and timers', async () => {
  const page = await ready(bank(2));
  page.nodes['[data-spelling-start]'].click();
  page.control('Play word').click();
  page.listeners.pagehide({persisted: true});
  assert.equal(page.intervals.size, 0);
  assert.equal(page.audio[0].paused, true);
  assert.equal(page.part.querySelector('[data-spelling-question]'), null);
  page.elapse(20000);
  page.listeners.pageshow({persisted: true});
  await settle();
  assert.equal(page.requests.length, 1);
  page.nodes['[data-spelling-start]'].click();
  assert.equal(page.part.querySelector('h2').textContent, 'Question 1 of 2');
  assert.equal(page.part.querySelector('[data-spelling-timer]').textContent, '00:00.0');
});

test('question focus, semantic progress, and timer are accessible without a live ticking region', async () => {
  const page = await ready(bank(2));
  page.nodes['[data-spelling-start]'].click();
  assert.equal(page.document.activeElement, page.part.querySelector('h2'));
  assert.equal(page.part.querySelector('progress').max, 2);
  assert.equal(page.part.querySelector('progress').value, 1);
  assert.equal(page.part.querySelector('progress').getAttribute('aria-label'), 'Question progress');
  const timer = page.part.querySelector('[data-spelling-timer]');
  assert.equal(timer.getAttribute('aria-live'), undefined);
  assert.equal(timer.parent.getAttribute('role'), undefined);
  advance(page);
  assert.equal(page.document.activeElement.textContent, 'Question 2 of 2');
});

test('malformed clue lists and duplicate clue IDs cannot start a session', async () => {
  for (const modify of [
    entry => { entry.definitions = []; },
    entry => { entry.sentences = 'wrong'; },
    entry => { entry.parts_of_speech[0].text = ''; },
    entry => { entry.definitions.push(entry.definitions[0]); },
    entry => { entry.audio = {available: true, url: ''}; },
  ]) {
    const entry = bank(1)[0];
    modify(entry);
    const page = await ready([entry]);
    assert.equal(page.nodes['[data-spelling-start]'].disabled, true);
    assert.equal(page.nodes['[data-spelling-retry]'].hidden, false);
  }
});
