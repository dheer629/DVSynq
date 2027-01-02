/* Search belongs to the foreground editor or terminal, never to the SSH input stream. */
"use strict";
const SearchUI = (() => {
  let current, query = "", options = {regex:false, mc:false, ww:false};
  const top = () => $$("#modal-root .overlay").at(-1);
  function editor() {
    const a = document.activeElement;
    if (a.closest(".search-box")) return current?.field;
    if (top() && !top().contains(a)) return top().querySelector("#ed,#sc-code,#tw-in,#search-copy,textarea:not([disabled])");
    if (a.matches("textarea:not(.xterm-helper-textarea),#cmd-input") && !a.closest(".xterm")) return a;
    return top()?.querySelector("#ed,#sc-code,#tw-in,#search-copy,textarea:not([disabled])");
  }
  function close(focus = true) {
    if (!current) return;
    const {box, field, tab} = current;
    current = null;
    box.remove();
    if (tab && S.tabs.get(tab.id) === tab) tab.search.clearDecorations();
    if (focus) {
      if (field?.isConnected) field.focus();
      else S.tabs.get(S.active)?.term.focus();
    }
  }
  function allTabs() {
    close(false);
    if (!L.hotbar) { L.findOnly = L.minimal; toggleBar("hotbar"); }       // slim view: only the search field, Esc closes it
    const q = $("#hb-q"), sel = S.tabs.get(S.active)?.term.getSelection();
    if (sel && !sel.includes("\n")) q.value = sel.trim();
    else if (!q.value) q.value = query;
    $("#hb-scope").value = findOpts.scope = "all";
    q.focus(); q.select();
    q.scrollIntoView({block:"nearest",inline:"nearest"});
  }
  function scratch(tab, text) {
    const m = modal("Replace · " + esc(tab?.info.title || "Text"),
      '<div class="small">Editable copy only. Your session and original output stay unchanged.</div>' +
      '<textarea id="search-copy" class="mono" aria-label="Editable copy" spellcheck="false"></textarea>',
      [["Copy text", "", () => { clipWrite(area.value); }],
       ["Save as .txt", "primary", () => { saveText(area.value, "utf8-crlf", "terminal-output.txt"); }]],
      {wide:true, onclose:()=>{ close(false); if (!top()) tab?.term.focus(); }});
    const area = $("#search-copy", m.el);
    area.value = text;
    area.setSelectionRange(0,0);
    return area;
  }
  function open(replace = false, tab = null) {
    let field = tab ? null : editor();
    if (!tab && !field && top() && !$(".reader", top())) return;
    tab = field ? null : tab || S.tabs.get(S.active);
    const prev = current?.box.isConnected && current;
    const selected = field ? field.value.slice(field.selectionStart,field.selectionEnd) : tab?.term.getSelection();
    if (!prev && selected && selected.length < 512 && !selected.includes("\n")) query = selected;
    const replacement = prev ? $("#fr-with",prev.box).value : "";
    close(false);
    const page = top()?.querySelector(".reader article");
    if (page && !field) {
      field = scratch(null,page.textContent);
      tab = null;
    }
    if (replace && (!field || field.readOnly)) {
      field = scratch(tab,field ? field.value : tab ? bufferText(tab) : "");
      tab = null;
    }
    if (!field && !tab) return allTabs();
    const box = document.createElement("section");
    box.className = "search-box";
    box.setAttribute("aria-label","Find and replace");
    box.innerHTML = [
      '<div class="fr-row"><input id="fr-query" aria-label="Find what" placeholder="Find what" spellcheck="false" autocomplete="off">',
      '<button type="button" data-op="prev" title="Shift+F3">Previous</button><button type="button" data-op="next" class="primary" title="F3">Next</button>',
      '<button type="button" data-op="toggle"></button><button type="button" data-op="close" aria-label="Close search" title="Esc">✕</button></div>',
      '<div class="fr-row fr-replace" hidden><input id="fr-with" placeholder="Replace with" aria-label="Replace with" spellcheck="false">',
      '<button type="button" data-op="one">Replace</button><button type="button" data-op="replaceAll">Replace all</button></div>',
      '<div class="fr-row"><label><input type="checkbox" data-flag="mc"> Match case</label>',
      '<label><input type="checkbox" data-flag="ww"> Whole word</label><label><input type="checkbox" data-flag="regex"> Regex</label>',
      '<button type="button" data-op="count">Count</button><output role="status"></output></div>'
    ].join("");
    for (const b of $$("button",box)) b.classList.add("btn","small");
    const parent = field?.closest(".modal");
    if (parent) $(".mh",parent).after(box);
    else if (field && field.closest("#agent-form")) field.before(box);
    else $("#terms").before(box);
    const q = $("#fr-query",box), to = $("#fr-with",box), status = $("output",box);
    q.value = query; to.value = replacement;
    $(".fr-replace",box).hidden = !replace;
    $('[data-op="toggle"]',box).textContent = replace ? "Find" : (field && !field.readOnly ? "Replace…" : "Replace in copy…");
    for (const cb of $$("[data-flag]",box)) {
      cb.checked = options[cb.dataset.flag];
      cb.onchange = () => { options[cb.dataset.flag] = cb.checked; status.value = ""; };
    }
    q.oninput = () => { query = q.value; status.value = ""; };
    function run(op) {
      if (op === "close") return close();
      if (op === "toggle") return open(!replace,tab);
      if (field && !field.isConnected || tab && S.tabs.get(S.active) !== tab) return close();
      try {
        query = q.value;
        const rx = buildRegex(query,options);
        if (op === "count") {
          const n = (field ? field.value : bufferText(tab)).match(rx)?.length || 0;
          status.value = n+" match"+(n===1?"":"es"); return;
        }
        const back = op === "prev";
        if (tab) {
          const opts = {regex:options.regex,caseSensitive:options.mc,wholeWord:options.ww,decorations:SEARCH_DECO};
          const hit = back ? tab.search.findPrevious(query,opts) : tab.search.findNext(query,opts);
          status.value = hit ? "Match selected" : "No matches";
          return;
        }
        const text = field.value, start = field.selectionStart, end = field.selectionEnd;
        function edit(a,b,value) {
          if (field.readOnly || field.disabled) throw Error("Read-only");
          field.focus(); field.setSelectionRange(a,b);
          // Chromium's edit transaction retains the native Ctrl+Z / Ctrl+Y history.
          if (!document.execCommand(value ? "insertText" : "delete",false,value)) {
            field.setRangeText(value,a,b,"end");
            field.dispatchEvent(new Event("input",{bubbles:true}));
          }
        }
        if (op === "replaceAll") {
          const n = text.match(rx)?.length || 0;
          if (n) edit(0,text.length,text.replace(rx,options.regex ? to.value : () => to.value));
          status.value = "Replaced "+n; return;
        }
        let first, last, before, after, exact;
        for (const hit of text.matchAll(rx)) {
          if (!hit[0].length) continue;
          first ||= hit; last = hit;
          if (hit.index + hit[0].length <= start) before = hit;
          if (hit.index === start && hit.index + hit[0].length === end) exact = hit;
          if (hit.index >= end) { after = hit; if (!back || before) break; }
        }
        const hit = (op === "one" && exact) || (back ? before || last : after || first);
        if (!hit) { status.value = "No matches"; return; }
        const a = hit.index, b = a+hit[0].length;
        if (op === "one") {
          const single = new RegExp(rx.source,rx.flags.replace("g","y"));
          single.lastIndex = a;
          const changed = options.regex ? text.replace(single,to.value) : "";
          const value = options.regex ? changed.slice(a, changed.length-(text.length-b)) : to.value;
          edit(a,b,value); status.value = "Replaced 1"; return;
        }
        field.focus(); field.setSelectionRange(a,b);
        const lineHeight = parseFloat(getComputedStyle(field).lineHeight) || 18;
        field.scrollTop = Math.max(0,(text.slice(0,a).split("\n").length-1)*lineHeight-field.clientHeight/2);
        status.value = "Match selected";
        q.focus({preventScroll:true});
      } catch(err) { status.value = err.message; }
    }
    current = {field,tab,box,run};
    if (parent) {
      const watch = new MutationObserver(() => {
        if (!box.isConnected) {
          if (current?.box === box) current = null;
          watch.disconnect();
        }
      });
      watch.observe($("#modal-root"), {childList:true,subtree:true});
    }
    box.onclick = e => { const op=e.target.closest("button")?.dataset.op; if (op) run(op); };
    box.onkeydown = e => {
      if (e.key==="Enter" && e.target.matches('input[type=text],input:not([type])') && !e.isComposing) {
        e.preventDefault(); e.stopPropagation(); run(e.shiftKey?"prev":e.target===to?"one":"next");
      }
    };
    // Opening the bar changes the terminal height. Settle the grid before xterm selects a hit.
    if (tab) fitTab(tab);
    q.focus(); q.select();
  }
  function goToLine() {
    const field = editor(), tab = field ? null : S.tabs.get(S.active);
    if (!field && (!tab || top())) return;
    const lines = field ? field.value.split("\n") : logicalLines(tab);
    if (!lines.length) return;
    const m = modal("Go to line", '<label for="fr-line">Line number (1–'+lines.length+')</label> ' +
      '<input id="fr-line" type="number" min="1" required max="'+lines.length+'">',
      [["Go", "primary", () => {
        const input = $("#fr-line",m.el);
        if (!input.reportValidity()) return false;
        const i = Number(input.value)-1;
        if (field) {
          const offset = lines.slice(0,i).reduce((n,l)=>n+l.length+1,0);
          field.focus(); field.setSelectionRange(offset,offset+lines[i].length);
          field.scrollTop = Math.max(0,i*(parseFloat(getComputedStyle(field).lineHeight)||18)-field.clientHeight/2);
        } else {
          revealHit(tab.id,lines[i].row,0,lines[i].text.length);
          tab.term.focus();
        }
        return true;
      }]]);
    $("#fr-line",m.el).onkeydown = e => { if(e.key==="Enter") { e.preventDefault(); $(".mf button",m.el).click(); } };
  }
  function step(back) {
    if (document.activeElement === $("#hb-q")) {
      try { return findStep(back?-1:1); }
      catch (err) { return toast(err.message,"error"); }
    }
    if (!current?.box.isConnected || (current.tab && current.tab.id !== S.active) ||
        (editor() && editor() !== current.field)) open();
    if (query && current?.box.isConnected) current.run(back?"prev":"next");
  }
  function escape(e) {
    if (!current?.box.isConnected || current.box.closest(".overlay") !== (top() || null)) return false;
    if (!current.box.contains(e.target) && current.field !== e.target && !e.target.closest(".xterm")) return false;
    close(); return true;
  }
  return {open,allTabs,step,escape,close,goToLine};
})();

