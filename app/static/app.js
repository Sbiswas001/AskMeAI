const SESSION_STORAGE_KEY = "askmeai_session_id";
const INITIAL_VISIBLE_SKILLS = 12;

const state = {
  sessionId: localStorage.getItem(SESSION_STORAGE_KEY) || null,
  busy: false,
  abortController: null,
  allSkills: [],
  skillsExpanded: false,
};

const el = {
  healthBanner: document.getElementById("health-banner"),
  healthText: document.getElementById("health-text"),
  candidateAvatar: document.getElementById("candidate-avatar"),
  candidateName: document.getElementById("candidate-name"),
  candidateEducation: document.getElementById("candidate-education"),
  candidateDuration: document.getElementById("candidate-duration"),
  skillsList: document.getElementById("skills-list"),
  skillsCount: document.getElementById("skills-count"),
  toggleSkillsBtn: document.getElementById("toggle-skills-btn"),
  experienceList: document.getElementById("experience-list"),
  projectsList: document.getElementById("projects-list"),
  certificatesList: document.getElementById("certificates-list"),
  tabChat: document.getElementById("tab-chat"),
  tabMatch: document.getElementById("tab-match"),
  panelChat: document.getElementById("panel-chat"),
  panelMatch: document.getElementById("panel-match"),
  sessionIndicator: document.getElementById("session-indicator"),
  newChatBtn: document.getElementById("new-chat-btn"),
  chatMessages: document.getElementById("chat-messages"),
  chatForm: document.getElementById("chat-form"),
  chatInput: document.getElementById("chat-input"),
  sendBtn: document.getElementById("send-btn"),
  stopBtn: document.getElementById("stop-btn"),
  matchForm: document.getElementById("match-form"),
  jdInput: document.getElementById("jd-input"),
  matchSubmitBtn: document.getElementById("match-submit-btn"),
  sampleJdBtn: document.getElementById("sample-jd-btn"),
  clearJdBtn: document.getElementById("clear-jd-btn"),
  matchResults: document.getElementById("match-results"),
  starterOverview: document.getElementById("starter-overview"),
};

function setSessionId(id) {
  state.sessionId = id;
  if (id) {
    localStorage.setItem(SESSION_STORAGE_KEY, id);
    el.sessionIndicator.textContent = `Session ${id.slice(0, 8)}`;
  } else {
    localStorage.removeItem(SESSION_STORAGE_KEY);
    el.sessionIndicator.textContent = "New session";
  }
}

