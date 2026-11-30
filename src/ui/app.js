(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];

  const state = {
    sprite: null, rom: null, mail: "green", pal: null, palTouched: false,
    out: "", outAuto: true, busy: false, fitError: null, openMore: {},
  };
  const api = () => (window.pywebview && window.pywebview.api) || null;
  const lower = (s) => s.charAt(0).toLowerCase() + s.slice(1);

  function svgIcon(id) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", id);
    svg.append(use);
    return svg;
  }

  function img(src, alt) {
    const i = new Image();
    if (src) i.src = src;
    i.alt = alt;
    i.draggable = false;
    return i;
  }

  // ------------------------------------------------------------ crisp pixels
  // Every sprite image is drawn at a whole number of device pixels per sprite
  // pixel, so nearest-neighbor scaling never makes uneven pixels.
  let kStage = 6;
  function applyScale() {
    const dpr = window.devicePixelRatio || 1;
    const whole = (target) => Math.max(1, Math.round(target * dpr)) / dpr;
    kStage = whole(6);
    const root = document.documentElement.style;
    root.setProperty("--k-stage", kStage);
    root.setProperty("--k-pose", whole(3));
    root.setProperty("--k-icon", whole(1.25));
    window.matchMedia(`(resolution: ${dpr}dppx)`).addEventListener("change", applyScale, { once: true });
  }
  applyScale();

  // ------------------------------------------------------------ files
  function setFile(kind, res) {
    const row = $(kind === "sprite" ? "#file-sprite" : "#file-rom");
    const title = $(".file-title", row), sub = $(".file-sub", row), icon = $(".file-icon", row);
    const btn = $("[data-browse]", row);
    if (!res) return;
    if (!res.ok) {
      row.dataset.state = "error";
      title.textContent = kind === "sprite" ? "Sprite" : "ROM";
      sub.textContent = res.error;
      sub.title = res.error;
      icon.replaceChildren(svgIcon("#i-alert"));
      btn.textContent = "Browse";
      state[kind] = null;
      if (kind === "rom") { state.out = ""; renderOut(); renderPals(); }
      state.fitError = null;
      renderAll();
      return;
    }
    row.dataset.state = "loaded";
    btn.textContent = "Change";
    if (kind === "sprite") {
      state.sprite = res;
      title.textContent = res.name;
      sub.textContent = (res.author ? `by ${res.author}  ·  ` : "") + res.file;
    } else {
      state.rom = res;
      title.textContent = res.file;
      sub.textContent = `${res.kind}  ·  ${res.size_mb} MB`;
      if (!state.palTouched) state.pal = String(res.best);
      state.openMore = {};
      renderPals();
    }
    title.title = title.textContent;
    sub.title = sub.textContent;
    renderIcons();
    refreshOut();
    renderAll();
    checkFit();
  }

  function renderIcons() {
    if (state.sprite) {
      $("#file-sprite .file-icon").replaceChildren(img(state.sprite.mails[state.mail].frames.down, ""));
    }
    if (state.rom) $("#file-rom .file-icon").replaceChildren(img(state.rom.vanilla.down, ""));
  }

  async function checkFit() {
    state.fitError = null;
    if (!state.sprite || !state.rom || !api()) { renderAction(); return; }
    const res = await api().check_fit(state.rom.path, state.sprite.path, state.mail);
    state.fitError = res.error || null;
    revealPal();
    $("#file-sprite").classList.toggle("warn", !!state.fitError);
    $("#file-sprite .file-sub").textContent = state.fitError
      ? "Too big for this ROM's Zelda slot"
      : (state.sprite.author ? `by ${state.sprite.author}  ·  ` : "") + state.sprite.file;
    renderStage();
    renderAction();
  }

  async function refreshOut() {
    if (!state.rom) return;
    if (state.outAuto && api()) {
      state.out = await api().default_out(state.rom.path, state.sprite ? state.sprite.path : "");
    }
    renderOut();
    renderAction();
  }

  function renderOut() {
    const box = $("#out");
    box.hidden = !state.out;
    if (!state.out) return;
    const parts = state.out.split(/[\\/]/);
    const short = parts.length > 1 ? `${parts[parts.length - 2]}\\${parts[parts.length - 1]}` : state.out;
    $("#out-path").textContent = short;
    $("#out-path").title = state.out;
  }

  // ------------------------------------------------------------ mail
  function renderMails() {
    $$(".mail").forEach((b) => {
      const m = b.dataset.mail;
      b.setAttribute("aria-checked", String(m === state.mail));
      b.tabIndex = m === state.mail ? 0 : -1;
      b.disabled = !state.sprite;
      const chips = $(".chips", b);
      chips.replaceChildren();
      chips.hidden = !state.sprite;
      if (state.sprite) {
        state.sprite.mails[m].colors.forEach((c) => {
          const i = document.createElement("i");
          i.style.background = c;
          chips.append(i);
        });
      }
    });
  }

  function pickMail(m) {
    if (!state.sprite || m === state.mail) return;
    state.mail = m;
    renderMails();
    renderIcons();
    renderStage(true);
    checkFit();
  }

  // ------------------------------------------------------------ palettes
  function about(n) {
    const r = Math.round(n);
    return r === 1 ? "about 1 pickup" : `about ${r} pickups`;
  }

  function escapeLine(p) {
    const inRooms = p.escape.filter((x) => x.how === "room").map((x) => lower(x.name));
    const pick = p.escape.filter((x) => x.how !== "room").map((x) => lower(x.name));
    const rooms = p.placed
      ? `${p.placed} standing in the rooms (${inRooms.join(", ")})`
      : "nobody standing in the rooms";
    const pickups = pick.length ? `${about(p.pickups)} (${pick.join(", ")})` : "no pickups";
    return `In the escape: ${rooms}, ${pickups}.`;
  }

  function tag(text, cls) {
    const t = document.createElement("span");
    t.className = cls;
    t.textContent = text;
    return t;
  }

  function renderPals() {
    const box = $("#pals");
    box.replaceChildren();
    [1, 2, 3, 4].forEach((n) => {
      const key = String(n);
      const b = document.createElement("div");
      b.className = "pal";
      b.setAttribute("role", "radio");
      const radio = document.createElement("span");
      radio.className = "radio";
      const head = document.createElement("span");
      head.className = "pal-head";
      const name = document.createElement("span");
      name.className = "pal-name";
      name.textContent = `Palette ${n}`;
      head.append(name);
      const line = document.createElement("span");
      line.className = "pal-line";
      b.append(radio, head, line);
      if (state.rom) {
        const p = state.rom.pals[key];
        if (String(state.rom.best) === key) head.append(tag("Fewest in the escape", "tag"));
        if (n === 4) head.append(tag("Zelda's original", "tag tag-quiet"));
        line.textContent = escapeLine(p);
        const more = document.createElement("span");
        more.className = "pal-more";
        if (!p.elsewhere.length) {
          more.textContent = "Nobody else uses it.";
        } else {
          const LIMIT = 6;
          const open = state.openMore[key] || p.elsewhere.length <= LIMIT + 1;
          const names = open ? p.elsewhere : p.elsewhere.slice(0, LIMIT);
          more.append(`Elsewhere: ${names.map(lower).join(", ")}`);
          if (!open) {
            more.append(" and ");
            const t = document.createElement("button");
            t.type = "button";
            t.className = "link";
            t.textContent = `${p.elsewhere.length - LIMIT} more`;
            t.addEventListener("click", (e) => { e.stopPropagation(); state.openMore[key] = true; renderPals(); });
            more.append(t);
          }
          more.append(".");
        }
        b.append(more);
        const on = state.pal === key;
        b.setAttribute("aria-checked", String(on));
        b.tabIndex = on ? 0 : -1;
        b.addEventListener("click", () => pickPal(key));
        b.addEventListener("keydown", (e) => {
          if (e.target === b && (e.key === " " || e.key === "Enter")) { e.preventDefault(); pickPal(key); }
        });
      } else {
        b.classList.add("pal-skeleton");
        b.setAttribute("aria-disabled", "true");
        b.setAttribute("aria-checked", "false");
        line.textContent = "Who shares it shows up once a ROM is loaded.";
      }
      box.append(b);
    });
    const note = $("#pal-note");
    if (!state.rom) {
      note.className = "note";
      note.textContent = "All four are shared with other sprites. Load a ROM to see who.";
    } else if (state.rom.hook) {
      note.className = "note";
      note.textContent = "Her colors only load while she's in her cell, following you, or in the sanctuary. The rest of the game keeps its own.";
    } else {
      note.className = "note warn";
      note.textContent = `This ROM can't take the escape-only patch (${state.rom.hook_reason}), so her colors replace palette ${state.pal} in the light world all game.`;
    }
    if (state.rom && !state.rom.rooms_read) {
      note.textContent += " This ROM moves the room lists, so the escape names come from the original game.";
    }
    revealPal();
  }

  function revealPal() {
    requestAnimationFrame(() => {
      const el = $('#pals [aria-checked="true"]');
      if (el) el.scrollIntoView({ block: "nearest" });
    });
  }

  function pickPal(key) {
    const hadFocus = document.activeElement && document.activeElement.closest && document.activeElement.closest("#pals");
    state.pal = key;
    state.palTouched = true;
    renderPals();
    const el = $('#pals [aria-checked="true"]');
    if (el && hadFocus) el.focus();
  }

  function arrowNav(group, items, current, pick) {
    group.addEventListener("keydown", (e) => {
      const keys = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 };
      if (!(e.key in keys)) return;
      const list = items();
      if (!list.length) return;
      e.preventDefault();
      const i = list.indexOf(current());
      pick(list[(i + keys[e.key] + list.length) % list.length]);
      const el = group.querySelector('[aria-checked="true"]');
      if (el) el.focus();
    });
  }

  // ------------------------------------------------------------ stage
  const walker = $("#walker"), floor = $("#floor");
  const walkImg = img("", "");
  walker.prepend(walkImg);
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  let frames = null;
  let x = 40, dir = 1, gameFrames = 0, pause = 0, last = performance.now(), shown = "", laps = 0, lit = "";
  const SPEED = 110; // css px per second

  function currentFrames() {
    if (state.sprite) return state.sprite.mails[state.mail].frames;
    if (state.rom) return state.rom.vanilla;
    return null;
  }

  function renderStage(swap) {
    frames = currentFrames();
    $("#stage-empty").hidden = !!frames;
    walker.classList.toggle("on", !!frames);
    $("#poses").hidden = !frames;
    const cap = $("#stage-caption");
    cap.textContent = state.fitError ? "This sprite won't fit in this ROM."
      : !state.sprite && state.rom ? "The ROM's own Zelda. Add a sprite to swap her." : "";
    cap.classList.toggle("warn", !!state.fitError);
    walker.classList.toggle("dim", !!state.fitError);
    $(".stage").classList.toggle("unfit", !!state.fitError);
    cap.hidden = !cap.textContent;
    $$(".pose").forEach((p) => {
      p.replaceChildren();
      if (frames) p.append(img(frames[p.dataset.pose], p.dataset.alt));
    });
    shown = "";
    lit = "";
    if (swap && !reduce.matches) {
      const fade = [{ opacity: 0.2, filter: "brightness(1.6)" }, { opacity: 1, filter: "brightness(1)" }];
      const opts = { duration: 240, easing: "cubic-bezier(.22,1,.36,1)" };
      walker.animate(fade, opts);
      $$(".pose img").forEach((i) => i.animate(fade, opts));
    }
  }

  function show(key) {
    if (key === shown || !frames) return;
    shown = key;
    walkImg.src = frames[key];
    walkImg.alt = state.sprite ? `${state.sprite.name} walking` : "Zelda walking";
    const pose = key.replace("_b", "");
    if (pose !== lit) {
      lit = pose;
      $$("#poses li").forEach((li) => li.classList.toggle("lit", $(".pose", li).dataset.pose === pose));
    }
  }

  function tick(now) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    if (frames) {
      const w = floor.clientWidth;
      const ws = 16 * kStage;
      const lo = 24, hi = Math.max(lo, w - ws - 24);
      if (reduce.matches) {
        x = (w - ws) / 2;
        show("down");
      } else if (pause > 0) {
        pause -= dt;
        show("down");
      } else {
        x += dir * SPEED * dt;
        gameFrames += dt * 60;
        if (x >= hi) { x = hi; dir = -1; laps++; if (laps % 2 === 1) pause = 1.1; }
        if (x <= lo) { x = lo; dir = 1; }
        const b = Math.floor(gameFrames / 8) % 2 === 1;
        show((dir > 0 ? "right" : "left") + (b ? "_b" : ""));
      }
      const dpr = window.devicePixelRatio || 1;
      walker.style.transform = `translateX(${Math.round(x * dpr) / dpr}px)`;
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);

  // ------------------------------------------------------------ action
  function renderAction() {
    const btn = $("#create");
    const ready = state.sprite && state.rom && state.pal && state.out && !state.fitError;
    btn.disabled = !ready || state.busy;
    const st = $("#status");
    if (state.busy || st.classList.contains("ok") || st.classList.contains("err-run")) return;
    if (state.fitError) { status("err", state.fitError); return; }
    let hint = "Add a sprite and a ROM to start.";
    if (state.sprite && !state.rom) hint = "Now add your ROM.";
    if (!state.sprite && state.rom) hint = "Now add a sprite.";
    if (state.sprite && state.rom) hint = "Makes a new file. Your original ROM isn't changed.";
    status("", hint);
  }

  function status(kind, text, extra) {
    const el = $("#status");
    el.className = "status" + (kind ? " " + kind : "");
    el.replaceChildren();
    if (kind) el.append(svgIcon(kind === "ok" ? "#i-check" : "#i-alert"));
    const span = document.createElement("span");
    span.className = "status-text";
    span.textContent = text;
    if (extra) span.append(extra);
    el.append(span);
  }

  function clearResult() {
    $("#status").className = "status";
    $("#log").textContent = "Nothing yet.";
    $("#details").open = false;
    renderAction();
  }

  async function create() {
    if (!api() || $("#create").disabled) return;
    state.busy = true;
    const btn = $("#create");
    btn.setAttribute("aria-busy", "true");
    $(".primary-label", btn).textContent = "Creating";
    renderAction();
    status("", "Writing the new ROM.");
    const res = await api().create({
      sprite: state.sprite.path, rom: state.rom.path, out: state.out,
      mail: state.mail, pal: state.pal,
    });
    state.busy = false;
    btn.removeAttribute("aria-busy");
    $(".primary-label", btn).textContent = "Create patched ROM";
    $("#log").textContent = (res.log || []).join("\n") || "Nothing logged.";
    if (res.ok) {
      const a = document.createElement("button");
      a.className = "link";
      a.type = "button";
      a.textContent = "Show in folder";
      a.addEventListener("click", () => api().reveal(res.out));
      const msg = res.mode === "static"
        ? `Saved ${res.file}. Her colors went into the palette itself, see Details.`
        : `Saved ${res.file}.`;
      status("ok", msg + " ", a);
    } else {
      status("err err-run", res.error);
    }
    renderAction();
    revealPal();
  }

  // ------------------------------------------------------------ drag and drop
  let depth = 0;
  const dz = $("#dropzone");
  window.addEventListener("dragenter", (e) => { e.preventDefault(); depth++; dz.classList.add("on"); });
  window.addEventListener("dragleave", () => { depth = Math.max(0, depth - 1); if (!depth) dz.classList.remove("on"); });
  window.addEventListener("dragover", (e) => e.preventDefault());
  window.addEventListener("drop", (e) => { e.preventDefault(); depth = 0; dz.classList.remove("on"); });

  // ------------------------------------------------------------ wiring
  $$("[data-browse]").forEach((b) => b.addEventListener("click", async () => {
    if (!api()) return;
    const kind = b.dataset.browse;
    const res = await api().browse(kind);
    if (res) { clearResult(); setFile(kind, res); }
  }));
  $("[data-site]").addEventListener("click", () => api() && api().open_sprites_site());
  $$(".mail").forEach((b) => b.addEventListener("click", () => pickMail(b.dataset.mail)));
  arrowNav($(".mails"), () => (state.sprite ? ["green", "blue", "red"] : []), () => state.mail, pickMail);
  arrowNav($("#pals"), () => (state.rom ? ["1", "2", "3", "4"] : []), () => state.pal, pickPal);
  $("#out-change").addEventListener("click", async () => {
    if (!api()) return;
    const p = await api().browse_out(state.out);
    if (p) { state.out = p; state.outAuto = false; renderOut(); clearResult(); }
  });
  $("#create").addEventListener("click", create);
  $("#details").addEventListener("toggle", revealPal);

  function renderAll() {
    renderMails();
    renderStage();
    renderAction();
  }

  window.app = {
    dropped(res) {
      clearResult();
      if (res.sprite) setFile("sprite", res.sprite);
      if (res.rom) setFile("rom", res.rom);
      if (res.error && !res.sprite && !res.rom) status("err err-run", res.error);
    },
    _state: state,
  };

  renderPals();
  renderAll();
})();