// Capture before xterm translates shortcuts to control bytes. Preserve OS and IME shortcuts.
function shellKeys() { return localStorage.getItem("dvs-shell-keys") === "1"; }
function toggleShellKeys() {
  localStorage.setItem("dvs-shell-keys",shellKeys()?"0":"1");
  toast(shellKeys()?"Terminal Ctrl and Alt keys go to the shell":"Windows shortcuts enabled","ok");
}
document.addEventListener("keydown", e => {
  if (e.isComposing || e.defaultPrevented || e.altKey || e.metaKey) return;
  const key=e.key.toLowerCase(), ctrl=e.ctrlKey, shift=e.shiftKey;
  const modal=$$("#modal-root .overlay").at(-1), term=e.target.closest(".xterm");
  const input=e.target.closest("input,textarea,select,[contenteditable=true]") && !term;
  const tab=S.tabs.get(S.active);
  function handle(fn) { e.preventDefault(); e.stopImmediatePropagation(); fn(); }
  if (key==="escape" && SearchUI.escape(e)) return handle(()=>{});
  if (term && ctrl && !shift && shellKeys()) return;
  // vim, nano, tmux, htop: Ctrl and a letter and F3 belong to the program. Ctrl+C and Ctrl+V copy and paste as always, and every shortcut with Shift stays
  if (term && !shift && (ctrl ? /^[abd-uw-z]$/.test(key) : key==="f3" && !$(".search-box")) && programNeedsKeys(e)) return;
  if (ctrl && !shift && key==="g") return handle(SearchUI.goToLine);
  if (ctrl && !shift && key==="/") return handle(()=>helpCenter("keys"));
  if (input && ctrl && shift && key==="z") return handle(()=>document.execCommand("redo"));
  if (ctrl && !shift && (key==="f" || key==="h")) {
    if (modal && !modal.querySelector("textarea,.reader,article")) return;
    return handle(()=>SearchUI.open(key==="h"));
  }
  if (!ctrl && key==="f3") return handle(()=>SearchUI.step(shift));
  if (modal) {
    if (ctrl && key==="s" && !shift) {
      const copy=$("#search-copy",modal), code=$("#sc-code",modal), ed=$("#ed",modal);
      if (copy) return handle(()=>saveText(copy.value,"utf8-crlf","terminal-output.txt"));
      if (ed) return handle(()=>$(".mf .primary",modal)?.click());
      if (code) return handle(()=>$$(".mf button",modal).find(b=>b.textContent==="Save")?.click());
      if ($("#tw-in",modal)) return handle(()=>saveText($("#tw-out",modal).value || $("#tw-in",modal).value,$("#tw-save",modal).value,S.twName));
    }
    return;
  }
  if (ctrl && shift && key==="h") return handle(SearchUI.allTabs);
  if (ctrl && shift && key==="f") return handle(()=>SearchUI.open(false,tab));
  if (ctrl && (key==="tab" || key==="pageup" || key==="pagedown"))
    return handle(()=>cycleTab(key==="pageup" || (key==="tab" && shift)?-1:1));
  if (ctrl && !shift && key==="n") return handle(()=>editSession({}));
  if (ctrl && !shift && key==="t") return handle(()=>Omni.open());
  if (ctrl && !shift && key==="o") return handle(()=>$("#tw-file",textWorkbench("").el).click());
  if (ctrl && !shift && (key==="w" || key==="f4") && tab) return handle(()=>closeTab(tab.id));
  if (ctrl && !shift && key===",") return handle(()=>settingsDlg());
  if (input || e.target.closest("#xf-local,#xf-remote")) return; // keep native selection, undo, redo, copy, paste and text editing
  if (ctrl && !shift && /^[1-9]$/.test(key)) return handle(()=>{
    const id=key==="9"?S.order.at(-1):S.order[Number(key)-1];
    if (id) activate(id);
  });
  if (!tab) return;
  if (ctrl && !shift && key==="s") return handle(()=>saveOutput(tab.id));
  if (ctrl && !shift && key==="a") return handle(()=>tab.term.selectAll());
  if (term && ctrl && !shift && (key==="c" || key==="insert") && tab.term.hasSelection())
    return handle(()=>{ clipWrite(tab.term.getSelection()); tab.term.clearSelection(); });
  if (term && ((ctrl && !shift && key==="v") || (!ctrl && shift && key==="insert")))
    return handle(()=>pasteInto(tab));
  if (ctrl && !shift && key==="0") return handle(()=>adjustTypography("zoomReset"));
  if (ctrl && ["+","=","-"].includes(key)) return handle(()=>changeFont(key==="-"?-1:1));
},true);

