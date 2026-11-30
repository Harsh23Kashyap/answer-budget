"use strict";
const $ = (id) => document.getElementById(id);
const names = {
  rank_first: "Publisher rank",
  title_diverse: "Distinct titles",
  lexical_mmr: "Lexical MMR",
  oracle_rank: "Positive passages by rank",
  native_answer_first: "Original answer-first",
  deduplicated_answer_first: "Deduplicated continuation",
  marginal_coverage_oracle: "Strong coverage oracle",
};
const gold = new Set([
  "oracle_rank",
  "native_answer_first",
  "deduplicated_answer_first",
  "marginal_coverage_oracle",
]);
let overview,
  index = [],
  current,
  budget = 3,
  page = 0,
  request = 0,
  manual = null,
  timer = null;
const cache = new Map();
const escape = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const percent = (value) => (value * 100).toFixed(2) + "%";
function status(message) {
  $("load-status").textContent = message;
}
async function read(url) {
  const response = await fetch(url);
  if (!response.ok)
    throw new Error(`Evidence request returned ${response.status}`);
  return response.json();
}
function stop() {
  clearInterval(timer);
  timer = null;
  $("play").textContent = "Play saved steps";
}
function chosen() {
  if (!current) return null;
  if (manual !== null) {
    const docs = manual.map((id) =>
      current.candidates.find((d) => d.id === id),
    );
    const covered = [...new Set(docs.flatMap((d) => d.covers))];
    return {
      selected: manual,
      covered,
      slots: manual.length,
      distinct_ids: manual.length,
      repeated_slots: 0,
      output_tokens: docs.reduce((a, d) => a + d.token_count, 0),
      recall: covered.length / current.groups.length,
    };
  }
  return current.rows.find(
    (r) => r.method === $("method").value && r.budget === budget,
  );
}
function slotMarkup(doc, n, repeated) {
  return `<div class="slot${repeated ? " duplicate" : ""}"><span class="small">Slot ${n + 1}${repeated ? " · repeated passage" : ""} · rank ${doc.rank + 1}</span><p>${escape(doc.title)}</p><span class="small">${doc.covers.length} matched groups · ${doc.token_count} passage-text tokens</span></div>`;
}
function renderCase() {
  if (!current) return;
  const row = chosen(),
    count = Math.min(Number($("step").value), row.selected.length);
  $("step").max = row.selected.length;
  $("step").value = count;
  $("step-label").textContent = `${count} of ${row.selected.length} slots`;
  $("case-meta").textContent = `${current.split} / ${current.id}`;
  $("question").textContent = current.question;
  $("access-note").textContent =
    manual !== null
      ? "Manual preview · gold annotations visible · excluded from study totals"
      : gold.has($("method").value)
        ? "Gold-label audit: this selector can see answer annotations. It is not an annotation-free retrieval policy."
        : "Selection uses no gold answer labels. Coverage below is evaluated against annotations.";
  const seen = new Set(),
    covered = new Set();
  $("slots").innerHTML =
    row.selected
      .slice(0, count)
      .map((id, n) => {
        const doc = current.candidates.find((d) => d.id === id),
          duplicate = seen.has(id);
        seen.add(id);
        doc.covers.forEach((g) => covered.add(g));
        return slotMarkup(doc, n, duplicate);
      })
      .join("") || "<p>No occupied slots at this step.</p>";
  $("case-metrics").textContent =
    `${covered.size} / ${current.groups.length} answer groups matched at this step. Saved bundle: ${row.distinct_ids} distinct passages, ${row.repeated_slots} repeated slots, ${row.output_tokens} ${manual !== null ? "passage-text tokens (excludes question/titles)" : "formatted-input tokens (includes question/titles)"}; recall ${percent(row.recall)}.`;
  $("groups").innerHTML = current.groups
    .map(
      (g, n) =>
        `<span class="group${covered.has(n) ? " covered" : ""}">${covered.has(n) ? "✓ " : ""}${n + 1}. ${escape(g[0])}</span>`,
    )
    .join("");
  coverageMap(row.selected.slice(0, count));
  $("candidates").innerHTML = current.candidates
    .map(
      (d) =>
        `<tr><td>${candidateSelection(d)}</td><td>${d.rank + 1}. <a href="https://en.wikipedia.org/wiki/${encodeURIComponent(d.title.replaceAll(" ", "_"))}" target="_blank" rel="noopener">${escape(d.title)}</a><br>${escape(d.id)}</td><td>${d.covers.map((n) => n + 1).join(", ") || "None"}</td><td>${d.token_count}</td></tr>`,
    )
    .join("");
  document.querySelectorAll("[data-doc]").forEach((input) =>
    input.addEventListener("change", () => {
      stop();
      const proposed = new Set(manual || []);
      input.checked
        ? proposed.add(input.dataset.doc)
        : proposed.delete(input.dataset.doc);
      if (proposed.size > budget) {
        input.checked = false;
        status(`The ${budget}-slot budget is full. Remove a passage first.`);
        return;
      }
      manual = [...proposed];
      $("step").value = manual.length;
      renderCase();
    }),
  );
  document
    .querySelectorAll("[data-budget]")
    .forEach((b) =>
      b.setAttribute(
        "aria-pressed",
        String(Number(b.dataset.budget) === budget),
      ),
    );
}
function candidateSelection(doc) {
  const first = current.candidates.find((d) => d.id === doc.id);
  if (first !== doc) return `Same passage as rank ${first.rank + 1}`;
  return `<input type="checkbox" data-doc="${escape(doc.id)}" aria-label="Select ${escape(doc.title)} passage ${escape(doc.id)}" ${manual?.includes(doc.id) ? "checked" : ""}>`;
}
function coverageMap(ids) {
  const docs = ids.map((id) => current.candidates.find((d) => d.id === id));
  const groups = current.groups.slice(0, 12),
    height = Math.max(160, groups.length * 38 + 70, docs.length * 48 + 70);
  let svg = `<svg viewBox="0 0 900 ${height}" role="img" aria-labelledby="map-title map-desc"><title id="map-title">Selected slots and matched answer groups</title><desc id="map-desc">Edges show automatic annotation matches for the visible slots. The first ${groups.length} of ${current.groups.length} groups are drawn; every group is listed below.</desc><text x="20" y="26" fill="var(--ink)" font-size="16">Occupied slots</text><text x="600" y="26" fill="var(--ink)" font-size="16">Answer groups (${groups.length}/${current.groups.length} drawn)</text>`;
  docs.forEach((doc, n) =>
    doc.covers
      .filter((g) => g < groups.length)
      .forEach((g) => {
        svg += `<path d="M290 ${62 + n * 48} C420 ${62 + n * 48},460 ${60 + g * 38},590 ${60 + g * 38}" fill="none" stroke="var(--border)" stroke-width="2"/>`;
      }),
  );
  docs.forEach((doc, n) => {
    svg += `<rect x="16" y="${44 + n * 48}" width="274" height="36" rx="6" fill="var(--surface)" stroke="var(--accent)" stroke-width="2"/><text x="26" y="${67 + n * 48}" fill="var(--ink)" font-size="14">${n + 1}. ${escape(doc.title.slice(0, 30))}</text>`;
  });
  groups.forEach((group, n) => {
    const hit = docs.some((d) => d.covers.includes(n));
    svg += `<circle cx="590" cy="${60 + n * 38}" r="6" fill="${hit ? "var(--accent)" : "var(--surface)"}" stroke="var(--border)" stroke-width="2"/><text x="610" y="${65 + n * 38}" fill="var(--ink)" font-size="14">${n + 1}. ${escape(group[0].slice(0, 32))}</text>`;
  });
  $("coverage-map").innerHTML = svg + "</svg>";
}
function resetBundle() {
  stop();
  manual = null;
  $("step").value = budget;
  renderCase();
}
function listCases() {
  const query = $("search").value.trim().toLocaleLowerCase(),
    split = $("split").value;
  const filtered = index.filter(
    (c) =>
      (split === "all" || c.split === split) &&
      c.question.toLocaleLowerCase().includes(query) &&
      ($("outcome").value === "all" ||
        ($("outcome").value === "duplicates"
          ? c.duplicates
          : $("outcome").value === "gain"
            ? c.gain
            : !c.gain)),
  );
  const pages = Math.max(1, Math.ceil(filtered.length / 6));
  page = Math.min(page, pages - 1);
  $("case-list").replaceChildren();
  for (const item of filtered.slice(page * 6, page * 6 + 6)) {
    const button = document.createElement("button");
    button.textContent = item.question;
    button.setAttribute(
      "aria-pressed",
      String(current?.id === item.id && current?.split === item.split),
    );
    button.addEventListener("click", () => loadCase(item));
    $("case-list").append(button);
  }
  if (!filtered.length)
    $("case-list").textContent =
      "No saved questions match. Clear filters to restore the cohort.";
  $("page-count").textContent =
    `${filtered.length} questions · page ${page + 1} of ${pages}`;
  $("previous").disabled = page === 0;
  $("next").disabled = page === pages - 1;
}
async function loadCase(item) {
  const version = ++request;
  stop();
  current = null;
  $("case-panel").hidden = true;
  $("case-panel").setAttribute("aria-busy", "true");
  status("Loading saved question…");
  try {
    let chunk = cache.get(item.chunk);
    if (!chunk) {
      chunk = await read(item.chunk);
      cache.set(item.chunk, chunk);
    }
    if (version !== request) return;
    const found = chunk.find((c) => c.id === item.id && c.split === item.split);
    if (!found || !Array.isArray(found.rows) || found.rows.length !== 28)
      throw new Error("Incomplete saved case");
    current = found;
    manual = null;
    $("step").value = budget;
    $("case-panel").hidden = false;
    $("case-panel").setAttribute("aria-busy", "false");
    $("retry").hidden = true;
    status("Saved evidence loaded. No model or retrieval runs in this page.");
    if (location.protocol !== "about:")
      history.replaceState(
        null,
        "",
        `#case=${encodeURIComponent(item.split + "/" + item.id)}`,
      );
    renderCase();
    listCases();
  } catch (error) {
    if (version !== request) return;
    status("This saved evidence could not load. Retry the request.");
    $("retry").hidden = false;
    $("retry").onclick = () => loadCase(item);
  }
}
function chart() {
  const data = overview.summaries.filter((r) => r.split === "test");
  $("result-rows").innerHTML = data
    .map(
      (r) =>
        `<tr><th scope="row">${escape(names[r.method])}${gold.has(r.method) ? " · gold" : ""}</th><td>${r.budget}</td><td>${percent(r.recall)}</td><td>${percent(r.full_coverage)}</td><td>${r.repeated_slots.toFixed(3)}</td></tr>`,
    )
    .join("");
  const methods = Object.keys(names);
  let svg =
    '<svg viewBox="0 0 900 470" role="img" aria-labelledby="chart-title chart-desc"><title id="chart-title">Test recall by document budget</title><desc id="chart-desc">Seven measured policies, budgets one, three, six and twelve. The exact values are in the adjacent results table.</desc>';
  [0, 0.2, 0.4, 0.6, 0.8, 1].forEach((v) => {
    const y = 340 - v * 280;
    svg += `<path d="M70 ${y}H850" stroke="var(--border)" stroke-dasharray="3 5"/><text x="15" y="${y + 5}" fill="var(--ink)" font-size="16">${Math.round(v * 100)}%</text>`;
  });
  [1, 3, 6, 12].forEach(
    (b, n) =>
      (svg += `<text x="${85 + n * 250}" y="370" fill="var(--ink)" font-size="16">${b} slots</text>`),
  );
  methods.forEach((method, n) => {
    const points = [1, 3, 6, 12].map((b, i) => {
      const r = data.find((r) => r.method === method && r.budget === b);
      return `${100 + i * 250},${340 - r.recall * 280}`;
    });
    const color =
      n % 3 === 0
        ? "var(--comparison)"
        : n % 3 === 1
          ? "var(--accent)"
          : "var(--ink)";
    svg += `<polyline points="${points.join(" ")}" fill="none" stroke="${color}" stroke-width="3" ${n < 4 ? 'stroke-dasharray="5 5"' : ""}/>`;
    points.forEach((p) => {
      const [x, y] = p.split(",");
      svg += `<circle cx="${x}" cy="${y}" r="${3 + n * 0.35}" fill="${color}"/>`;
    });
    svg += `<text x="${15 + (n % 3) * 295}" y="${405 + Math.floor(n / 3) * 24}" fill="${color}" font-size="14">${n < 4 ? "– –" : "━━"} ${escape(names[method])}</text>`;
  });
  $("chart").innerHTML = svg + "</svg>";
}
async function start() {
  try {
    [overview, index] = await Promise.all([
      read("data/overview.json"),
      read("data/index.json"),
    ]);
    if (index.length !== 1973 || overview.summaries.length !== 56)
      throw new Error("Incomplete study projection");
    current = overview.example;
    const exampleRow = current.rows.find(
        (r) => r.method === "native_answer_first" && r.budget === 3,
      ),
      seen = new Set();
    $("hero-slots").innerHTML = exampleRow.selected
      .map((id, n) => {
        const d = current.candidates.find((d) => d.id === id),
          repeated = seen.has(id);
        seen.add(id);
        return slotMarkup(d, n, repeated);
      })
      .join("");
    $("identity").textContent =
      "Validated first study SHA-256: " + overview.study_sha256;
    chart();
    listCases();
    const deep = decodeURIComponent(location.hash.replace(/^#case=/, ""));
    const item =
      index.find((c) => c.split + "/" + c.id === deep) ||
      index.find((c) => c.id === current.id && c.split === current.split);
    if (location.hash.startsWith("#case=")) $("workspace").open = true;
    await loadCase(item);
  } catch (error) {
    status("This saved evidence could not load. Retry the request.");
    $("retry").hidden = false;
    $("retry").onclick = start;
  }
}

async function showSource() {
  $("source-code").textContent = "Loading source…";
  try {
    const response = await fetch($("source-file").value);
    if (!response.ok) throw new Error("Source unavailable");
    $("source-code").textContent = await response.text();
  } catch {
    $("source-code").textContent =
      "Source could not load. Choose the file again to retry.";
  }
}

function bindControls() {
  $("outcome").onchange = () => {
    page = 0;
    listCases();
  };
  $("inspect").onclick = () => {
    $("workspace").open = true;
    $("desk-heading").focus();
    $("workspace").scrollIntoView({ block: "start" });
  };
  $("search").oninput = () => {
    page = 0;
    listCases();
  };
  $("split").onchange = () => {
    page = 0;
    listCases();
  };
  $("previous").onclick = () => {
    page--;
    listCases();
  };
  $("next").onclick = () => {
    page++;
    listCases();
  };
  $("method").onchange = resetBundle;
  $("manual-reset").onclick = resetBundle;
  $("budgets").onclick = (e) => {
    if (e.target.dataset.budget) {
      budget = Number(e.target.dataset.budget);
      resetBundle();
    }
  };
  $("step").oninput = () => {
    stop();
    renderCase();
  };
  $("reset").onclick = () => {
    stop();
    $("step").value = 0;
    renderCase();
  };
  $("play").onclick = () => {
    if (timer) {
      stop();
      return;
    }
    if (!current) return;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      $("step").value = chosen().selected.length;
      renderCase();
      status(
        "Reduced motion: showing the complete bundle. Use Visible slots for static steps.",
      );
      return;
    }
    if (Number($("step").value) >= chosen().selected.length)
      $("step").value = 0;
    $("play").textContent = "Pause saved steps";
    renderCase();
    timer = setInterval(() => {
      if (!current) {
        stop();
        return;
      }
      $("step").value = Number($("step").value) + 1;
      renderCase();
      if (Number($("step").value) >= chosen().selected.length) stop();
    }, 1100);
  };
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stop();
  });
  new IntersectionObserver((entries) => {
    if (!entries[0].isIntersecting) stop();
  }).observe($("case-panel"));
  $("export").onclick = () => {
    if (!current) return;
    const payload = {
      schema: "answer-budget-context-v1",
      study_sha256: overview.study_sha256,
      input_sha256: overview.inputs[current.split],
      split: current.split,
      id: current.id,
      budget,
      method: manual !== null ? "manual" : $("method").value,
      selected_ids: chosen().selected,
      oracle_annotation_access: manual !== null || gold.has($("method").value),
    };
    const url = URL.createObjectURL(
        new Blob([JSON.stringify(payload, null, 2) + "\n"], {
          type: "application/json",
        }),
      ),
      link = document.createElement("a");
    link.href = url;
    link.download = "selection.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    status(
      "Context manifest downloaded. Build passage text locally with the checked CLI.",
    );
  };

  $("text-size").onclick = () => {
    const value = Number(
      getComputedStyle(document.documentElement).getPropertyValue(
        "--font-scale",
      ),
    );
    adjSize(value >= 2.5 ? 1 - value : 0.5);
  };
  $("theme").onclick = () => {
    document.documentElement.dataset.theme =
      document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  };

  $("edit-open").onclick = () => {
    stop();
    openEditor();
  };
  $("source-open").onclick = () => {
    stop();
    $("source-dialog").showModal();
    showSource();
  };
  $("source-file").onchange = showSource;
  $("source-close").onclick = () => $("source-dialog").close();
}
bindControls();
document.addEventListener("ui-content-restored", () => {
  stop();
  bindControls();
  if (overview) {
    chart();
    listCases();
    renderCase();
  }
});
start();
