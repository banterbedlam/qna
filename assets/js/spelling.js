(function () {
  "use strict";

  var teacherAuthKey = "math-practice.teacher-auth";
  var playedWordsKey = "spelling-bee.played-words.v1.";
  var clueFields = [
    {key: "definitions", title: "Definitions", label: "definition"},
    {key: "sentences", title: "Example sentences", label: "example sentence"},
    {key: "parts_of_speech", title: "Parts of speech", label: "part of speech"},
    {key: "origins", title: "Language(s) of origin", label: "origin"}
  ];

  function isTeacher() {
    try {
      return window.localStorage.getItem(teacherAuthKey) === "true";
    } catch (error) {
      return false;
    }
  }

  function shuffled(words) {
    var result = words.slice();
    for (var index = result.length - 1; index > 0; index -= 1) {
      var randomIndex = Math.floor(Math.random() * (index + 1));
      var previous = result[index];
      result[index] = result[randomIndex];
      result[randomIndex] = previous;
    }
    return result;
  }

  function hasAudio(audio) {
    return !!(audio && audio.available === true && typeof audio.url === "string" && audio.url.trim());
  }

  function validAudio(audio) {
    return !!(audio && typeof audio.available === "boolean" && (!audio.available || hasAudio(audio)));
  }

  function element(tag, text, className) {
    var node = document.createElement(tag);
    if (text !== undefined) { node.textContent = text; }
    if (className) { node.className = className; }
    return node;
  }

  function button(text, callback, className) {
    var node = element("button", text, className || "secondary-button");
    node.type = "button";
    node.addEventListener("click", callback);
    node.addEventListener("keydown", function (event) {
      if (event.repeat && (event.key === "Enter" || event.key === " ")) { event.preventDefault(); }
    });
    return node;
  }

  function formatTime(ticks) {
    var minutes = Math.floor(ticks / 600);
    var seconds = Math.floor(ticks % 600 / 10);
    return String(minutes).padStart(2, "0") + ":" + String(seconds).padStart(2, "0") + "." + ticks % 10;
  }

  function elapsedClock() {
    var previousMonotonic = performance.now();
    var previousWall = Date.now();
    var previousHidden = document.hidden;
    var elapsed = 0;
    return function () {
      var monotonic = performance.now();
      var wall = Date.now();
      var monotonicDelta = Math.max(0, monotonic - previousMonotonic);
      var wallDelta = Math.max(0, wall - previousWall);
      elapsed += previousHidden ? Math.max(monotonicDelta, wallDelta) : monotonicDelta;
      previousMonotonic = monotonic;
      previousWall = wall;
      previousHidden = document.hidden;
      return elapsed;
    };
  }

  document.querySelectorAll("[data-spelling-part]").forEach(function (part) {
    var roleMessage = part.querySelector("[data-spelling-role]");
    var wordList = part.querySelector("[data-spelling-word-list]");
    var availability = part.querySelector("#spelling-availability");
    var retry = part.querySelector("[data-spelling-retry]");
    var start = part.querySelector("[data-spelling-start]");
    var preview = part.querySelector("[data-spelling-preview]");
    var stage = part.querySelector("[data-spelling-stage]");
    var instructions = part.querySelector("[data-spelling-instructions]");
    var announcement = part.querySelector("[data-spelling-announcement]");
    var datasetPromise;
    var vocabulary = [];
    var state = "loading";
    var queue = [];
    var currentIndex = 0;
    var questionVersion = 0;
    var durations = [];
    var playedWordIDs = new Set();
    var clock;
    var questionStarted = 0;
    var timer;
    var timerNode;
    var transitionLocked = false;
    var playbackToken = 0;
    var playback;
    var audioStatus;
    var stopButton;
    var wordDisplay;
    var transcripts = [];

    function readPlayedWordIDs(playableWords) {
      try {
        var stored = JSON.parse(window.localStorage.getItem(playedWordsKey + part.dataset.partId) || "[]");
        if (!Array.isArray(stored)) { return new Set(); }
        var playableIDs = new Set(playableWords.map(function (word) { return word.id; }));
        return new Set(stored.filter(function (identity) { return playableIDs.has(identity); }));
      } catch (error) {
        return new Set();
      }
    }

    function savePlayedWordIDs() {
      try {
        window.localStorage.setItem(playedWordsKey + part.dataset.partId, JSON.stringify(Array.from(playedWordIDs)));
      } catch (error) {
        return;
      }
    }

    function loadWords() {
      if (datasetPromise) { return datasetPromise; }
      availability.textContent = "Loading the word bank…";
      retry.hidden = true;
      datasetPromise = fetch(part.dataset.wordsUrl)
        .then(function (response) {
          if (!response.ok) { throw new Error("Word bank request failed"); }
          return response.json();
        })
        .then(function (dataset) {
          if (!dataset || dataset.schema_version !== 1 || !dataset.part || dataset.part.id !== part.dataset.partId || !Array.isArray(dataset.words)) {
            throw new Error("Invalid word bank");
          }
          var seen = new Set();
          dataset.words.forEach(function (word) {
            if (!word || typeof word.id !== "string" || !/^sb-[0-9]{4,}$/.test(word.id) || typeof word.word !== "string" || !word.word.trim() || seen.has(word.id) || word.part_id !== dataset.part.id || !validAudio(word.audio)) {
              throw new Error("Invalid word bank entry");
            }
            seen.add(word.id);
            if (word.origin_explanation !== undefined && (typeof word.origin_explanation !== "string" || !word.origin_explanation.trim())) {
              throw new Error("Invalid origin explanation");
            }
            if (word.origin_sources !== undefined && (!Array.isArray(word.origin_sources) || word.origin_sources.some(function (source) {
              return typeof source !== "string" || !/^https:\/\/[^/\s?#]+[^\s]*$/.test(source);
            }))) { throw new Error("Invalid origin sources"); }
            clueFields.forEach(function (field) {
              var clues = word[field.key];
              if (field.key === "origins" && clues === undefined) { return; }
              if (!Array.isArray(clues) || (field.key !== "origins" && clues.length === 0)) {
                throw new Error("Invalid word clues");
              }
              var clueIDs = new Set();
              clues.forEach(function (clue) {
                if (!clue || typeof clue.id !== "string" || !/^[a-z][a-z0-9-]*$/.test(clue.id) || clueIDs.has(clue.id) || typeof clue.text !== "string" || !clue.text.trim() || !validAudio(clue.audio)) {
                  throw new Error("Invalid word clue");
                }
                clueIDs.add(clue.id);
              });
            });
          });
          return dataset;
        });
      return datasetPromise;
    }

    function showPreview() {
      state = "loading";
      start.disabled = true;
      stage.replaceChildren(preview);
      return loadWords().then(function (dataset) {
        if (state !== "loading") { return; }
        vocabulary = dataset.words;
        var fragment = document.createDocumentFragment();
        shuffled(vocabulary).forEach(function (word) { fragment.appendChild(element("li", word.word)); });
        wordList.replaceChildren(fragment);
        var playable = vocabulary.filter(function (word) { return hasAudio(word.audio); }).length;
        var message = vocabulary.length + " words · " + playable + " with pronunciation recordings. ";
        if (!vocabulary.length) {
          message = "No words are available in this part yet.";
        } else if (!playable) {
          message += "Practice will be available when pronunciation recordings are ready.";
        } else if (playable < 10) {
          message += "This quiz will use all " + playable + " available " + (playable === 1 ? "word" : "words") + " instead of 10.";
        } else {
          message += "Each quiz selects 10 different words. Spell aloud and advance when ready.";
        }
        availability.textContent = message;
        start.disabled = playable === 0;
        state = "preview";
      }).catch(function () {
        datasetPromise = null;
        state = "error";
        availability.textContent = "The word bank could not be loaded. Please try again.";
        retry.hidden = false;
      });
    }

    function stopPlayback() {
      playbackToken += 1;
      if (playback) {
        playback.audio.pause();
        playback.audio.removeAttribute("src");
        playback.audio.load();
        playback = null;
      }
      if (stopButton) { stopButton.disabled = true; }
    }

    function playClip(audio, label) {
      if (state !== "asking" || !hasAudio(audio)) { return; }
      stopPlayback();
      var token = playbackToken;
      audioStatus.textContent = "Loading " + label + "…";
      try {
        var player = new Audio();
        player.preload = "none";
        playback = {audio: player};
        stopButton.disabled = false;
        function current() { return token === playbackToken && state === "asking"; }
        function failed() {
          if (current()) {
            stopPlayback();
            audioStatus.textContent = "Audio could not be played. Try playing it again, or continue when you are ready.";
          }
        }
        function playing() {
          if (current()) {
            if (label === "word" && questionStarted === null) {
              questionStarted = clock();
              updateTimer();
            }
            if (label === "word" && !playedWordIDs.has(queue[currentIndex].id)) {
              playedWordIDs.add(queue[currentIndex].id);
              savePlayedWordIDs();
            }
            audioStatus.textContent = "Playing " + label + ".";
          }
        }
        player.addEventListener("playing", playing);
        player.addEventListener("waiting", function () {
          if (current()) { audioStatus.textContent = "Loading " + label + "…"; }
        });
        player.addEventListener("error", failed);
        player.addEventListener("ended", function () {
          if (current()) {
            stopPlayback();
            audioStatus.textContent = "Playback finished. You can play it again.";
          }
        });
        player.src = audio.url;
        var promise = player.play();
        if (promise && typeof promise.then === "function") { promise.then(playing).catch(failed); }
      } catch (error) {
        stopPlayback();
        audioStatus.textContent = "Audio is unavailable. Try playing it again, or continue when you are ready.";
      }
    }

    function audioControl(audio, label) {
      var version = questionVersion;
      var control = button("Play " + label, function () {
        if (version === questionVersion) { playClip(audio, label); }
      });
      control.disabled = !hasAudio(audio);
      return control;
    }

    function renderTeacherText() {
      if (state !== "asking") { return; }
      var teacher = isTeacher();
      wordDisplay.replaceChildren();
      if (teacher) { wordDisplay.appendChild(element("p", queue[currentIndex].word, "spelling__target")); }
      transcripts.forEach(function (entry) {
        entry.node.replaceChildren();
        if (teacher) {
          if (entry.heading) { entry.node.appendChild(element("h4", entry.heading)); }
          if (entry.text) { entry.node.appendChild(element("p", entry.text, "spelling__transcript")); }
          (entry.sources || []).forEach(function (source, index) {
            var link = element("a", "Source " + (index + 1));
            link.href = source;
            entry.node.appendChild(link);
            entry.node.appendChild(element("span", " "));
          });
        }
      });
    }

    function updateRole() {
      var teacher = isTeacher();
      part.dataset.spellingRole = teacher ? "teacher" : "student";
      roleMessage.textContent = teacher
        ? "Teacher view: words and clue text are shown during questions."
        : "Student view: words and clue text stay hidden during questions.";
      renderTeacherText();
    }

    function updateTimer() {
      if (state === "asking" && questionStarted !== null) {
        timerNode.textContent = formatTime(Math.round(Math.max(0, clock() - questionStarted) / 100));
      }
    }

    function stopTimer() {
      window.clearInterval(timer);
      timer = undefined;
    }

    function showResults() {
      state = "results";
      stopTimer();
      var panel = element("section", undefined, "spelling__panel");
      panel.dataset.spellingResults = "";
      var heading = element("h2", "Practice summary");
      heading.id = "spelling-results-title";
      heading.tabIndex = -1;
      panel.setAttribute("aria-labelledby", heading.id);
      panel.appendChild(heading);
      panel.appendChild(element("p", "These times are for your own reflection. This practice is not graded."));
      var restart = button("Start New Quiz", function () {
        if (state !== "results") { return; }
        stopPlayback();
        queue = [];
        durations = [];
        announcement.textContent = "Choose Start Quiz when you are ready to practice again.";
        showPreview().then(function () { start.focus(); });
      });
      restart.dataset.spellingRestart = "";
      panel.appendChild(restart);
      var table = element("table", undefined, "spelling__results");
      table.appendChild(element("caption", "Words and time spent"));
      var tableHead = element("thead");
      var headers = element("tr");
      ["Question", "Word", "Time"].forEach(function (text) {
        var header = element("th", text);
        header.scope = "col";
        headers.appendChild(header);
      });
      tableHead.appendChild(headers);
      table.appendChild(tableHead);
      var body = element("tbody");
      var total = 0;
      var previousTicks = 0;
      queue.forEach(function (word, index) {
        total += durations[index];
        var ticks = Math.round(total / 100);
        var row = element("tr");
        row.appendChild(element("td", String(index + 1)));
        row.appendChild(element("td", word.word));
        row.appendChild(element("td", formatTime(ticks - previousTicks)));
        body.appendChild(row);
        previousTicks = ticks;
      });
      table.appendChild(body);
      panel.appendChild(table);
      var totalTime = element("p", "Total time: " + formatTime(previousTicks), "spelling__total");
      totalTime.dataset.spellingTotal = "";
      panel.appendChild(totalTime);
      stage.replaceChildren(panel);
      announcement.textContent = "Practice complete. Review each word and your time below.";
      heading.focus();
    }

    function advanceQuestion(index, version, event) {
      if (state !== "asking" || transitionLocked || index !== currentIndex || version !== questionVersion || event.detail > 1) { return; }
      transitionLocked = true;
      var boundary = clock();
      durations.push(questionStarted === null ? 0 : Math.max(0, boundary - questionStarted));
      stopPlayback();
      if (currentIndex === queue.length - 1) {
        showResults();
      } else {
        currentIndex += 1;
        questionStarted = null;
        renderQuestion();
      }
      window.setTimeout(function () { transitionLocked = false; }, 0);
    }

    function renderQuestion() {
      var word = queue[currentIndex];
      var index = currentIndex;
      var version = ++questionVersion;
      var panel = element("section", undefined, "spelling__panel");
      panel.dataset.spellingQuestion = "";
      var heading = element("h2", "Question " + (index + 1) + " of " + queue.length);
      heading.id = "spelling-question-title";
      heading.tabIndex = -1;
      panel.setAttribute("aria-labelledby", heading.id);
      panel.appendChild(heading);
      var progress = element("progress");
      progress.max = queue.length;
      progress.value = index + 1;
      progress.setAttribute("aria-label", "Question progress");
      panel.appendChild(progress);
      var timerLabel = element("p", "Time on this word: ", "spelling__timer");
      timerNode = element("span", "00:00.0");
      timerNode.dataset.spellingTimer = "";
      timerLabel.appendChild(timerNode);
      panel.appendChild(timerLabel);
      wordDisplay = element("div", undefined, "spelling__teacher");
      wordDisplay.dataset.spellingTeacherWord = "";
      panel.appendChild(wordDisplay);
      panel.appendChild(element("p", "Listen to the word and clues, spell aloud, then choose the next button when you are ready."));
      var pronunciation = audioControl(word.audio, "word");
      pronunciation.className = "primary-button";
      panel.appendChild(pronunciation);
      stopButton = button("Stop audio", function () {
        stopPlayback();
        audioStatus.textContent = "Playback stopped.";
      });
      stopButton.disabled = true;
      panel.appendChild(stopButton);
      audioStatus = element("p", "Audio plays only when you choose a play button.", "spelling__audio-status");
      audioStatus.setAttribute("role", "status");
      panel.appendChild(audioStatus);
      transcripts = [];
      clueFields.forEach(function (field) {
        var group = element("section", undefined, "spelling__clues");
        group.appendChild(element("h3", field.title));
        var clues = word[field.key] || [];
        if (!clues.length) { group.appendChild(element("p", "This information is not available for this word.")); }
        clues.forEach(function (clue, clueIndex) {
          var entry = element("div", undefined, "spelling__clue");
          var label = field.label + " " + (clueIndex + 1);
          entry.appendChild(audioControl(clue.audio, label));
          if (!hasAudio(clue.audio)) { entry.appendChild(element("p", "Recording unavailable.")); }
          var transcript = element("div", undefined, "spelling__teacher");
          entry.appendChild(transcript);
          transcripts.push({node: transcript, text: clue.text});
          group.appendChild(entry);
        });
        if (field.key === "origins" && (word.origin_explanation || (word.origin_sources || []).length)) {
          var explanation = element("div", undefined, "spelling__teacher");
          explanation.dataset.spellingOriginExplanation = "";
          group.appendChild(explanation);
          transcripts.push({node: explanation, text: word.origin_explanation, sources: word.origin_sources, heading: "Origin explanation"});
        }
        panel.appendChild(group);
      });
      var next = button(index === queue.length - 1 ? "Finish Quiz" : "Next Question", function (event) {
        advanceQuestion(index, version, event);
      }, "primary-button");
      next.dataset.spellingNext = "";
      panel.appendChild(next);
      stage.replaceChildren(panel);
      updateRole();
      updateTimer();
      announcement.textContent = heading.textContent + ". Spell the word aloud.";
      heading.focus();
      if (typeof panel.scrollIntoView === "function") {
        panel.scrollIntoView({behavior: "smooth", block: "start"});
      }
    }

    function startQuiz(event) {
      if (state !== "preview" || event.detail > 1) { return; }
      var playableWords = vocabulary.filter(function (word) { return hasAudio(word.audio); });
      var questionCount = Math.min(10, playableWords.length);
      playedWordIDs = readPlayedWordIDs(playableWords);
      var unplayedWords = playableWords.filter(function (word) { return !playedWordIDs.has(word.id); });
      if (unplayedWords.length < questionCount) {
        playedWordIDs.clear();
        savePlayedWordIDs();
        unplayedWords = playableWords;
      }
      queue = shuffled(unplayedWords).slice(0, questionCount);
      if (!queue.length) { return; }
      stopPlayback();
      stopTimer();
      state = "asking";
      currentIndex = 0;
      durations = [];
      transitionLocked = false;
      instructions.open = false;
      clock = elapsedClock();
      questionStarted = null;
      renderQuestion();
      timer = window.setInterval(updateTimer, 100);
    }

    updateRole();
    showPreview();
    start.addEventListener("click", startQuiz);
    retry.addEventListener("click", showPreview);
    window.addEventListener("storage", function (event) {
      if (event.key === teacherAuthKey || event.key === null) { updateRole(); }
    });
    document.addEventListener("visibilitychange", function () {
      if (state === "asking") { updateTimer(); }
    });
    window.addEventListener("pagehide", function () {
      state = "abandoned";
      stopTimer();
      stopPlayback();
      queue = [];
      durations = [];
      stage.replaceChildren(preview);
      start.disabled = true;
    });
    window.addEventListener("pageshow", function (event) {
      updateRole();
      if (event.persisted) {
        announcement.textContent = "Your previous session ended. Start a new quiz when you are ready.";
        showPreview();
      }
    });
  });
})();