/** Every shortcut, for the Help window (help.js). */
function shortcutGroups() {
  return {
    "Keys for every button and option": [
      ["Alt / F10","Show a key on every button, also in dialogs. Type it to press the button"],
      ["Alt+F / E / V / S / T / H","Open a menu. Then type the underlined letter"],
      ["Alt+W","Menu of tabs and views"],
      ["↑ / ↓ / Enter / Esc","Move in a menu / choose / close"],
      ["Shift+F10 / Menu key","Right-click menu of the terminal, session or panel"],
      ["F6 / Shift+F6","Next / previous part of the window"],
      ["Tab / Ctrl+Tab / Enter / Esc","In a dialog: next field / next page / main button / close"]
    ],
    "Find and replace": [
      ["Ctrl+F","Find in the current terminal or editor"],
      ["Ctrl+H","Replace in an editor or a copy of terminal output"],
      ["F3 / Shift+F3","Next / previous match"],
      ["Ctrl+Shift+H","Search all terminal tabs"],
      ["F4 / Shift+F4","Next / previous result"],
      ["Ctrl+G","Go to line"],["Ctrl+F2 / F2 / Shift+F2","Toggle / next / previous bookmark"],
      ["Ctrl+Shift+L","Filter lines of the output"],["Ctrl+Shift+K","Compare two tabs"],["Ctrl+Shift+Y","Text tools"],
      ["Ctrl+Shift+J","Screenshot of this terminal"],
      ["Ctrl+Shift+F10 / F11","Screenshots of all tabs / of the DVSynq window"]
    ],
    "Files and tabs": [
      ["Ctrl+N / Ctrl+T","New session / the box at the top"],
      ["Ctrl+O / Ctrl+S","Open text / save output or editor file"],
      ["Ctrl+Shift+S / Ctrl+P","Save output as (choose type and place) / print"],
      ["Ctrl+Shift+T","Reopen the closed tab"],
      ["Ctrl+W / Ctrl+F4","Close active session"],
      ["Ctrl+Shift+Space","Find an open terminal"],
      ["Ctrl+Tab / Ctrl+Shift+Tab","Next / previous tab"],
      ["Ctrl+PgUp / Ctrl+PgDn","Previous / next tab"],
      ["Ctrl+1 … 8 / Ctrl+9","Tab 1–8 / last tab"],
      ["Alt+1 … 9","Tab by its number"],["Ctrl+Shift+D","Duplicate the tab"],["Ctrl+Shift+F12","DevOps mode / Normal mode"],["Ctrl+Shift+G","All terminals in a grid, on and off"],
      ["Ctrl+Shift+B","Multi-tab: one command for several hosts"],["Ctrl+Shift+M","Mirror typing to the checked terminals"],["Ctrl+Shift+Z","Only terminals, on and off"],["Ctrl+Shift+0","Put all panels back in their place"],
      ["Ctrl+Shift+1 … 8","Sessions, Tunnels, Snippets, Kubernetes, Health, Memory, Documents, Transfer"],
      ["Ctrl+Shift+R","Reconnect"],["Ctrl+Shift+O / U","Change settings / check tunnels"],
      ["Ctrl+Shift+I / X","Import / export configuration"],["Ctrl+Shift+F9","Start / stop macro recording"]
    ],
    ...(aiOn() ? {"Brain (AI)": [
      ["Alt+A","Menu of Brain"],
      ["Ctrl+Shift+A","Open or close Brain"],["Ctrl+Shift+E","Explain the selected text"],["Enter / Ctrl+Enter","Main / second button: Send, Queue or Send now"],["Shift+Enter","New line"],
      ["Alt+Y / Alt+N","Approve / reject a command"],["↑ in an empty box","Edit your last message"],["Esc in an empty box","Stop the task"]
    ]} : {}),
    "Session list and file lists": [
      ["↑ / ↓ / ← / →","Move / close / open a folder"],["Enter","Connect, open or transfer"],["F2 / Del","Rename / delete"],["Alt+Enter","Settings of the session"],
      ["F5","Refresh"],["Ctrl+C, then Ctrl+V on the other side","Copy files between this PC and the server"],["Backspace / Alt+↑","Folder above"],["Ctrl+Shift+N","New folder in a file list"],["Letters","Go to the name"]
    ],
    "Editing and view": [
      ["Ctrl+A / Ctrl+C / Ctrl+V","Select all / copy / paste"],
      ["Ctrl+X / Ctrl+Z / Ctrl+Y","Cut / undo / redo in text fields"],
      ["Ctrl+Insert / Shift+Insert","Copy selection / paste in terminal"],
      ["Ctrl++ / Ctrl+− / Ctrl+0","Zoom in / out / restore font size"],
      ["Ctrl + mouse wheel","Text size"],["Ctrl+Shift+Q","Commands: DevOps commands filled in from the screen"],["Ctrl+Shift+9","Last output as a table or tree"],["Ctrl + click","On a pod, IP, service, file …: commands for it"],
      ["Ctrl+Alt+↑ / ↓","Previous / next command in the output"],["Ctrl+Alt+PgUp / PgDn","Previous / next error"],["Ctrl+Shift+P / Ctrl+,","The box at the top: host, command or action / settings"],["F11","Full screen"],["Ctrl+Shift+Home / End","Start / end of the terminal output"],
      ["F1 / Ctrl+/","Help / this list"],["Shift+F1","Explain the selected button or field"],["Ctrl+F1","Show or hide the toolbar"]
    ]
  };
}
