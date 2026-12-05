// The menu bar, the settings it holds, and the help dialogs.
//
// Menu items carry data-action. An action is handled here if it only concerns
// the page (settings, help, the file picker); otherwise it is passed to the
// Python side, which registers itself as window.tdsm.run.

(() => {
  const DEFAULTS = { palette: "magenta-green", values: "normalised", digits: "4", theme: "auto" };
  const STORE = "tdsm-settings";

  function load() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORE) || "{}");
      const settings = { ...DEFAULTS };
      for (const key of Object.keys(DEFAULTS)) {
        if (typeof saved[key] === "string") settings[key] = saved[key];
      }
      return settings;
    } catch {
      return { ...DEFAULTS }; // storage is unavailable or its content is unusable
    }
  }

  function save() {
    try { localStorage.setItem(STORE, JSON.stringify(tdsm.settings)); } catch { /* not kept */ }
  }

  const tdsm = (window.tdsm = {
    settings: load(),
    run: null, // set by main.py once Python is ready
    state: { python: false, workbook: false, table: false, plot: false },

    // Called from Python: which kinds of item can be used now.
    setState(changes) {
      Object.assign(tdsm.state, changes);
      for (const item of document.querySelectorAll("[data-needs]")) {
        const usable = tdsm.state[item.dataset.needs];
        item.disabled = !usable;
        item.setAttribute("aria-disabled", String(!usable));
      }
    },

    // Called from Python: tick one item of a group, e.g. the current view.
    setChecked(group, action) {
      for (const item of document.querySelectorAll(`[data-group="${group}"]`)) {
        item.setAttribute("aria-checked", String(item.dataset.action === action));
      }
    },
  });

  function applyTheme() {
    const theme = tdsm.settings.theme;
    if (theme === "auto") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = theme;
  }
  applyTheme(); // before the page is drawn, so that it does not flash

  function showSettings() {
    for (const key of Object.keys(DEFAULTS)) {
      tdsm.setChecked(key, `setting:${key}:${tdsm.settings[key]}`);
    }
  }

  function act(action) {
    const [kind, name, value] = action.split(":");
    if (kind === "setting") {
      if (name === "reset") tdsm.settings = { ...DEFAULTS };
      else tdsm.settings[name] = value;
      save();
      applyTheme();
      showSettings();
      if (tdsm.run) tdsm.run("settings");
    } else if (kind === "help") {
      document.getElementById(`dialog-${name}`).showModal();
    } else if (action === "file:open") {
      document.getElementById("file").click();
    } else if (tdsm.run) {
      tdsm.run(action);
    }
  }

  // ----- opening and closing menus

  const menus = () => [...document.querySelectorAll("#menubar .menu")];
  const title = (menu) => menu.querySelector(":scope > button");
  const list = (menu) => menu.querySelector(".items");
  const usable = (menu) =>
    [...list(menu).querySelectorAll("[role^=menuitem]")].filter((item) => !item.disabled);
  const openMenu = () => menus().find((menu) => !list(menu).hidden);

  function close(menu, { focus = false } = {}) {
    if (!menu) return;
    list(menu).hidden = true;
    title(menu).setAttribute("aria-expanded", "false");
    if (focus) title(menu).focus();
  }

  function open(menu, { focus = "none" } = {}) {
    const current = openMenu();
    if (current && current !== menu) close(current);
    list(menu).hidden = false;
    title(menu).setAttribute("aria-expanded", "true");
    const items = usable(menu);
    if (focus === "first" && items.length) items[0].focus();
    if (focus === "last" && items.length) items[items.length - 1].focus();
  }

  function move(from, step) {
    const all = menus();
    const next = all[(all.indexOf(from) + step + all.length) % all.length];
    open(next, { focus: "first" });
  }

  document.addEventListener("DOMContentLoaded", () => {
    tdsm.setState({});
    showSettings();

    // The snakes stand still for people who have asked for less motion.
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      document.getElementById("ouroboros").pauseAnimations();
    }

    for (const menu of menus()) {
      title(menu).addEventListener("click", () => {
        if (list(menu).hidden) open(menu);
        else close(menu);
      });
      // once one menu is open, pointing at another opens it
      title(menu).addEventListener("pointerenter", () => {
        if (openMenu() && openMenu() !== menu) open(menu);
      });
      title(menu).addEventListener("keydown", (event) => {
        if (event.key === "ArrowDown") { event.preventDefault(); open(menu, { focus: "first" }); }
        if (event.key === "ArrowUp") { event.preventDefault(); open(menu, { focus: "last" }); }
        if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
          event.preventDefault();
          const all = menus();
          const step = event.key === "ArrowRight" ? 1 : -1;
          title(all[(all.indexOf(menu) + step + all.length) % all.length]).focus();
        }
      });
      list(menu).addEventListener("keydown", (event) => {
        const items = usable(menu);
        const at = items.indexOf(document.activeElement);
        const go = (index) => { event.preventDefault(); items[(index + items.length) % items.length]?.focus(); };
        if (event.key === "ArrowDown") go(at + 1);
        else if (event.key === "ArrowUp") go(at - 1);
        else if (event.key === "Home") go(0);
        else if (event.key === "End") go(items.length - 1);
        else if (event.key === "ArrowRight") { event.preventDefault(); move(menu, 1); }
        else if (event.key === "ArrowLeft") { event.preventDefault(); move(menu, -1); }
        else if (event.key === "Escape") { event.preventDefault(); close(menu, { focus: true }); }
        else if (event.key === "Tab") close(menu);
      });
    }

    document.addEventListener("click", (event) => {
      const item = event.target.closest("[data-action]");
      const inMenu = event.target.closest("#menubar .items");
      if (item && !item.disabled) {
        if (inMenu) close(openMenu());
        act(item.dataset.action);
      } else if (event.target.closest("#menubar .items a")) {
        close(openMenu());
      } else if (!event.target.closest("#menubar")) {
        close(openMenu());
      }
    });

    document.getElementById("copy-bibtex").addEventListener("click", async (event) => {
      const button = event.currentTarget;
      try {
        await navigator.clipboard.writeText(document.getElementById("bibtex").textContent);
        button.textContent = "Copied";
      } catch {
        button.textContent = "Could not copy; select the text instead";
      }
      setTimeout(() => { button.textContent = "Copy BibTeX"; }, 2500);
    });

    // Dropping a workbook anywhere on the page is the same as choosing it.
    const input = document.getElementById("file");
    for (const type of ["dragenter", "dragover"]) {
      document.addEventListener(type, (event) => {
        event.preventDefault();
        document.body.classList.add("dropping");
      });
    }
    for (const type of ["dragleave", "drop"]) {
      document.addEventListener(type, (event) => {
        event.preventDefault();
        document.body.classList.remove("dropping");
      });
    }
    document.addEventListener("drop", (event) => {
      if (!tdsm.state.python || !event.dataTransfer.files.length) return;
      input.files = event.dataTransfer.files;
      input.dispatchEvent(new Event("change"));
    });
  });
})();
