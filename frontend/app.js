(() => {
  const stages = [
    { id: "identity", label: "Identity" },
    { id: "sources", label: "Sources" },
    { id: "facts", label: "Facts" },
    { id: "gate", label: "Gate" },
    { id: "report", label: "Memo" },
  ];

  const state = {
    runId: 0,
    stream: null,
    activeTab: "sources",
    identity: null,
    sources: [],
    facts: [],
    derivedValues: [],
    sourceGate: [],
    markdown: "",
    summary: null,
    agentText: "",
    stageStatus: new Map(stages.map((stage) => [stage.id, "pending"])),
  };

  const els = {
    form: document.querySelector("#research-form"),
    input: document.querySelector("#company-input"),
    run: document.querySelector("#run-button"),
    stop: document.querySelector("#stop-button"),
    connection: document.querySelector("#connection-state"),
    stageStrip: document.querySelector("#stage-strip"),
    memoTitle: document.querySelector("#memo-title"),
    memoSubtitle: document.querySelector("#memo-subtitle"),
    summary: document.querySelector("#summary-card"),
    memo: document.querySelector("#memo-document"),
    toast: document.querySelector("#stream-toast"),
    auditToggle: document.querySelector("#audit-toggle"),
    auditClose: document.querySelector("#audit-close"),
    auditCount: document.querySelector("#audit-count"),
    sourceCount: document.querySelector("#source-count"),
    factCount: document.querySelector("#fact-count"),
    gateCount: document.querySelector("#gate-count"),
    tabs: Array.from(document.querySelectorAll(".tab")),
    panels: Array.from(document.querySelectorAll(".audit-section")),
    sourcesPanel: document.querySelector("#tab-sources"),
    factsPanel: document.querySelector("#tab-facts"),
    gatePanel: document.querySelector("#tab-gate"),
  };

  function init() {
    renderStages();
    bindEvents();
    startRun();
  }

  function bindEvents() {
    els.form.addEventListener("submit", (event) => {
      event.preventDefault();
      startRun();
    });
    els.stop.addEventListener("click", stopRun);
    els.auditToggle.addEventListener("click", () => setAuditOpen(!document.body.classList.contains("audit-open")));
    els.auditClose.addEventListener("click", () => setAuditOpen(false));
    els.tabs.forEach((tab) => tab.addEventListener("click", () => setTab(tab.dataset.tab)));
    els.memo.addEventListener("click", (event) => {
      const target = event.target.closest("[data-record-id]");
      if (!target) return;
      setAuditOpen(true);
      setTab(target.dataset.recordId.startsWith("S-") ? "sources" : "facts");
      const record = document.querySelector(`[data-audit-id="${CSS.escape(target.dataset.recordId)}"]`);
      if (record) {
        record.scrollIntoView({ block: "center", behavior: "smooth" });
        record.animate([{ backgroundColor: "#f4e7cf" }, { backgroundColor: "transparent" }], { duration: 900 });
      }
    });
  }

  function startRun() {
    stopRun({ silent: true });
    resetState();
    const runId = ++state.runId;
    const params = new URLSearchParams(new FormData(els.form));
    setConnection("connecting", "Running");
    setControls(true);
    renderSkeleton();

    const stream = new EventSource(`/api/stream?${params.toString()}`);
    state.stream = stream;

    stream.onopen = () => {
      if (runId !== state.runId) return;
      setConnection("open", "Streaming");
    };

    stream.onmessage = (message) => {
      if (runId !== state.runId) return;
      try {
        handleEvent(JSON.parse(message.data));
      } catch (error) {
        handleError(`Malformed stream payload: ${error.message}`);
      }
    };

    stream.onerror = () => {
      if (runId !== state.runId) return;
      if (state.summary) return;
      handleError("Stream connection failed. Keep existing artifacts, then rerun when ready.");
    };
  }

  function stopRun(options = {}) {
    if (state.stream) {
      state.stream.close();
      state.stream = null;
    }
    setControls(false);
    if (!options.silent) {
      setConnection("idle", "Stopped");
      showToast("Stream stopped. Existing memo content was left in place.");
    }
  }

  function resetState() {
    state.identity = null;
    state.sources = [];
    state.facts = [];
    state.derivedValues = [];
    state.sourceGate = [];
    state.markdown = "";
    state.summary = null;
    state.agentText = "";
    state.stageStatus = new Map(stages.map((stage) => [stage.id, "pending"]));
    renderStages();
    renderCounts();
    renderAudit();
  }

  function handleEvent(event) {
    if (!event || typeof event.type !== "string") return;
    if (event.type === "stage") {
      updateStage(event);
      return;
    }
    if (event.type === "identity") {
      state.identity = event.identity;
      renderIdentityIntro();
      return;
    }
    if (event.type === "sources") {
      state.sources = Array.isArray(event.sources) ? event.sources : [];
      renderCounts();
      renderAudit();
      return;
    }
    if (event.type === "facts") {
      state.facts = Array.isArray(event.facts) ? event.facts : [];
      state.derivedValues = Array.isArray(event.derivedValues) ? event.derivedValues : [];
      renderCounts();
      renderAudit();
      return;
    }
    if (event.type === "gate") {
      state.sourceGate = Array.isArray(event.sourceGate) ? event.sourceGate : [];
      renderCounts();
      renderAudit();
      return;
    }
    if (event.type === "report") {
      state.markdown = String(event.markdown || "");
      renderMemo();
      return;
    }
    if (event.type === "done") {
      state.summary = event.summary || {};
      completeRun();
      return;
    }
    if (event.type === "agent_delta") {
      state.agentText += String(event.delta || "");
      renderAgentStream();
      return;
    }
    if (event.type === "agent_event") {
      showToast(event.message || "OMP agent update", 1800);
      return;
    }
    if (event.type === "error") {
      handleError(event.message || "Unknown stream error.");
    }
  }

  function updateStage(event) {
    const mapped = event.id === "intake" ? "identity" : event.id;
    if (state.stageStatus.has(mapped)) {
      const status = event.status === "done" ? "complete" : event.status === "running" ? "active" : event.status;
      state.stageStatus.set(mapped, status);
      renderStages();
    }
    if (event.message) showToast(event.message, 1400);
  }

  function completeRun() {
    stages.forEach((stage) => state.stageStatus.set(stage.id, "complete"));
    renderStages();
    setConnection("complete", "Complete");
    setControls(false);
    if (state.stream) {
      state.stream.close();
      state.stream = null;
    }
    renderSummary();
  }

  function handleError(message) {
    setConnection("error", "Needs attention");
    setControls(false);
    stages.forEach((stage) => {
      if (state.stageStatus.get(stage.id) === "active") state.stageStatus.set(stage.id, "error");
    });
    renderStages();
    showToast(message, 6000);
  }

  function renderStages() {
    els.stageStrip.replaceChildren(...stages.map((stage, index) => {
      const item = document.createElement("li");
      const status = state.stageStatus.get(stage.id) || "pending";
      item.className = status === "complete" ? "is-complete" : status === "active" ? "is-active" : status === "error" ? "is-error" : "";
      item.textContent = `${String(index + 1).padStart(2, "0")} ${stage.label}`;
      return item;
    }));
  }

  function renderSkeleton() {
    els.summary.hidden = true;
    els.memoTitle.textContent = "Drafting the memo";
    els.memoSubtitle.textContent = "Warren is collecting records, checking sources, and preparing the analysis canvas.";
    els.memo.innerHTML = `
      <section class="memo-placeholder">
        <span class="placeholder-rule"></span>
        <h2>Research line running</h2>
        <p>Content will replace this note as soon as reviewed records and report text arrive. OMP Agent mode will stream its working notes here until structured records return.</p>
      </section>`;
  }

  function renderAgentStream() {
    if (state.markdown || !state.agentText) return;
    els.memoTitle.textContent = "OMP agents are researching";
    els.memoSubtitle.textContent = "The frontend is streaming the OMP agent session. Structured sources, facts, and inline-cited memo sections will replace this working stream when returned.";
    els.memo.innerHTML = `
      <section class="memo-placeholder">
        <span class="placeholder-rule"></span>
        <h2>Agent working stream</h2>
        <p>${formatInline(state.agentText.slice(-5000))}</p>
      </section>`;
  }

  function renderIdentityIntro() {
    const identity = state.identity || {};
    els.memoTitle.textContent = identity.canonicalName || "Identity pending";
    const ambiguity = Array.isArray(identity.ambiguity) && identity.ambiguity.length
      ? ` Ambiguity: ${identity.ambiguity.join(" ")}`
      : "";
    els.memoSubtitle.textContent = `${capitalize(identity.confidence || "pending")} identity via ${identity.matchKind || "research line"}.${ambiguity}`;
  }

  function renderSummary() {
    const summary = state.summary || {};
    els.summary.hidden = false;
    els.summary.innerHTML = safeHTML(`${summary.companyName || "Company"} complete: ${summary.sources || 0} sources, ${summary.facts || 0} records, ${summary.gateItems || 0} gate decisions.`);
  }

  function renderMemo() {
    if (!state.markdown) return;
    els.memo.innerHTML = markdownToMemo(state.markdown);
  }

  function markdownToMemo(markdown) {
    const lines = markdown.split(/\r?\n/);
    const html = [];
    let listOpen = false;
    let inDetails = false;
    for (const rawLine of lines) {
      const line = rawLine.trim();
      if (!line) {
        if (listOpen) { html.push("</ul>"); listOpen = false; }
        continue;
      }
      if (line.startsWith("<details")) { inDetails = true; continue; }
      if (line.startsWith("</details")) { inDetails = false; continue; }
      if (line.startsWith("<summary")) continue;
      if (inDetails) continue;
      if (line.startsWith("# ")) {
        if (listOpen) { html.push("</ul>"); listOpen = false; }
        continue;
      }
      if (line.startsWith("## ")) {
        if (listOpen) { html.push("</ul>"); listOpen = false; }
        html.push(`<section class="memo-section"><h2>${formatInline(line.replace(/^##\s+/, ""))}</h2>`);
        continue;
      }
      if (line.startsWith("### ")) {
        if (listOpen) { html.push("</ul>"); listOpen = false; }
        html.push(`<h3>${formatInline(line.replace(/^###\s+/, ""))}</h3>`);
        continue;
      }
      if (line.startsWith("- ")) {
        if (!listOpen) { html.push("<ul>"); listOpen = true; }
        html.push(`<li>${formatInline(line.slice(2))}</li>`);
        continue;
      }
      if (listOpen) { html.push("</ul>"); listOpen = false; }
      html.push(`<p>${formatInline(line)}</p>`);
    }
    if (listOpen) html.push("</ul>");
    return html.join("\n").replace(/<section class="memo-section">/g, (match, offset) => offset === html.join("\n").indexOf(match) ? match : "</section>" + match) + "</section>";
  }

  function formatInline(value) {
    return safeHTML(value)
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\b([FDCS]-[A-Z0-9-]+)\b/g, '<button type="button" class="claim-chip" data-record-id="$1">$1</button>');
  }

  function renderCounts() {
    els.auditCount.textContent = String(state.sources.length + state.facts.length + state.derivedValues.length + state.sourceGate.length);
    els.sourceCount.textContent = String(state.sources.length);
    els.factCount.textContent = String(state.facts.length + state.derivedValues.length);
    els.gateCount.textContent = String(state.sourceGate.length);
  }

  function renderAudit() {
    renderSources();
    renderFacts();
    renderGate();
  }

  function renderSources() {
    if (!state.sources.length) {
      els.sourcesPanel.innerHTML = '<div class="empty-audit">Sources appear here after identity resolution.</div>';
      return;
    }
    els.sourcesPanel.replaceChildren(...state.sources.map((source) => card(source.id, source.title, [
      source.publisher,
      source.url,
      source.notes,
    ], [source.sourceType, source.reliabilityTier, ...(source.safeFor || [])])));
  }

  function renderFacts() {
    const records = [...state.facts, ...state.derivedValues.filter((derived) => !state.facts.some((fact) => fact.id === derived.id))];
    if (!records.length) {
      els.factsPanel.innerHTML = '<div class="empty-audit">Reviewed fact and derived records appear here.</div>';
      return;
    }
    els.factsPanel.replaceChildren(...records.map((fact) => card(fact.id, fact.claim, [
      fact.locator,
      fact.quote,
      fact.formula ? `Formula: ${fact.formula}` : "",
      fact.inputFactIds ? `Inputs: ${fact.inputFactIds.join(", ")}` : "",
    ], [fact.claimType, fact.reviewStatus, fact.confidence, fact.period, fact.unit].filter(Boolean))));
  }

  function renderGate() {
    if (!state.sourceGate.length) {
      els.gatePanel.innerHTML = '<div class="empty-audit">Source-gate decisions appear here.</div>';
      return;
    }
    els.gatePanel.replaceChildren(...state.sourceGate.map((item) => card(item.id, `${capitalize(item.reviewStatus)} ${item.claimType}`, item.reasons || [], [item.reviewStatus, item.confidence])));
  }

  function card(id, title, details, badges) {
    const article = document.createElement("article");
    article.className = "audit-card";
    article.dataset.auditId = id || "";
    const heading = document.createElement("h3");
    heading.textContent = id ? `${id} — ${title || "Untitled"}` : title || "Untitled";
    article.append(heading);
    details.filter(Boolean).forEach((detail) => {
      const p = document.createElement("p");
      p.textContent = detail;
      article.append(p);
    });
    const meta = document.createElement("div");
    meta.className = "audit-meta";
    badges.filter(Boolean).forEach((badge) => {
      const span = document.createElement("span");
      span.className = `badge ${badgeClass(badge)}`;
      span.textContent = badge;
      meta.append(span);
    });
    article.append(meta);
    return article;
  }

  function badgeClass(value) {
    if (["passed", "high", "primary", "confirmed"].includes(value)) return "good";
    if (["downgraded", "medium", "company_linked", "probable"].includes(value)) return "warn";
    if (["rejected", "low", "weak", "unsafe", "ambiguous"].includes(value)) return "bad";
    return "";
  }

  function setTab(name) {
    state.activeTab = name;
    els.tabs.forEach((tab) => tab.classList.toggle("is-active", tab.dataset.tab === name));
    els.panels.forEach((panel) => panel.classList.toggle("is-active", panel.dataset.panel === name));
  }

  function setAuditOpen(open) {
    document.body.classList.toggle("audit-open", open);
    els.auditToggle.setAttribute("aria-expanded", String(open));
    document.querySelector("#audit-panel").setAttribute("aria-hidden", String(!open));
  }

  function setControls(running) {
    els.run.disabled = running;
    els.stop.disabled = !running;
    els.input.disabled = running;
    document.querySelectorAll('input[name="source_mode"]').forEach((input) => { input.disabled = running; });
  }

  function setConnection(stateName, label) {
    els.connection.dataset.state = stateName;
    els.connection.querySelector("strong").textContent = label;
  }

  function showToast(message, timeout = 2200) {
    if (!message) return;
    els.toast.textContent = message;
    els.toast.hidden = false;
    window.clearTimeout(showToast.timer);
    showToast.timer = window.setTimeout(() => { els.toast.hidden = true; }, timeout);
  }

  function capitalize(value) {
    const text = String(value || "");
    return text.charAt(0).toUpperCase() + text.slice(1).replaceAll("_", " ");
  }

  function safeHTML(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  init();
})();