function escapeHtml(raw) {
  return raw
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatInlineMarkdown(escapedLine) {
  return escapedLine
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^\*])\*([^\*\n]+?)\*(?!\*)/g, "$1<em>$2</em>")
    .replace(/`([^`]+)`/g, "<code>$1</code>");
}

function renderSafeMarkdown(rawText) {
  const escaped = escapeHtml(rawText || "");
  const lines = escaped.split(/\r?\n/);
  const html = [];
  let listTag = null;

  const closeList = () => {
    if (listTag) {
      html.push(`</${listTag}>`);
      listTag = null;
    }
  };

  for (const rawLine of lines) {
    const trimmed = rawLine.trim();
    const bulletMatch = trimmed.match(/^(?:[-*]|\u2022)\s+(.+)$/);
    const orderedMatch = trimmed.match(/^\d+\.\s+(.+)$/);
    const headingMatch = trimmed.match(/^(#{1,3})\s+(.+)$/);

    if (bulletMatch) {
      if (listTag !== "ul") {
        closeList();
        listTag = "ul";
        html.push("<ul>");
      }
      html.push(`<li>${formatInlineMarkdown(bulletMatch[1])}</li>`);
    } else if (orderedMatch) {
      if (listTag !== "ol") {
        closeList();
        listTag = "ol";
        html.push("<ol>");
      }
      html.push(`<li>${formatInlineMarkdown(orderedMatch[1])}</li>`);
    } else if (headingMatch) {
      closeList();
      const tag = headingMatch[1].length <= 2 ? "h3" : "h4";
      html.push(`<${tag}>${formatInlineMarkdown(headingMatch[2])}</${tag}>`);
    } else if (!trimmed) {
      closeList();
    } else {
      closeList();
      html.push(`<p>${formatInlineMarkdown(trimmed)}</p>`);
    }
  }

  closeList();
  return html.join("") || "<p></p>";
}

function getInitials(name) {
  const parts = (name || "").trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return "AI";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

function formatDurationYears(duration) {
  if (duration == null) return "Duration in resume";
  return Number(duration) === 1 ? "1 yr" : `${duration} yrs`;
}

function scoreToneClass(score) {
  if (score >= 75) return "score-high";
  if (score >= 45) return "score-mid";
  return "score-low";
}

function scoreStrokeColor(score) {
  if (score >= 75) return "#10b981";
  if (score >= 45) return "#f59e0b";
  return "#ef4444";
}

function attachCopyButton(bubble, getText) {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "copy-msg-btn";
  btn.textContent = "Copy";
  btn.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(getText());
      btn.textContent = "Copied!";
      setTimeout(() => {
        btn.textContent = "Copy";
      }, 1400);
    } catch {
      btn.textContent = "Failed";
    }
  });
  bubble.appendChild(btn);
}

function appendMessage(role, content, { thinking = false } = {}) {
  const bubble = document.createElement("div");
  bubble.className = `msg msg-${role}`;

  if (role === "user") {
    bubble.textContent = content;
  } else {
    const body = document.createElement("div");
    body.className = "msg-body";
    if (thinking) {
      body.innerHTML = '<div class="thinking-dots" aria-label="Thinking"><span></span><span></span><span></span></div>';
    } else {
      body.innerHTML = renderSafeMarkdown(content);
    }
    bubble.appendChild(body);
    bubble.dataset.rawText = content || "";
    attachCopyButton(bubble, () => bubble.dataset.rawText || "");
  }

  el.chatMessages.appendChild(bubble);
  el.chatMessages.scrollTop = el.chatMessages.scrollHeight;
  return bubble;
}

function createChip(text, extraClass = "") {
  const span = document.createElement("span");
  span.className = `chip ${extraClass}`.trim();
  span.textContent = text;
  return span;
}

function renderSkills() {
  const skills = state.allSkills;
  const visible = state.skillsExpanded ? skills : skills.slice(0, INITIAL_VISIBLE_SKILLS);
  el.skillsList.replaceChildren(...visible.map((skill) => createChip(skill)));
  el.skillsCount.textContent = skills.length ? String(skills.length) : "";

  if (skills.length > INITIAL_VISIBLE_SKILLS) {
    el.toggleSkillsBtn.hidden = false;
    el.toggleSkillsBtn.textContent = state.skillsExpanded
      ? "Show fewer skills"
      : `+${skills.length - INITIAL_VISIBLE_SKILLS} more skills`;
  } else {
    el.toggleSkillsBtn.hidden = true;
  }
}

async function loadHealthAndProfile() {
  try {
    const healthResp = await fetch("/health");
    const health = await healthResp.json();

    if (health.status === "ok") {
      el.healthBanner.className = "health-banner health-ok";
      el.healthText.textContent = `Ready • ${health.model}`;
    } else {
      el.healthBanner.className = "health-banner health-degraded";
      el.healthText.textContent = `Setup needed: ${health.detail || "Resume or API key missing."}`;
      el.candidateName.textContent = "Portfolio Unavailable";
      el.candidateEducation.textContent = "Add a PDF/DOCX resume in data/ and configure groq_api_key.";
      return;
    }

    const profResp = await fetch("/profile");
    if (!profResp.ok) return;
    const profile = await profResp.json();

    el.candidateName.textContent = profile.name;
    el.candidateAvatar.textContent = getInitials(profile.name);
    if (el.starterOverview && profile.name) {
      el.starterOverview.setAttribute(
        "data-prompt",
        `Give me a quick overview of ${profile.name}'s background.`
      );
    }

    el.candidateEducation.textContent = profile.education || "Education details in resume";
    el.candidateDuration.hidden = false;
    el.candidateDuration.textContent = `${formatDurationYears(profile.total_duration || 0)} documented experience`;

    state.allSkills = profile.skills || [];
    renderSkills();

    const expNodes = (profile.total_experience || []).map((item) => {
      const box = document.createElement("div");
      box.className = "exp-item";
      const title = document.createElement("strong");
      title.textContent = `${item.role || "Role"} — ${item.company || "Organization"}`;
      const meta = document.createElement("div");
      meta.className = "muted";
      const dur = formatDurationYears(item.duration);
      meta.textContent = `${dur}${item.skills?.length ? " • " + item.skills.join(", ") : ""}`;
      box.append(title, meta);
      return box;
    });
    el.experienceList.replaceChildren(...expNodes);

    el.projectsList.replaceChildren(
      ...(profile.projects || []).map((proj) => {
        const li = document.createElement("li");
        li.textContent = proj;
        return li;
      })
    );

    el.certificatesList.replaceChildren(
      ...(profile.certificates || []).map((cert) => {
        const li = document.createElement("li");
        li.textContent = cert;
        return li;
      })
    );
  } catch (err) {
    el.healthBanner.className = "health-banner health-degraded";
    el.healthText.textContent = `Unable to reach backend (${err.message}).`;
  }
}

