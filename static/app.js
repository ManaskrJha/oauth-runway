/* OAuth Runway - front end.
   No framework on purpose. One file, no build step, nothing to go stale. */

const $ = (s, r = document) => r.querySelector(s);
const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])
  );

const homeEl = $("#view-home");
const guideEl = $("#view-guide");

/* ---------------------------------------------------------------- health */

async function health() {
  const el = $("#health");
  try {
    const r = await fetch("/api/health");
    const d = await r.json();
    if (d.live_generation) {
      el.textContent = `live generation on · ${d.model}`;
      el.className = "pill pill-live";
    } else {
      el.textContent = "live generation off · no API key";
      el.className = "pill pill-off";
      $("#gen-note").textContent =
        "Live generation needs a GEMINI_API_KEY on the server. The library below still works.";
    }
  } catch {
    el.textContent = "offline";
    el.className = "pill pill-off";
  }
}

/* ---------------------------------------------------------------- library */

function card(g) {
  const agentTag =
    g.generated_by === "agent" ? `<span class="tag-agent">agent written</span>` : "";
  const testedTag = g.evidence_counts && g.evidence_counts.tested
    ? `<span class="tag-tested">${g.evidence_counts.tested} tested</span>` : "";
  return `
  <a class="card" href="/g/${encodeURIComponent(g.slug)}" data-slug="${esc(g.slug)}">
    <div class="card-top">
      <h3>${esc(g.provider)}</h3>
      <span class="diff diff-${g.difficulty_score}">${esc(g.difficulty)}</span>
    </div>
    <p>${esc(g.summary)}</p>
    <div class="rows">
      <div class="row"><span>Working dev app</span><span>${esc(g.time_to_dev || "—")}</span></div>
      <div class="row"><span>Live for real users</span><span>${esc(g.time_to_production || "—")}</span></div>
      <div class="row"><span>Cost</span><span>${esc(g.cost || "—")}</span></div>
      <div class="row"><span>Backed by sources</span><span>${g.confidence_pct}% ${testedTag} ${agentTag}</span></div>
    </div>
  </a>`;
}

async function loadLibrary() {
  const wrap = $("#cards");
  try {
    const r = await fetch("/api/guides");
    const d = await r.json();
    if (!d.guides.length) {
      wrap.innerHTML = `<p class="muted">The library is empty. Generate one above.</p>`;
      return;
    }
    wrap.innerHTML = d.guides.map(card).join("");
    $("#lib-stats").textContent =
      `${d.stats.seeded} researched by hand` +
      (d.stats.generated ? ` · ${d.stats.generated} written live by the agent` : "") +
      ` · sorted easiest first`;
    wrap.querySelectorAll(".card").forEach((a) =>
      a.addEventListener("click", (e) => {
        e.preventDefault();
        go(a.dataset.slug);
      })
    );
  } catch {
    wrap.innerHTML = `<p class="muted">Could not load the library.</p>`;
  }
}

/* ---------------------------------------------------------------- generate */

const STEPS = [
  "Working out who the provider is",
  "Finding the official developer documentation",
  "Reading the setup and scope requirements",
  "Checking whether there is a review process",
  "Labelling what could and could not be confirmed",
];

$("#gen-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const q = $("#gen-input").value.trim();
  if (!q) return;

  const btn = $("#gen-btn");
  const box = $("#gen-status");
  btn.disabled = true;
  box.hidden = false;
  box.className = "gen-status";

  let i = 0;
  const tick = () => {
    box.innerHTML = `<span class="spin"></span><span class="step">${esc(STEPS[Math.min(i, STEPS.length - 1)])}…</span>`;
    i++;
  };
  tick();
  const timer = setInterval(tick, 9000);

  try {
    const r = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ app: q }),
    });
    const d = await r.json();
    clearInterval(timer);
    if (!r.ok) throw new Error(d.detail || "The agent could not finish.");
    box.hidden = true;
    renderGuide(d.guide);
    history.pushState({ slug: d.guide.slug }, "", `/g/${d.guide.slug}`);
    loadLibrary();
  } catch (err) {
    clearInterval(timer);
    box.className = "gen-status err";
    box.textContent = err.message;
  } finally {
    btn.disabled = false;
  }
});

/* ---------------------------------------------------------------- guide */

const evBadge = (e) => `<span class="ev ev-${esc(e)}">${esc(e)}</span>`;
const srcLink = (u) =>
  u ? `<a class="src" href="${esc(u)}" target="_blank" rel="noopener">${esc(u)}</a>` : "";

function claimList(items) {
  if (!items || !items.length) return `<p class="muted small">Nothing established here.</p>`;
  return `<ul class="claims">${items
    .map(
      (c) => `<li>${esc(c.text)}
        <div class="claim-meta">${evBadge(c.evidence)}${c.tested_on ? `<span class="muted small">setup attempt, ${esc(c.tested_on)}</span>` : ""}${srcLink(c.source)}</div>
      </li>`
    )
    .join("")}</ul>`;
}

function fact(label, claim) {
  return `<div class="fact">
    <h4>${esc(label)}</h4>
    <div class="val">${esc(claim.text || "—")}</div>
    <div class="claim-meta">${evBadge(claim.evidence)}${srcLink(claim.source)}</div>
  </div>`;
}

