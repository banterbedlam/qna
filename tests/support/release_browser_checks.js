(async function () {
  "use strict";

  var failures = [];
  var checks = 0;
  var fixture = window.releaseFixture;
  function check(condition, message) {
    checks += 1;
    if (!condition) { failures.push(message); }
  }
  function delay() { return new Promise(function (resolve) { setTimeout(resolve, 25); }); }
  function button(text) {
    return Array.from(document.querySelectorAll("button")).find(function (node) { return node.textContent === text; });
  }
  function ticks(text) {
    var match = text.match(/(\d+):(\d+)\.(\d)/);
    return Number(match[1]) * 600 + Number(match[2]) * 10 + Number(match[3]);
  }
  function fits() {
    check(document.documentElement.scrollWidth <= document.documentElement.clientWidth, "Horizontal overflow");
  }
  try {
    await new Promise(function (resolve) { window.addEventListener("load", resolve); });
    if (window.parent !== window) { check(innerWidth === 320, "Actual 320px viewport"); }
    if (fixture.mode === "login") {
      var password = document.querySelector("#password");
      button("Show").click();
      check(password.type === "text", "Password visibility");
      button("Hide").click();
      check(password.type === "password", "Password hiding");
      document.querySelector("#username").value = "wrong";
      password.value = "wrong";
      document.querySelector("[data-login-form]").dispatchEvent(new Event("submit", {cancelable: true}));
      check(!document.querySelector("[data-login-error]").hidden, "Invalid-login feedback");
      check(document.activeElement === password && password.value === "", "Invalid-login focus and clearing");
    } else if (fixture.mode === "math") {
      var teacher = document.querySelector("[data-teacher-only]");
      check(teacher && !teacher.hidden, "Persisted teacher answers");
      var tabs = Array.from(document.querySelectorAll('[role="tab"]'));
      check(tabs.length === 2, "Both math answer tabs exist");
      tabs[1].click();
      check(tabs[1].getAttribute("aria-selected") === "true", "Detailed tab click");
      check(!document.getElementById(tabs[1].getAttribute("aria-controls")).hidden, "Detailed panel shown");
      tabs[1].dispatchEvent(new KeyboardEvent("keydown", {key: "Home", bubbles: true, cancelable: true}));
      check(document.activeElement === tabs[0], "Home key tab focus");
      check(tabs[0].getAttribute("aria-selected") === "true", "Simple tab selection");
    } else {
      var part = document.querySelector("[data-spelling-part]");
      var start = button("Start Quiz");
      check(part.querySelectorAll("[data-spelling-word-list] li").length === 249, "Full preview count");
      check(fixture.requests.length === 1 && fixture.requests[0] === part.dataset.wordsUrl, "Scoped JSON request");
      check(fixture.players.length === 0, "No eager audio or autoplay");
      check(!part.querySelector("input, textarea, form"), "No answer form");
      fits();
      if (fixture.mode === "unrecorded") {
        check(start.disabled, "Start disabled without recordings");
        check(document.querySelector("#spelling-availability").textContent.includes("Practice will be available when pronunciation recordings are ready."), "Missing-audio explanation");
      } else {
        check(!start.disabled, "Recorded fixture playable");
        start.click();
        check(!part.querySelector("[data-spelling-preview]"), "Preview removed");
        check(document.activeElement.id === "spelling-question-title", "Question focus");
        check(part.querySelector("progress").max === 10, "Ten questions");
        if (fixture.mode === "teacher") {
          var spelling = part.querySelector("[data-spelling-teacher-word]").textContent;
          var entry = fixture.dataset.words.find(function (word) { return word.word === spelling; });
          check(entry && part.textContent.includes(entry.definitions[0].text), "Teacher word and definition");
          localStorage.removeItem("math-practice.teacher-auth");
          window.dispatchEvent(new StorageEvent("storage", {key: "math-practice.teacher-auth"}));
          check(!part.querySelector(".spelling__target, .spelling__transcript"), "Role change removes answer nodes");
          localStorage.setItem("math-practice.teacher-auth", "true");
          window.dispatchEvent(new StorageEvent("storage", {key: "math-practice.teacher-auth"}));
        }
        for (var index = 0; index < 10; index += 1) {
          var question = part.querySelector("[data-spelling-question]");
          if (fixture.mode !== "teacher") {
            check(!question.querySelector(".spelling__target, .spelling__transcript"), "No student answer nodes");
            fixture.dataset.words.slice(0, 12).forEach(function (word) {
              check(!question.textContent.includes(word.word), "No active student answer: " + word.id);
            });
          }
          if (index === 0) {
            button("Play word").click();
            await delay();
            check(fixture.players.length === 1 && !fixture.players[0].paused, "Gesture-driven audio request");
            button("Play definition 1").click();
            check(fixture.players[0].paused, "Old player stopped");
            button("Stop audio").click();
            check(fixture.players[1].paused, "Stop audio control");
            check(Array.from(question.querySelectorAll("button")).every(function (node) { return node.getBoundingClientRect().height >= 44; }), "44px control heights");
            fits();
          }
          await delay();
          var next = part.querySelector("[data-spelling-next]");
          check(next.textContent === (index === 9 ? "Finish Quiz" : "Next Question"), "Next/finish label");
          next.click();
          next.click();
          await delay();
        }
        var rows = Array.from(part.querySelectorAll("tbody tr"));
        check(rows.length === 10, "Ten result rows");
        check(new Set(rows.map(function (row) { return row.children[1].textContent; })).size === 10, "Distinct result words");
        var total = part.querySelector("[data-spelling-total]");
        check(rows.reduce(function (sum, row) { return sum + ticks(row.children[2].textContent); }, 0) === ticks(total.textContent), "Per-word times reconcile");
        check(total === part.querySelector("[data-spelling-results]").lastElementChild, "Total last");
        check(document.activeElement.id === "spelling-results-title", "Result focus");
        fits();
        button("Start New Quiz").click();
        await delay();
        check(part.querySelectorAll("[data-spelling-word-list] li").length === 249, "Restart preview");
        check(fixture.requests.length === 1, "Restart reuses JSON");
      }
    }
    fits();
  } catch (error) {
    failures.push(String(error.stack || error));
  }
  var report = document.createElement("pre");
  report.id = "release-verification";
  report.textContent = JSON.stringify({mode: fixture.mode, checks: checks, failures: failures, width: innerWidth});
  document.body.appendChild(report);
  if (window.parent !== window) { parent.postMessage({releaseVerification: report.textContent}, "*"); }
})();