async function restoreSessionHistory() {
  if (!state.sessionId) {
    appendMessage(
      "assistant",
      "Hi! I'm **AskMeAI**, the interactive portfolio assistant. Ask me about skills, projects, experience, or paste a job description to check fit."
    );
    return;
  }

  setSessionId(state.sessionId);
  try {
    const resp = await fetch(`/sessions/${encodeURIComponent(state.sessionId)}`);
    if (!resp.ok) {
      setSessionId(null);
      appendMessage(
        "assistant",
        "Hi! I'm **AskMeAI**. Ask me anything about the candidate's profile or paste a job description."
      );
      return;
    }
    const data = await resp.json();
    if (!data.messages.length) {
      appendMessage("assistant", "Session active. Ask a question to continue.");
      return;
    }
    for (const msg of data.messages) {
      appendMessage(msg.role, msg.content);
    }
  } catch {
    appendMessage("assistant", "Hi! Ask a question to start chatting.");
  }
}

function appendInlineMatchCard(bubble, evaluation) {
  const card = document.createElement("div");
  card.className = "inline-match-card";

  const head = document.createElement("div");
  head.className = "inline-match-head";

  const scorePill = document.createElement("span");
  scorePill.className = `inline-score-pill ${scoreToneClass(evaluation.match_score)}`;
  scorePill.textContent = `${evaluation.match_score}/100 Match`;

  const verdict = document.createElement("strong");
  verdict.textContent = evaluation.verdict || "Evaluation Summary";
  head.append(scorePill, verdict);

  const chips = document.createElement("div");
  chips.className = "chip-grid";
  (evaluation.matching_skills || []).forEach((skill) => {
    chips.appendChild(createChip(skill, "chip-ok"));
  });
  (evaluation.missing_skills || []).forEach((skill) => {
    chips.appendChild(createChip(`Missing: ${skill}`, "chip-warn"));
  });

  card.append(head, chips);
  bubble.appendChild(card);
}

function autoResizeChatInput() {
  el.chatInput.style.height = "auto";
  el.chatInput.style.height = `${Math.min(el.chatInput.scrollHeight, 160)}px`;
}

