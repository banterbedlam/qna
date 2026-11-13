const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const source = fs.readFileSync(path.join(__dirname, '../../assets/js/spelling.js'), 'utf8');

class Element {
  constructor(tag, document) {
    this.tagName = tag.toUpperCase();
    this.document = document;
    this.children = [];
    this.dataset = {};
    this.attributes = {};
    this.callbacks = {};
    this.hidden = false;
    this.disabled = false;
    this.ownText = '';
  }

  get textContent() { return this.ownText + this.children.map(child => child.textContent).join(''); }
  set textContent(value) { this.children.forEach(child => { child.parent = null; }); this.children = []; this.ownText = String(value); }
  set innerHTML(value) { throw new Error('Unsafe HTML assignment'); }
  appendChild(child) {
    if (child.tagName === 'FRAGMENT') {
      [...child.children].forEach(entry => this.appendChild(entry));
      return child;
    }
    if (child.parent) child.parent.children = child.parent.children.filter(entry => entry !== child);
    child.parent = this;
    this.children.push(child);
    return child;
  }
  replaceChildren(...children) {
    this.textContent = '';
    children.forEach(child => this.appendChild(child));
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return this.attributes[name]; }
  addEventListener(event, callback) { (this.callbacks[event] ||= []).push(callback); }
  dispatch(event, properties = {}) {
    const eventObject = {detail: 1, preventDefault() { this.defaultPrevented = true; }, ...properties};
    for (const callback of this.callbacks[event] || []) callback(eventObject);
    return eventObject;
  }
  click(properties = {}) { if (!this.disabled) this.dispatch('click', properties); }
  focus() { this.document.activeElement = this; }
  matches(selector) {
    if (selector.startsWith('#')) return this.id === selector.slice(1);
    if (selector.startsWith('.')) return (this.className || '').split(' ').includes(selector.slice(1));
    const data = selector.match(/^\[data-([^\]]+)\]$/);
    if (data) {
      const name = data[1].replace(/-([a-z])/g, (_, letter) => letter.toUpperCase());
      return Object.hasOwn(this.dataset, name);
    }
    return this.tagName.toLowerCase() === selector;
  }
  querySelectorAll(selector) {
    const selectors = selector.split(',').map(entry => entry.trim());
    const found = [];
    function visit(parent) {
      for (const child of parent.children) {
        if (selectors.some(entry => child.matches(entry))) found.push(child);
        visit(child);
      }
    }
    visit(this);
    return found;
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
}

function word(identity, spelling, playable = false) {
  const audio = {available: playable, ...(playable ? {url: `/practice/audio/spelling/${identity}/word.mp3`} : {})};
  function clue(text, field) {
    return [{id: 'primary', text, audio: {available: playable, ...(playable ? {url: `/practice/audio/spelling/${identity}/${field}/primary.mp3`} : {})}}];
  }
  return {
    id: identity, part_id: 'part-01', word: spelling, audio,
    definitions: clue(`Meaning of ${spelling}.`, 'definitions'),
    sentences: clue(`We say ${spelling} aloud.`, 'sentences'),
    parts_of_speech: clue('noun', 'parts-of-speech'), origins: [],
  };
}

function dataset(words) { return {schema_version: 1, part: {id: 'part-01'}, words}; }

function setup(responses, options = {}) {
  const listeners = {};
  const documentListeners = {};
  const requests = [];
  const audio = [];
  const timeouts = [];
  const intervals = new Map();
  const time = {monotonic: 0, wall: 100000};
  let teacher = options.teacher || false;
  const document = {
    hidden: false,
    createElement(tag) { return new Element(tag, document); },
    createDocumentFragment() { return new Element('fragment', document); },
    addEventListener(event, callback) { documentListeners[event] = callback; },
  };
  const part = new Element('div', document);
  part.dataset = {spellingPart: '', wordsUrl: '/practice/spelling/part-01/words.json', partId: 'part-01'};
  document.querySelectorAll = () => [part];
  const nodes = {};
  function add(parent, tag, attribute) {
    const node = new Element(tag, document);
    if (attribute.startsWith('#')) node.id = attribute.slice(1);
    else node.dataset[attribute.slice(6, -1).replace(/-([a-z])/g, (_, letter) => letter.toUpperCase())] = '';
    parent.appendChild(node);
    nodes[attribute] = node;
    return node;
  }
  add(part, 'details', '[data-spelling-instructions]');
  add(part, 'p', '[data-spelling-role]');
  add(part, 'p', '[data-spelling-announcement]');
  const stage = add(part, 'div', '[data-spelling-stage]');
  const preview = add(stage, 'section', '[data-spelling-preview]');
  const start = add(preview, 'button', '[data-spelling-start]');
  start.disabled = true;
  add(preview, 'p', '#spelling-availability');
  add(preview, 'ul', '[data-spelling-word-list]');
  add(preview, 'button', '[data-spelling-retry]').hidden = true;
  const window = {
    get localStorage() {
      if (options.blockStorage) throw new Error('Storage blocked');
      return {getItem() { return teacher ? 'true' : null; }};
    },
    addEventListener(event, callback) { listeners[event] = callback; },
    setInterval(callback) { const identity = Symbol(); intervals.set(identity, callback); return identity; },
    clearInterval(identity) { intervals.delete(identity); },
    setTimeout(callback) { timeouts.push(callback); },
  };
  class FakeAudio {
    constructor() { this.callbacks = {}; this.paused = true; this.playCalls = 0; audio.push(this); }
    addEventListener(event, callback) { this.callbacks[event] = callback; }
    play() {
      this.paused = false;
      this.playCalls += 1;
      return options.play ? options.play(this) : Promise.resolve();
    }
    pause() { this.paused = true; }
    removeAttribute(name) { if (name === 'src') this.src = ''; }
    load() { this.loaded = true; }
    emit(event) { this.callbacks[event]?.(); }
  }
  const fetch = async url => {
    requests.push(url);
    const response = responses.shift();
    if (response instanceof Error) throw response;
    return {ok: true, async json() { return response; }};
  };
  class FakeDate extends Date { static now() { return time.wall; } }
  vm.runInNewContext(source, {window, document, fetch, Audio: FakeAudio, performance: {now: () => time.monotonic}, Date: FakeDate});
  return {
    part, nodes, requests, listeners, document, audio, intervals,
    setTeacher(value) { teacher = value; },
    elapse(monotonic, wall = monotonic) { time.monotonic += monotonic; time.wall += wall; },
    tick() { for (const callback of intervals.values()) callback(); },
    unlock() { while (timeouts.length) timeouts.shift()(); },
    setHidden(hidden) { document.hidden = hidden; documentListeners.visibilitychange(); },
    control(text) { return part.querySelectorAll('button').find(node => node.textContent === text); },
  };
}

async function settle() { await new Promise(setImmediate); }

module.exports = {word, dataset, setup, settle};
