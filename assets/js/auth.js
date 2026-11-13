(function () {
  "use strict";

  var AUTH_KEY = "math-practice.teacher-auth";
  var USERNAME = "bebek";
  var PASSWORD = "kwekkwek";
  var LOGGED_IN_VALUE = "true";

  function isLoggedInAtLoad() {
    try {
      return window.localStorage.getItem(AUTH_KEY) === LOGGED_IN_VALUE;
    } catch (error) {
      return false;
    }
  }

  function setLoggedIn() {
    window.localStorage.setItem(AUTH_KEY, LOGGED_IN_VALUE);
  }

  function logout() {
    try {
      window.localStorage.removeItem(AUTH_KEY);
    } finally {
      window.location.reload();
    }
  }

  function renderMath(root) {
    if (typeof window.renderMathInElement !== "function") {
      return;
    }

    window.renderMathInElement(root || document.body, {
      delimiters: [
        { left: "$$", right: "$$", display: true },
        { left: "\\[", right: "\\]", display: true },
        { left: "\\(", right: "\\)", display: false }
      ],
      throwOnError: false
    });
  }

  function exercisesUrl() {
    var brand = document.querySelector(".brand");
    var base = brand ? brand.getAttribute("href") : "/";
    return base.replace(/\/?$/, "/") + "exercises/";
  }

  document.addEventListener("DOMContentLoaded", function () {
    var loggedIn = isLoggedInAtLoad();
    var teacherBlocks = document.querySelectorAll("[data-teacher-only]");
    var logoutButtons = document.querySelectorAll("[data-logout]");
    var loginForm = document.querySelector("[data-login-form]");
    var loginError = document.querySelector("[data-login-error]");
    var alreadyLoggedIn = document.querySelector("[data-already-logged-in]");
    var passwordToggle = document.querySelector("[data-toggle-password]");
    var passwordInput = document.getElementById("password");

    renderMath(document.body);

    if (loggedIn) {
      teacherBlocks.forEach(function (block) {
        block.hidden = false;
      });
      logoutButtons.forEach(function (button) {
        button.hidden = false;
        button.addEventListener("click", logout);
      });
      if (alreadyLoggedIn) {
        alreadyLoggedIn.hidden = false;
      }
      if (loginForm) {
        loginForm.hidden = true;
      }
      renderMath(document.body);
    }

    if (!loggedIn) {
      logoutButtons.forEach(function (button) {
        button.hidden = true;
      });
    }

    if (passwordToggle && passwordInput) {
      passwordToggle.addEventListener("click", function () {
        var showing = passwordInput.type === "text";
        passwordInput.type = showing ? "password" : "text";
        passwordToggle.textContent = showing ? "Show" : "Hide";
        passwordToggle.setAttribute("aria-pressed", String(!showing));
      });
    }

    if (loginForm) {
      loginForm.addEventListener("submit", function (event) {
        event.preventDefault();
        var formData = new FormData(loginForm);
        var username = String(formData.get("username") || "");
        var password = String(formData.get("password") || "");

        if (username === USERNAME && password === PASSWORD) {
          setLoggedIn();
          passwordInput.value = "";
          window.location.assign(exercisesUrl());
          return;
        }

        if (loginError) {
          loginError.hidden = false;
        }
        if (passwordInput) {
          passwordInput.value = "";
          passwordInput.focus();
        }
      });
    }
  });
})();