async function sendChatMessage(message) {
  if (state.busy || !message.trim()) return;
  state.busy = true;
  state.abortController = new AbortController();
  el.sendBtn.disabled = true;
  el.stopBtn.hidden = false;

  appendMessage("user", message);
  const assistantBubble = appendMessage("assistant", "", { thinking: true });
  const bodyNode = assistantBubble.querySelector(".msg-body");
  let accumulated = "";
  let pendingMatch = null;

  try {
    const resp = await fetch("/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: state.sessionId,
        message,
      }),
      signal: state.abortController.signal,
    });

    if (!resp.ok) {
      const errData = await resp.json().catch(() => ({}));
      throw new Error(errData.detail || `Request failed (${resp.status})`);
    }

    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const frames = buffer.split("\n\n");
      buffer = frames.pop() || "";

      for (const frame of frames) {
        if (!frame.trim()) continue;
        let eventName = "message";
        let payloadRaw = "{}";

        for (const line of frame.split("\n")) {
          if (line.startsWith("event: ")) {
            eventName = line.slice(7).trim();
          } else if (line.startsWith("data: ")) {
            payloadRaw = line.slice(6).trim();
          }
        }

        const data = JSON.parse(payloadRaw);
        if (eventName === "session" && data.session_id) {
          setSessionId(data.session_id);
        } else if (eventName === "match") {
          pendingMatch = data;
        } else if (eventName === "token" && data.content) {
          accumulated += data.content;
          assistantBubble.dataset.rawText = accumulated;
          bodyNode.innerHTML = renderSafeMarkdown(accumulated);
          el.chatMessages.scrollTop = el.chatMessages.scrollHeight;
        } else if (eventName === "error") {
          throw new Error(data.detail || "Streaming error");
        }
      }
    }

    if (pendingMatch) {
      appendInlineMatchCard(assistantBubble, pendingMatch);
    }

    if (!accumulated) {
      assistantBubble.dataset.rawText = "No response received.";
      bodyNode.innerHTML = renderSafeMarkdown("No response received.");
    }
  } catch (err) {
    if (err.name === "AbortError") {
      const stopped = accumulated || "_Generation stopped._";
      assistantBubble.dataset.rawText = stopped;
      bodyNode.innerHTML = renderSafeMarkdown(stopped);
    } else {
      const errMsg = `**Error:** ${err.message}`;
      assistantBubble.dataset.rawText = errMsg;
      bodyNode.innerHTML = renderSafeMarkdown(errMsg);
    }
  } finally {
    state.busy = false;
    state.abortController = null;
    el.sendBtn.disabled = false;
    el.stopBtn.hidden = true;
    el.chatInput.focus();
  }
}

function renderMatchResults(data) {
  const { job_description: jd, evaluation } = data;
  el.matchResults.hidden = false;

  const score = Math.max(0, Math.min(100, Number(evaluation.match_score) || 0));
  const radius = 36;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - score / 100);
  const stroke = scoreStrokeColor(score);

  const matchingChips = (evaluation.matching_skills || []).length
    ? evaluation.matching_skills.map((s) => `<span class="chip chip-ok">${escapeHtml(s)}</span>`).join("")
    : '<span class="muted">None identified</span>';

  const missingChips = (evaluation.missing_skills || []).length
    ? evaluation.missing_skills.map((s) => `<span class="chip chip-warn">${escapeHtml(s)}</span>`).join("")
    : '<span class="muted">None identified</span>';

  const expList = (evaluation.relevant_experience || []).length
    ? evaluation.relevant_experience.map((item) => `<li>${escapeHtml(item)}</li>`).join("")
    : '<li class="muted">No specific matches listed</li>';

  const minExp = jd.minimum_experience != null ? `${escapeHtml(String(jd.minimum_experience))} yrs` : "Not specified";
  const minEdu = jd.minimum_education ? escapeHtml(jd.minimum_education) : "Not specified";

  el.matchResults.innerHTML = `
    <div class="score-header">
      <div class="score-ring">
        <svg viewBox="0 0 88 88" aria-hidden="true">
          <circle class="score-ring-bg" cx="44" cy="44" r="${radius}"></circle>
          <circle
            class="score-ring-fg"
            cx="44"
            cy="44"
            r="${radius}"
            stroke="${stroke}"
            stroke-dasharray="${circumference.toFixed(1)}"
            stroke-dashoffset="${offset.toFixed(1)}"
          ></circle>
        </svg>
        <div class="score-ring-label">${score}%</div>
      </div>
      <div>
        <h2 style="margin:0;">${escapeHtml(jd.role || "Role Evaluation")}</h2>
        <p class="muted" style="margin:6px 0 0;"><strong>Verdict:</strong> ${escapeHtml(evaluation.verdict || evaluation.overall_suitability)}</p>
        ${evaluation.overall_suitability ? `<p class="muted" style="margin:4px 0 0;">${escapeHtml(evaluation.overall_suitability)}</p>` : ""}
        <div class="jd-meta-row">
          <span class="chip">Min Exp: ${minExp}</span>
          <span class="chip">Education: ${minEdu}</span>
          <span class="chip">Required Skills: ${(jd.required_skills || []).length}</span>
        </div>
      </div>
    </div>

    <div class="match-grid">
      <div class="match-box">
        <h3>Matching Skills</h3>
        <div class="chip-grid">${matchingChips}</div>
      </div>

      <div class="match-box">
        <h3>Missing Required Skills</h3>
        <div class="chip-grid">${missingChips}</div>
      </div>

      <div class="match-box">
        <h3>Relevant Experience & Projects</h3>
        <ul class="plain-list">${expList}</ul>
      </div>

      <div class="match-box">
        <h3>Education Compatibility</h3>
        <p class="muted" style="margin:0;">${escapeHtml(evaluation.educational_compatibility || "See resume education.")}</p>
      </div>
    </div>
  `;
}