function renderGuide(g) {
  const c = g.evidence_counts;
  const total = (c.tested || 0) + c.verified + c.inferred + c.unverified || 1;
  const pct = (n) => (100 * n) / total;

  guideEl.innerHTML = `
  <a class="back" href="/">← all guides</a>

  <div class="g-head">
    <div>
      <h1>${esc(g.provider)}</h1>
      <p class="lede">${esc(g.summary)}</p>
    </div>
    <span class="diff diff-${g.difficulty_score}">${esc(g.difficulty)}</span>
  </div>

  <div class="confidence">
    <b>${g.confidence_pct}% of this guide is backed by a source.</b>
    <div class="bar">
      <i class="b-tested" style="width:${pct(c.tested || 0)}%"></i>
      <i class="b-verified" style="width:${pct(c.verified)}%"></i>
      <i class="b-inferred" style="width:${pct(c.inferred)}%"></i>
      <i class="b-unverified" style="width:${pct(c.unverified)}%"></i>
    </div>
    <div class="bar-key">
      ${c.tested ? `<span>${evBadge("tested")} ${c.tested} confirmed by doing it</span>` : ""}
      <span>${evBadge("verified")} ${c.verified} read in the provider's docs</span>
      <span>${evBadge("inferred")} ${c.inferred} reasoned from adjacent sources</span>
      <span>${evBadge("unverified")} ${c.unverified} could not be confirmed</span>
    </div>
    <div class="share">
      <button id="copy-link">Copy share link</button>
      <a class="btn" href="/api/guides/${encodeURIComponent(g.slug)}" target="_blank" rel="noopener">View as JSON</a>
      ${g.console_url ? `<a class="btn" href="${esc(g.console_url)}" target="_blank" rel="noopener">Open the console ↗</a>` : ""}
      ${
        g.generated_by === "agent"
          ? `<span class="tag-agent">written live by the agent${g.model ? " · " + esc(g.model) : ""}</span>`
          : ""
      }
    </div>
  </div>

  <div class="facts">
    ${fact("Working dev app", g.time_to_dev)}
    ${fact("Live for real users", g.time_to_production)}
    ${fact("Cost", g.cost)}
  </div>

  ${
    g.blockers && g.blockers.length
      ? `<div class="block"><h2>Read this first</h2>
         ${g.blockers.map((b) => `<div class="callout">${esc(b.text)}<div class="claim-meta">${evBadge(b.evidence)}${srcLink(b.source)}</div></div>`).join("")}
         </div>`
      : ""
  }

  <div class="block">
    <h2>Where to start</h2>
    <p>${esc(g.where_to_start || "—")}</p>
  </div>

  <div class="block">
    <h2>Steps</h2>
    <ol class="steps">
      ${(g.steps || [])
        .map(
          (s) => `<li>
            <h4>${esc(s.title)}</h4>
            ${s.detail ? `<p>${esc(s.detail)}</p>` : ""}
            <div class="claim-meta">
              ${evBadge(s.evidence)}
              ${s.console_url ? `<a class="src" href="${esc(s.console_url)}" target="_blank" rel="noopener">open ↗</a>` : ""}
              ${srcLink(s.source)}
            </div>
          </li>`
        )
        .join("")}
    </ol>
  </div>

  <div class="block"><h2>Scopes</h2>${claimList(g.scopes)}</div>
  <div class="block"><h2>The review</h2>${claimList(g.review)}</div>
  <div class="block"><h2>What tends to surprise people</h2>${claimList(g.gotchas)}</div>

  <div class="block">
    <h2>Who does what</h2>
    <div class="two-col">
      <div><h4>An agent can handle</h4>${claimList(g.agent_can_do)}</div>
      <div><h4>You have to do yourself</h4>${claimList(g.you_must_do)}</div>
    </div>
  </div>

  <div class="block">
    <h2>Sources</h2>
    <ul class="claims sources-list">
      ${(g.sources || []).map((u) => `<li>${srcLink(u)}</li>`).join("") || `<li class="muted">None recorded.</li>`}
    </ul>
    ${g.generated_at ? `<p class="muted small">Generated ${esc(g.generated_at)}.</p>` : ""}
  </div>
  `;

  homeEl.hidden = true;
  guideEl.hidden = false;
  window.scrollTo(0, 0);

  $("#copy-link")?.addEventListener("click", async (e) => {
    await navigator.clipboard.writeText(location.origin + "/g/" + g.slug);
    e.target.textContent = "Copied";
    setTimeout(() => (e.target.textContent = "Copy share link"), 1600);
  });

  guideEl.querySelector(".back").addEventListener("click", (e) => {
    e.preventDefault();
    showHome();
    history.pushState({}, "", "/");
  });
}

function showHome() {
  guideEl.hidden = true;
  homeEl.hidden = false;
}

async function go(slug) {
  try {
    const r = await fetch("/api/guides/" + encodeURIComponent(slug));
    if (!r.ok) throw new Error();
    renderGuide(await r.json());
    history.pushState({ slug }, "", "/g/" + slug);
  } catch {
    showHome();
  }
}

window.addEventListener("popstate", () => {
  const m = location.pathname.match(/^\/g\/(.+)$/);
  if (m) go(decodeURIComponent(m[1]));
  else showHome();
});

/* ---------------------------------------------------------------- boot */

health();
loadLibrary();
const deep = location.pathname.match(/^\/g\/(.+)$/);
if (deep) go(decodeURIComponent(deep[1]));
