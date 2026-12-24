"use strict";
// One presentation layer for every terminal. Never write formatted output back to a shell.
const readingFonts = ["Segoe UI","Aptos","Calibri","Arial","Verdana","Tahoma","Trebuchet MS","Georgia","Times New Roman"];
const fixedFonts = ["Cascadia Mono","Consolas","Lucida Console","Courier New","DejaVu Sans Mono"];
const fontChoices = ["Sans serif", ...readingFonts, ...fixedFonts];
const typeDefaults = {size:0, family:"", bold:false, italic:false, underline:false, strike:false,
  spacing:0, height:1, scheme:"", foreground:"", background:""};
let terminalStyle = {...typeDefaults};
const trackingSteps = [-2,-1,0,1,2,3,4];
const checkedSize = n => Math.max(8, Math.min(56, Math.round(n)));
function restoreTypography(saved) {
  if (!saved || typeof saved !== "object") return;
  const f = {...typeDefaults};
  if (fontChoices.includes(saved.family)) f.family = saved.family;
  if (Number.isFinite(saved.size) && saved.size) f.size = checkedSize(saved.size);
  for (const k of ["bold","italic","underline","strike"]) f[k] = saved[k] === true;
  if ([1,1.15,1.25,1.5,1.75,2].includes(saved.height)) f.height = saved.height;
  if (trackingSteps.includes(saved.spacing)) f.spacing = saved.spacing;
  for (const k of ["foreground","background"]) if (/^#[a-f0-9]{6}$/i.test(saved[k])) f[k] = saved[k];
  if (Object.hasOwn(THEMES,saved.scheme)) f.scheme = saved.scheme;
  terminalStyle = f;
}
function fontStack(family, fallback) {
  if (!family) return fallback;
  if (fixedFonts.includes(family)) return '"' + family + '", ' + fallback + ', monospace';
  const sans = '"Segoe UI", Arial, sans-serif';
  return family === "Sans serif" ? sans : '"' + family + '", ' +
    (["Georgia","Times New Roman"].includes(family) ? "serif" : sans);
}
// xterm adjusts low-contrast glyphs. Keep Page view readable for the same colour pair.
function pageInk(fg,bg) {
  if (![fg,bg].every(c=>/^#[0-9a-f]{6}$/i.test(c))) return fg;
  const luminance = hex => hex.slice(1).match(/../g).reduce((sum,pair,i) => {
    const v = parseInt(pair,16)/255;
    return sum + [0.2126,0.7152,0.0722][i] * (v<=0.04045 ? v/12.92 : ((v+0.055)/1.055)**2.4);
  },0);
  const a = luminance(fg), b = luminance(bg);
  if ((Math.max(a,b)+0.05)/(Math.min(a,b)+0.05) >= 4.5) return fg;
  return b > 0.179 ? "#000000" : "#ffffff";
}
function applyTypography(t) {
  const f = terminalStyle, o = t.term.options, v = t.info.view || {};
  o.fontSize = f.size || +v.font_size || S.settings.font_size;
  o.fontFamily = fontStack(f.family, v.font_family || S.settings.font_family);
  o.fontWeight = f.bold ? "bold" : "normal";
  o.lineHeight = f.height;
  o.letterSpacing = Math.max(-Math.floor(o.fontSize/8), f.spacing);
  t.wrap.classList.toggle("term-italic", f.italic);
  t.wrap.classList.toggle("term-under", f.underline);
  t.wrap.classList.toggle("term-strike", f.strike);
  const base = forcedMQ?.matches ? termTheme() : THEMES[f.scheme] || THEMES[v.term_theme] || termTheme();
  const theme = {...base};
  if (!forcedMQ?.matches) {
    if (f.foreground) theme.foreground = f.foreground;
    if (f.background) theme.background = f.background;
  }
  o.minimumContrastRatio = f.foreground || f.background ? 7 : 1;
  o.theme = theme;
  t.wrap.style.setProperty("--tbg", theme.background || "");
  t.term.refresh(0, t.term.rows - 1);
}
function syncTypography() {
  const t = S.tabs.get(S.active), f = terminalStyle;
  $("#typebar").hidden = !t;
  if (!t) return;
  for (const bar of $$(".typebar[data-ready]")) {
    const page = bar.id !== "typebar", size = t.term.options.fontSize;
    const field = $('[data-type="size"]',bar);
    if (field !== document.activeElement) field.value = size;
    $('[data-type="plus"]',bar).title = "Zoom in (Ctrl +) · " + size + " px";
    for (const select of $$("select",bar)) {
      const value = String(f[select.dataset.type]);
      if (select.value !== value) select.value = value;
    }
    for (const b of $$("button",bar)) {
      const key = b.dataset.type;
      if (typeof f[key] === "boolean") b.setAttribute("aria-pressed", f[key]);
      if (key === "minus" || key === "plus") b.disabled = key === "minus" ? size <= 8 : size >= 56;
    }
    const whitePaper = page && !f.foreground && !f.background && !f.scheme && !forcedMQ?.matches;
    const fg = whitePaper ? "#151d2b" : t.term.options.theme.foreground;
    const bg = whitePaper ? "#ffffff" : t.term.options.theme.background;
    for (const el of $$('input[type="color"]',bar)) {
      const color = el.dataset.type === "foreground" ? fg : bg;
      if (/^#[a-f0-9]{6}$/i.test(color) && color !== el.value) el.value = color;
    }
    if (page) {
      const paper = $("article",bar.closest(".reader"));
      Object.assign(paper.style,{fontFamily:fontStack(f.family,'"Segoe UI", Arial, sans-serif'),fontSize:size+"px",
        fontWeight:f.bold?"bold":"normal",fontStyle:f.italic?"italic":"normal",letterSpacing:t.term.options.letterSpacing+"px",
        lineHeight:f.height, color:pageInk(fg,bg),backgroundColor:bg,
        textDecoration:[f.underline?"underline":"",f.strike?"line-through":""].join(" ").trim() || "none"});
    }
  }
}
let typeFrame;
function adjustTypography(key, value) {
  const t = S.tabs.get(S.active);
  if (!t) return;
  if (key === "read") return pageView(t);
  const f = terminalStyle;
  if (key === "reset") terminalStyle = {...typeDefaults};
  else if (key === "zoomReset") f.size = 0;
  else if (key === "scheme" || key === "colors") {
    f.scheme = value || "";
    f.foreground = f.background = "";
  }
  else if (key === "size") f.size = checkedSize(value);
  else if (key === "plus" || key === "minus") f.size = checkedSize(t.term.options.fontSize + (key === "plus" ? 1 : -1));
  else if (typeof f[key] === "boolean") f[key] = !f[key];
  else if (Object.hasOwn(f,key)) f[key] = value;
  else return;
  S.tabs.forEach(applyTypography);
  syncTypography();
  cancelAnimationFrame(typeFrame);
  typeFrame = requestAnimationFrame(() => S.tabs.forEach(fitTab));
}
function mountFormatBar(bar, page=false) {
  const options = a => a.map(v=>`<option>${v}</option>`).join("");
  const button = (key,label,icon) => `<button type="button" data-type="${key}" title="${label}" aria-label="${label}">${icon}</button>`;
  bar.innerHTML = `<div class="type-main">
    <span class="zoom-set" title="All tabs · Zoom out / size (px) / zoom in">${button("minus","Zoom out (Ctrl −)","−")}
    <input data-type="size" type="number" min="8" max="56" aria-label="Font size in pixels" title="Font size in pixels (8–56)">
    ${button("plus","Zoom in (Ctrl +)","+")}</span>
    <select data-type="family" aria-label="Font family" title="All tabs · Use fixed width for terminal tables">
      <option value="">${page ? "Page default" : "Session font"}</option>
      <optgroup label="Sans serif">${options(fontChoices.slice(0,8))}</optgroup>
      <optgroup label="Serif">${options(readingFonts.slice(-2))}</optgroup>
      <optgroup label="Fixed width">${options(fixedFonts)}</optgroup></select>
    ${button("bold","Bold","<b>B</b>")}${button("italic","Italic","<i>I</i>")}${button("underline","Underline","<u>U</u>")}
    ${button("strike","Strikethrough","<s>S</s>")}
    ${button("more","Spacing, colours and defaults","Format ▾")}
    ${button("reset","Restore session settings on all tabs","Reset")}
    ${page ? button("copy","Copy text","Copy text") : button("read","Read a snapshot of selected text or recent output","Page view") + `<button type="button" data-type="shot" title="Screenshots: this terminal, all tabs or the window (Ctrl+Shift+J)" aria-label="Screenshots" aria-haspopup="menu">📷 ▾</button><button type="button" data-type="textout" title="Export terminal output: this terminal or all tabs, to files, a log file or the clipboard" aria-label="Export terminal output">⇩</button>`}
    <span class="type-scope">All tabs</span></div>
    <div class="type-extra" hidden>
      <label>Line spacing <select data-type="height">${[1,1.15,1.25,1.5,1.75,2].map(n=>`<option value="${n}">${n}×</option>`).join("")}</select></label>
      <label>Tracking <select data-type="spacing">${trackingSteps.map(n=>`<option value="${n}">${n} px</option>`).join("")}</select></label>
      <select aria-label="Terminal colours" data-type="scheme" title="Choose a coordinated colour scheme">
        <option value="">Session colours</option>
        ${Object.keys(THEMES).map(k=>`<option value="${esc(k)}">${esc(TERM_SCHEMES[k] || k)}</option>`).join("")}</select>
      <label>Text <input type="color" data-type="foreground" title="Default text colour · ANSI colours are preserved"></label>
      <label>Background <input type="color" data-type="background" title="Terminal and page background"></label>
      ${button("colors","Restore theme colours","Auto colours")}
      ${button("save","Remember these overrides after restarting","Save default")}</div>`;
  bar.dataset.ready = "true";
  const more = $('[data-type="more"]',bar), extra = $(".type-extra",bar);
  more.setAttribute("aria-expanded","false");
  for (const b of $$("button",bar)) b.onclick = guard(async e => {
    const key = b.dataset.type;
    if (key === "shot") return shotMenu(e);
    if (key === "textout") return exportTerminals();
    if (key === "more") {
      extra.hidden = !extra.hidden;
      more.setAttribute("aria-expanded",!extra.hidden);
      requestAnimationFrame(()=>S.tabs.forEach(fitTab));
    } else if (key === "copy") await clipWrite($("article",bar.closest(".reader")).textContent);
    else if (key === "save") {
      await post("/api/settings",{terminal_format:{...terminalStyle}});
      toast("Formatting saved for future launches.");
    } else {
      adjustTypography(key);
      if (!page && key !== "read") S.tabs.get(S.active)?.term.focus();
    }
  });
  for (const s of $$("select",bar)) s.onchange = () => {
    adjustTypography(s.dataset.type, ["family","scheme"].includes(s.dataset.type) ? s.value : Number(s.value));
    if (!page) S.tabs.get(S.active)?.term.focus();
  };
  for (const c of $$('input[type="color"]',bar)) c.oninput = () => adjustTypography(c.dataset.type,c.value);
  const size = $('[data-type="size"]',bar);
  size.onchange = () => {
    if (size.value) adjustTypography("size",Number(size.value));
    size.value = S.tabs.get(S.active)?.term.options.fontSize || "";
  };
  size.onkeydown = e => {
    if (e.key === "Enter") { e.preventDefault(); size.blur(); if (!page) S.tabs.get(S.active)?.term.focus(); }
  };
}
function pageView(t) {
  const buf = t.term.buffer.active, selection = t.term.getSelection();
  const start = Math.max(0, buf.length - 5000);
  let text = selection;
  if (!text) {
    for (let i = start; i < buf.length; i++) {
      const row = buf.getLine(i);
      if (row) text += (i > start && !row.isWrapped ? "\n" : "") + row.translateToString(true);
    }
  }
  const m = modal("Page view · " + esc(t.info.title),
    '<div class="typebar" role="group" aria-label="Document formatting for all tabs"></div>' +
    '<div class="sheet"><small></small><article tabindex="0"></article></div>', [], {wide:true, cls:"reader", onclose:()=>t.term.focus()});
  $("article",m.el).textContent = text.trimEnd();
  $("small",m.el).textContent = selection ? "Selected text · snapshot" : "Terminal snapshot · last " + (buf.length - start) + " rows";
  mountFormatBar($(".typebar",m.el),true);
  syncTypography();
}

// Local fallback for WebView2 installations without a spell service. Keep technical tokens intact.
document.addEventListener("DOMContentLoaded", () => {
  mountFormatBar($("#typebar"));
  $("#terms").addEventListener("wheel", e => {
    if (!e.ctrlKey || !e.deltaY || !S.tabs.has(S.active)) return;
    e.preventDefault();
    e.stopPropagation();
    adjustTypography(e.deltaY < 0 ? "plus" : "minus");
  }, {capture:true, passive:false});
  const input = $("#agent-input"), strip = $("#spelling");
  let dictionary, timer, generation = 0;
  const preferred = {teh:"the",recieve:"receive",seperate:"separate",comand:"command",commnad:"command",
    kubernets:"kubernetes",kubernates:"kubernetes",conection:"connection",trobleshoot:"troubleshoot",
    enviroment:"environment",plese:"please",pleae:"please",speling:"spelling",chek:"check",helo:"hello",
    sugestions:"suggestions",corection:"correction",wroking:"working",availble:"available",configration:"configuration"};
  const ignore = new Set("kubectl kubernetes ssh sftp scp devops yaml json kube nginx helm linux windows telnet dvsynq dsyncgpt pods cli sudo api logs grep namespace namespaces kubeconfig stdin stdout stderr".split(" "));
  function suggest(word, words) {
    if (preferred[word]) return preferred[word];
    if (words.has(word) || ignore.has(word) || word.length < 4) return;
    let best, rank = Infinity;
    function consider(w) {
      if (words.get(w) < rank) { best = w; rank = words.get(w); }
    }
    for (let i=0; i<=word.length; i++) {
      const a=word.slice(0,i), b=word.slice(i);
      if (b.length>1) consider(a+b[1]+b[0]+b.slice(2));
      if (b) consider(a+b.slice(1));
      for (const c of "abcdefghijklmnopqrstuvwxyz") {
        consider(a+c+b);
        if (b) consider(a+c+b.slice(1));
      }
    }
    return best;
  }
  function clear() { generation++; clearTimeout(timer); strip.replaceChildren(); strip.hidden=true; }
  async function scan() {
    const version=generation, raw=input.value;
    if (!raw.trim() || raw.length>6000) return;
    dictionary ||= fetch("/static/vendor/english.txt").then(r=>{if(!r.ok) throw Error(); return r.text();})
      .then(s=>new Map(s.trim().split(/\s+/).map((w,i)=>[w,i]))).catch(()=>new Map());
    const words=await dictionary;
    if (version!==generation || input.value!==raw) return;
    const masked=raw.replace(/\x60[^\x60]*\x60|https?:\/\/\S+|^(?:\s*[$#>]|(?:kubectl|ssh|sudo|git|curl|helm|ls|cd|docker)\s).*$/gmi,m=>" ".repeat(m.length));
    let count=0;
    for (const match of masked.matchAll(/(?:^|[\s("])([A-Za-z]{3,18})(?=$|[\s,!?;:)"]|\.(?:\s|$))/g)) {
      const token=match[1], pos=match.index+match[0].length-token.length;
      if (/[A-Z]/.test(token.slice(1)) || ++count>100) continue;
      let fix=suggest(token.toLowerCase(), words);
      if (!fix) continue;
      if (/^[A-Z]/.test(token)) fix=fix[0].toUpperCase()+fix.slice(1);
      const b=document.createElement("button");
      b.type="button"; b.className="btn small"; b.textContent=token+" → "+fix;
      b.onclick=()=>{
        if (input.value!==raw) return clear();
        input.setRangeText(fix,pos,pos+token.length,"preserve");
        input.focus(); input.dispatchEvent(new Event("input",{bubbles:true}));
      };
      strip.append(b); strip.hidden=false;
      if (strip.childElementCount===3) break;
    }
  }
  function schedule() { clear(); timer=setTimeout(scan,300); }
  input.addEventListener("input",schedule);
  input.addEventListener("focus",()=>{if(strip.hidden) schedule();});
  $("#agent-form").addEventListener("submit",clear);
});
