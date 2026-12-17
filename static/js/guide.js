/* Guide AIN Farm — widget de conversation et panneau vitrine.
   Le moteur reste côté serveur : aucune clé, aucun appel à une IA externe. */
(() => {
  "use strict";

  const root = document.querySelector("[data-guide]");
  if (!root) return;

  const panel = root.querySelector("[data-guide-panel]") || root.querySelector(".guide-panel");
  const launcher = root.querySelector("[data-guide-launcher]");
  const closeButton = root.querySelector("[data-guide-close]");
  const form = root.querySelector("[data-guide-form]");
  const input = root.querySelector("[data-guide-input]");
  const submit = root.querySelector("[data-guide-submit]");
  const chat = root.querySelector("[data-guide-chat]");
  const suggestionsBox = root.querySelector("[data-guide-suggestions]");
  const poseImage = root.querySelector("[data-guide-pose]");
  const errorBox = root.querySelector("[data-guide-error]");
  const askUrl = root.dataset.guideAskUrl;
  const voteUrl = root.dataset.guideVoteUrl;
  const maxLength = 500;
  const state = { busy: false, typingNode: null };

  const POSES = ["welcome", "standard", "thinking", "pointing", "presenting", "confirm"];

  function setPose(name) {
    if (!poseImage || !POSES.includes(name)) return;
    const url = root.dataset[`pose${name.charAt(0).toUpperCase()}${name.slice(1)}`];
    if (url) poseImage.src = url;
  }

  function showError(message) {
    if (!errorBox) return;
    errorBox.textContent = message || "";
    errorBox.hidden = !message;
  }

  function scrollChat() {
    window.requestAnimationFrame(() => {
      chat.scrollTop = chat.scrollHeight;
    });
  }

  function resizeInput() {
    if (!input) return;
    input.style.height = "auto";
    input.style.height = `${Math.min(input.scrollHeight, 108)}px`;
  }

  function openGuide(trigger) {
    if (!panel.hidden) return;
    panel.hidden = false;
    root.dataset.open = "true";
    if (launcher) launcher.setAttribute("aria-expanded", "true");
    state.opener = trigger || launcher;
    scrollChat();
    window.setTimeout(() => input && input.focus({ preventScroll: true }), 80);
  }

  function closeGuide(returnFocus = true) {
    if (panel.hidden) return;
    panel.hidden = true;
    root.dataset.open = "false";
    if (launcher) launcher.setAttribute("aria-expanded", "false");
    if (returnFocus) {
      const target = state.opener && document.contains(state.opener) ? state.opener : launcher;
      if (target) target.focus({ preventScroll: true });
    }
  }

  function addUserMessage(text) {
    const message = document.createElement("div");
    message.className = "guide-message guide-message--user";
    const label = document.createElement("span");
    label.className = "sr-only";
    label.textContent = "Vous : ";
    message.append(label, document.createTextNode(text));
    chat.append(message);
    scrollChat();
  }

  function showTyping() {
    const typing = document.createElement("div");
    typing.className = "guide-message guide-message--bot guide-typing";
    typing.setAttribute("data-guide-typing", "");
    typing.innerHTML = (
      '<span class="guide-typing__dots" aria-hidden="true"><i></i><i></i><i></i></span>' +
      '<span class="sr-only">Awaïdi cherche la réponse…</span>'
    );
    state.typingNode = typing;
    chat.append(typing);
    scrollChat();
  }

  function removeTyping() {
    if (state.typingNode) {
      state.typingNode.remove();
      state.typingNode = null;
    }
  }

  async function postJson(url, payload) {
    const tokenNode = form ? form.querySelector('[name="csrfmiddlewaretoken"]') : null;
    const headers = { "Content-Type": "application/json", "Accept": "application/json" };
    if (tokenNode) headers["X-CSRFToken"] = tokenNode.value;
    const response = await fetch(url, {
      method: "POST",
      headers,
      credentials: "same-origin",
      body: JSON.stringify(payload),
    });
    let data = null;
    try {
      data = await response.json();
    } catch (error) {
      data = null;
    }
    if (!response.ok || !data || !data.ok) {
      const message = (data && data.error) || "Je n’arrive pas à répondre pour le moment. Réessayez dans un instant.";
      const failure = new Error(message);
      failure.status = response.status;
      throw failure;
    }
    return data;
  }

  function makeIcon(name) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", `#i-${name}`);
    svg.append(use);
    return svg;
  }

  function addFeedback(container, questionId) {
    const feedback = document.createElement("div");
    feedback.className = "guide-feedback";
    const prompt = document.createElement("span");
    prompt.textContent = "Cette réponse vous a-t-elle aidé ?";
    feedback.append(prompt);
    const buttons = document.createElement("div");
    buttons.className = "guide-feedback__buttons";
    [
      { value: "helpful", label: "Oui", icon: "thumb-up" },
      { value: "unhelpful", label: "Pas assez", icon: "thumb-down" },
    ].forEach((item) => {
      const button = document.createElement("button");
      button.type = "button";
      button.dataset.guideVote = item.value;
      button.setAttribute("aria-label", `Réponse ${item.value === "helpful" ? "utile" : "pas assez complète"}`);
      button.append(makeIcon(item.icon), document.createTextNode(item.label));
      button.addEventListener("click", () => sendVote(button, questionId, item.value, feedback));
      buttons.append(button);
    });
    feedback.append(buttons);
    container.append(feedback);
  }

  function sendVote(button, questionId, value, feedback) {
    feedback.querySelectorAll("button").forEach((item) => { item.disabled = true; });
    postJson(voteUrl, { question_id: questionId, value })
      .then(() => {
        buttonsToThanks(feedback);
      })
      .catch((error) => {
        feedback.querySelectorAll("button").forEach((item) => { item.disabled = false; });
        showError(error.message);
      });
  }

  function buttonsToThanks(feedback) {
    feedback.replaceChildren();
    const thanks = document.createElement("span");
    thanks.className = "guide-feedback__thanks";
    thanks.append(makeIcon("check"), document.createTextNode("Merci pour votre retour."));
    feedback.append(thanks);
  }

  function buildBotMessage(data) {
    const wrap = document.createElement("div");
    wrap.className = "guide-message guide-message--bot guide-answer";
    const body = document.createElement("div");
    body.className = "guide-answer__body";
    const paragraphs = Array.isArray(data.answer) ? data.answer : [String(data.answer || "")];
    paragraphs.forEach((paragraph) => {
      String(paragraph).split(/\n+/).forEach((line) => {
        const text = line.trim();
        if (!text) return;
        const node = document.createElement("p");
        node.textContent = text;
        body.append(node);
      });
    });
    if (data.cta && data.cta.url) {
      const link = document.createElement("a");
      link.className = "guide-answer__cta";
      link.href = data.cta.url;
      link.append(document.createTextNode(data.cta.label || "Découvrir"), makeIcon("arrow-right"));
      body.append(link);
    }
    wrap.append(body);
    if (data.answered && data.question_id) {
      addFeedback(wrap, data.question_id);
    }
    return wrap;
  }

  function renderSuggestions(items) {
    if (!suggestionsBox) return;
    suggestionsBox.replaceChildren();
    (items || []).forEach((item) => {
      if (!item || !item.label || !item.question) return;
      const button = document.createElement("button");
      button.type = "button";
      button.className = "guide-suggestion";
      button.dataset.guideSuggest = item.question;
      button.textContent = item.label;
      suggestionsBox.append(button);
    });
    suggestionsBox.hidden = !suggestionsBox.children.length;
  }

  async function ask(rawQuestion) {
    const question = String(rawQuestion || "").replace(/\s+/g, " ").trim();
    if (state.busy) return;
    if (!question) {
      showError("Écrivez une question pour commencer.");
      if (input) input.focus({ preventScroll: true });
      return;
    }
    if (question.length > maxLength) {
      showError(`Votre question est trop longue (${maxLength} caractères maximum).`);
      return;
    }
    clearTimeout(state.errorTimer);
    showError("");
    state.busy = true;
    if (submit) submit.disabled = true;
    if (input) input.setAttribute("aria-busy", "true");
    addUserMessage(question);
    if (input) { input.value = ""; resizeInput(); }
    if (suggestionsBox) suggestionsBox.hidden = true;
    setPose("thinking");
    showTyping();
    try {
      const data = await postJson(askUrl, { question });
      removeTyping();
      setPose(data.pose || "standard");
      chat.append(buildBotMessage(data));
      renderSuggestions(data.suggestions);
      scrollChat();
    } catch (error) {
      removeTyping();
      setPose("standard");
      const fallback = document.createElement("div");
      fallback.className = "guide-message guide-message--bot guide-message--error";
      const text = document.createElement("p");
      text.textContent = error.message || "Je n’arrive pas à répondre pour le moment. Réessayez dans un instant.";
      fallback.append(text);
      chat.append(fallback);
      scrollChat();
      showError(error.message);
    } finally {
      state.busy = false;
      if (submit) submit.disabled = false;
      if (input) input.removeAttribute("aria-busy");
    }
  }

  if (launcher) {
    launcher.addEventListener("click", () => {
      if (panel.hidden) openGuide(launcher);
      else closeGuide();
    });
  }
  if (closeButton) closeButton.addEventListener("click", () => closeGuide());

  document.querySelectorAll("[data-guide-open]").forEach((button) => {
    button.addEventListener("click", (event) => {
      event.preventDefault();
      const prompt = button.dataset.guidePrompt;
      openGuide(button);
      if (prompt) window.setTimeout(() => ask(prompt), 90);
    });
  });

  if (form) {
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      ask(input ? input.value : "");
    });
  }
  if (input) {
    input.addEventListener("input", () => {
      resizeInput();
      if (errorBox && !errorBox.hidden) showError("");
    });
    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        form.requestSubmit();
      }
    });
  }
  if (suggestionsBox) {
    suggestionsBox.addEventListener("click", (event) => {
      const button = event.target.closest("[data-guide-suggest]");
      if (button && !state.busy) ask(button.dataset.guideSuggest);
    });
  }
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !panel.hidden) closeGuide();
  });
  document.addEventListener("click", (event) => {
    if (panel.hidden) return;
    if (root.contains(event.target)) return;
    if (event.target.closest && event.target.closest("[data-guide-open]")) return;
    closeGuide(false);
  });
})();