function switchTab(mode) {
  const isChat = mode === "chat";
  el.tabChat.classList.toggle("active", isChat);
  el.tabMatch.classList.toggle("active", !isChat);
  el.tabChat.setAttribute("aria-selected", String(isChat));
  el.tabMatch.setAttribute("aria-selected", String(!isChat));
  el.panelChat.classList.toggle("active", isChat);
  el.panelMatch.classList.toggle("active", !isChat);
  el.panelChat.hidden = !isChat;
  el.panelMatch.hidden = isChat;
}

el.tabChat.addEventListener("click", () => switchTab("chat"));
el.tabMatch.addEventListener("click", () => switchTab("match"));

el.toggleSkillsBtn.addEventListener("click", () => {
  state.skillsExpanded = !state.skillsExpanded;
  renderSkills();
});

el.chatForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = el.chatInput.value.trim();
  if (!text) return;
  el.chatInput.value = "";
  autoResizeChatInput();
  sendChatMessage(text);
});

el.chatInput.addEventListener("input", autoResizeChatInput);

el.chatInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    el.chatForm.requestSubmit();
  }
});

el.stopBtn.addEventListener("click", () => {
  if (state.abortController) {
    state.abortController.abort();
  }
});

document.querySelectorAll(".starter-chip").forEach((btn) => {
  btn.addEventListener("click", () => {
    const prompt = btn.getAttribute("data-prompt");
    if (prompt) sendChatMessage(prompt);
  });
});

el.newChatBtn.addEventListener("click", async () => {
  if (state.abortController) {
    state.abortController.abort();
  }
  if (state.sessionId) {
    await fetch(`/sessions/${encodeURIComponent(state.sessionId)}`, { method: "DELETE" }).catch(() => {});
  }
  setSessionId(null);
  el.chatMessages.replaceChildren();
  appendMessage("assistant", "Started a fresh conversation. What would you like to know?");
});

el.sampleJdBtn.addEventListener("click", () => {
  el.jdInput.value =
    "Role: Junior Android Engineer\n" +
    "Minimum Experience: 1 year\n" +
    "Required Skills: Kotlin, Java, Jetpack Compose, MVVM, Dagger-Hilt, REST APIs, Git\n" +
    "Preferred Skills: Firebase, Room (SQLite), Coroutines, GitHub Actions CI/CD\n" +
    "Minimum Education: B.Tech in Computer Science or related field";
});

el.clearJdBtn.addEventListener("click", () => {
  el.jdInput.value = "";
  el.matchResults.hidden = true;
  el.matchResults.innerHTML = "";
});

el.matchForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const jd = el.jdInput.value.trim();
  if (jd.length < 10) return;

  el.matchSubmitBtn.disabled = true;
  el.matchSubmitBtn.textContent = "Evaluating…";
  try {
    const resp = await fetch("/match", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job_description: jd }),
    });
    const payload = await resp.json();
    if (!resp.ok) {
      throw new Error(payload.detail || `Match request failed (${resp.status})`);
    }
    renderMatchResults(payload);
  } catch (err) {
    el.matchResults.hidden = false;
    el.matchResults.innerHTML = `<p style="margin:0;color:#fecaca;"><strong>Error:</strong> ${escapeHtml(err.message)}</p>`;
  } finally {
    el.matchSubmitBtn.disabled = false;
    el.matchSubmitBtn.textContent = "Run Evaluation";
  }
});

loadHealthAndProfile();
restoreSessionHistory();
