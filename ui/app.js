/* ──────────────────────────────────────────────────────────────────────────
   AutoStream Assistant — Frontend Logic (Minimalist)
   ────────────────────────────────────────────────────────────────────────── */

(function () {
  "use strict";

  // ── State ─────────────────────────────────────────────────────────────────
  let sessionId = null;
  let isThinking = false;

  // ── DOM refs ───────────────────────────────────────────────────────────────
  const messagesArea    = document.getElementById("messagesArea");
  const userInput       = document.getElementById("userInput");
  const sendBtn         = document.getElementById("sendBtn");
  const fitScoreWidget  = document.getElementById("fitScoreWidget");
  const basicFill       = document.getElementById("basicFill");
  const proFill         = document.getElementById("proFill");
  const basicPct        = document.getElementById("basicPct");
  const proPct          = document.getElementById("proPct");
  const fitNote         = document.getElementById("fitNote");
  const resetBtn        = document.getElementById("resetBtn");

  // ── Icons (SVG strings) ───────────────────────────────────────────────────
  const ICON_CHECK = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="display:inline; margin-left:4px; vertical-align:middle; color:#3fb950;"><path d="M20 6 9 17l-5-5"/></svg>`;

  // ── Quick chips ────────────────────────────────────────────────────────────
  const QUICK_PROMPTS = [
    "Pricing plans",
    "Compare Pro vs Basic",
    "Free trial info",
    "I want to try Pro",
  ];

  // ── Init ──────────────────────────────────────────────────────────────────
  function init() {
    sessionId = localStorage.getItem("autostream_session") || crypto.randomUUID();
    localStorage.setItem("autostream_session", sessionId);
    messagesArea.innerHTML = "";
    renderWelcome();
    bindEvents();
  }

  // ── Event binding ─────────────────────────────────────────────────────────
  function bindEvents() {
    sendBtn.addEventListener("click", handleSend);

    userInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        handleSend();
      }
    });

    // Auto-grow textarea
    userInput.addEventListener("input", () => {
      userInput.style.height = "auto";
      userInput.style.height = Math.min(userInput.scrollHeight, 120) + "px";
    });

    resetBtn.addEventListener("click", resetConversation);
  }

  // ── Welcome flow ─────────────────────────────────────────────────────────
  async function renderWelcome() {
    isThinking = true;
    setInputDisabled(true);
    
    // Initial welcome message from the agent
    const introText = "Hello! I'm the AutoStream Assistant. I can help you find the right automated video editing tools for your content. \n\nHow can I help you today?";
    await typewriterMessage("bot", introText);
    
    // Show quick chips below the welcome message
    const chipsWrap = document.createElement("div");
    chipsWrap.className = "quick-chips-inline";
    chipsWrap.innerHTML = QUICK_PROMPTS.map((p) => `<button class="chip" type="button">${p}</button>`).join("");
    messagesArea.appendChild(chipsWrap);

    chipsWrap.querySelectorAll(".chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        chipsWrap.remove();
        sendMessage(chip.textContent);
      });
    });

    isThinking = false;
    setInputDisabled(false);
  }

  // ── Handle send ───────────────────────────────────────────────────────────
  function handleSend() {
    if (isThinking) return;
    const text = userInput.value.trim();
    if (!text) return;

    // Remove welcome card if present
    userInput.value = "";
    userInput.style.height = "auto";
    sendMessage(text);
  }

  async function sendMessage(text) {
    if (isThinking) return;
    isThinking = true;
    setInputDisabled(true);

    appendMessage("user", text);
    scrollToBottom();

    try {
      const data = await callApi(text);
      await typewriterMessage("bot", data.response);
      handleSideEffects(data);
    } catch (err) {
      appendMessage("bot", "Connection error. Please ensure the server is active.");
      console.error(err);
    } finally {
      isThinking = false;
      setInputDisabled(false);
      userInput.focus();
      scrollToBottom();
    }
  }

  // ── API call ──────────────────────────────────────────────────────────────
  async function callApi(message) {
    const res = await fetch("/api/chat", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ session_id: sessionId, message }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || "API error");
    }
    return res.json();
  }

  // ── Side effects from API response ────────────────────────────────────────
  function handleSideEffects(data) {
    // Fit scores
    if (data.fit_scores) {
      updateFitScores(data.fit_scores);
    }
  }

  // ── Fit score widget ──────────────────────────────────────────────────────
  function updateFitScores(scores) {
    const basic = scores.Basic || 0;
    const pro   = scores.Pro   || 0;

    fitScoreWidget.hidden = false;

    requestAnimationFrame(() => {
      setTimeout(() => {
        basicFill.style.width = basic + "%";
        proFill.style.width   = pro   + "%";
        basicPct.textContent  = basic + "%";
        proPct.textContent    = pro   + "%";
      }, 50);
    });

    if (pro > basic + 15) {
      fitNote.textContent = "Recommended: Pro Plan";
    } else if (basic > pro + 15) {
      fitNote.textContent = "Recommended: Basic Plan";
    } else {
      fitNote.textContent = "Both plans are viable alternatives";
    }
  }

  // ── Message rendering ─────────────────────────────────────────────────────
  function appendMessage(role, text) {
    const wrap  = document.createElement("div");
    wrap.className = `message ${role}`;

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.innerHTML = formatText(text);

    const time = document.createElement("span");
    time.className = "msg-time";
    time.textContent = getTime();
    bubble.appendChild(time);

    wrap.appendChild(bubble);
    messagesArea.appendChild(wrap);
    return bubble;
  }

  async function typewriterMessage(role, text) {
    const bubble = appendMessage(role, "");
    const timeEl = bubble.querySelector(".msg-time");
    timeEl.remove();

    const chars   = [...text];
    const cursor  = document.createElement("span");
    cursor.className = "inline-cursor"; // optional subtle cursor
    bubble.appendChild(cursor);

    for (let i = 0; i < chars.length; i++) {
        const char = chars[i];
        const node = document.createTextNode(char);
        bubble.insertBefore(node, cursor);
        
        // Auto-scroll as we type
        if (i % 3 === 0) scrollToBottom();
        
        await sleep(char === "\n" ? 40 : 10);
    }

    cursor.remove();
    bubble.innerHTML = formatText(text);

    const time = document.createElement("span");
    time.className = "msg-time";
    time.textContent = getTime();
    bubble.appendChild(time);

    scrollToBottom();
  }

  // ── Helpers ───────────────────────────────────────────────────────────────
  function formatText(text) {
    return text
      .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
      .replace(/\*(.*?)\*/g, "<em>$1</em>")
      .replace(/\n/g, "<br/>");
  }

  function setInputDisabled(disabled) {
    userInput.disabled = disabled;
    sendBtn.disabled   = disabled;
  }

  function scrollToBottom() {
    requestAnimationFrame(() => {
      messagesArea.scrollTop = messagesArea.scrollHeight;
    });
  }

  function getTime() {
    return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function sleep(ms) {
    return new Promise((r) => setTimeout(r, ms));
  }

  function resetConversation() {
    sessionId = crypto.randomUUID();
    localStorage.setItem("autostream_session", sessionId);
    messagesArea.innerHTML = "";
    fitScoreWidget.hidden = true;
    basicFill.style.width = "0%";
    proFill.style.width   = "0%";
    basicPct.textContent  = "—";
    proPct.textContent    = "—";
    fitNote.textContent   = "";
    renderWelcome();
  }

  init();
})();
