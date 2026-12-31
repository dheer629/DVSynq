/* Line icons in two tones, drawn for DVSynq. The colour comes from the theme (--i-clay, --i-blue ...), so they can be read on light and dark.
   ICONS: name: [what the picker says, tone, drawing in a 24 x 24 box; class "f" gets a light fill] */
"use strict";

const ICONS = {
  server: ["Server", "ink", '<rect class="f" x="3.5" y="4" width="17" height="6.6" rx="1.7"/><rect x="3.5" y="13.4" width="17" height="6.6" rx="1.7"/><path d="M7.2 7.3h.01M10.4 7.3h.01M7.2 16.7h.01M10.4 16.7h.01"/>'],
  database: ["Database", "blue", '<path d="M4.5 6.2v11.6c0 1.6 3.4 2.9 7.5 2.9s7.5-1.3 7.5-2.9V6.2M4.5 12c0 1.6 3.4 2.9 7.5 2.9s7.5-1.3 7.5-2.9"/><ellipse class="f" cx="12" cy="6.2" rx="7.5" ry="2.9"/>'],
  cluster: ["Cluster", "violet", '<path class="f" d="M12 2.8l3.9 2.2v4.5L12 11.7 8.1 9.5V5z"/><path d="M7.6 12.3l3.9 2.2V19l-3.9 2.2L3.7 19v-4.5zM16.4 12.3l3.9 2.2V19l-3.9 2.2-3.9-2.2v-4.5"/>'],
  globe: ["Website", "clay", '<circle cx="12" cy="12" r="8.8"/><path class="f" d="M12 3.2c2.6 2.4 3.9 5.3 3.9 8.8s-1.3 6.4-3.9 8.8c-2.6-2.4-3.9-5.3-3.9-8.8S9.4 5.6 12 3.200z"/><path d="M3.2 12h17.6"/>'],
  gateway: ["Gateway", "teal", '<path class="f" d="M6 20.300V10a6 6 0 0 1 12 0v10.300z"/><path d="M3.3 20.300h17.400M12 20.300v-6.500M9.4 11.400L12 8.800l2.6 2.6"/>'],
  hammer: ["Build", "amber", '<g transform="rotate(42 12 12)"><path d="M10.3 9v11a1.7 1.7 0 0 0 3.4 0V9"/><path class="f" d="M6.3 3.600h9.200a3 3 0 0 1 3 3V9H6.300a1 1 0 0 1-1-1V4.600a1 1 0 0 1 1-1z"/></g>'],
  chart: ["Monitoring", "green", '<rect class="f" x="9.4" y="3.8" width="5.2" height="16.4" rx="1.3"/><rect x="3.6" y="11.2" width="5.8" height="9" rx="1.3"/><rect x="14.6" y="8" width="5.8" height="12.2" rx="1.3"/>'],
  archive: ["Storage", "clay", '<rect class="f" x="3.3" y="4" width="17.4" height="5" rx="1.4"/><path d="M5 9v9.400a1.7 1.7 0 0 0 1.7 1.700h10.600a1.7 1.7 0 0 0 1.7-1.700V9M9.8 13h4.4"/>'],
  mail: ["Messages", "rose", '<rect x="3.3" y="5" width="17.4" height="14" rx="1.8"/><path class="f" d="M4 5.600h16L12 13z"/>'],
  terminal: ["Terminal", "teal", '<rect class="f" x="3.3" y="4.3" width="17.4" height="15.4" rx="2.2"/><path d="M7.3 9.200l3 2.8-3 2.800M12.6 15h4.2"/>'],
  monitor: ["Desktop", "blue", '<rect class="f" x="3" y="4" width="18" height="12.3" rx="1.8"/><path d="M12 16.300v3.900M8.6 20.200h6.8"/>'],
  plug: ["Serial port", "amber", '<path class="f" d="M6.8 8.200h10.400v3.600a5.2 5.2 0 0 1-10.4 0z"/><path d="M9.5 8.200V3.800M14.5 8.200V3.800M12 17v4"/>'],
  antenna: ["Network device", "teal", '<circle class="f" cx="12" cy="9" r="2.3"/><path d="M12 11.300V21M8.9 21h6.200M8.1 13a5.5 5.5 0 0 1 0-8M15.9 5a5.5 5.5 0 0 1 0 8M5.4 15.500a9.2 9.2 0 0 1 0-13M18.6 2.500a9.2 9.2 0 0 1 0 13"/>'],
  folder: ["Folder", "amber", '<path class="f" d="M3.3 7.400a2 2 0 0 1 2-2h4l2.3 2.500h7.100a2 2 0 0 1 2 2v7.300a2 2 0 0 1-2 2H5.300a2 2 0 0 1-2-2z"/>'],
  layers: ["Everything", "clay", '<path class="f" d="M12 3.300l8.7 4.500L12 12.3 3.3 7.800z"/><path d="M3.3 12.100l8.7 4.5 8.7-4.500M3.3 16.300l8.7 4.5 8.7-4.5"/>'],
  site: ["Site", "violet", '<path class="f" d="M12 21.200c-4.3-4-6.7-7.4-6.7-10.900a6.7 6.7 0 0 1 13.4 0c0 3.5-2.4 6.9-6.7 10.900z"/><circle cx="12" cy="10.2" r="2.5"/>'],
  production: ["Production", "rose", '<path class="f" d="M12 3l7.6 2.800v5.500c0 4.7-3 8-7.6 9.9-4.6-1.9-7.6-5.2-7.6-9.900V5.800z"/><path d="M12 8.300v4.200M12 15.700h.01"/>'],
  shield: ["Security", "green", '<path class="f" d="M12 3l7.6 2.800v5.500c0 4.7-3 8-7.6 9.9-4.6-1.9-7.6-5.2-7.6-9.900V5.800z"/><path d="M8.8 11.900l2.3 2.3 4.2-4.4"/>'],
  flask: ["Test", "violet", '<path class="f" d="M7.7 14h8.600l2.5 4.200a1.6 1.6 0 0 1-1.4 2.400H6.600a1.6 1.6 0 0 1-1.4-2.400z"/><path d="M9.3 3.400h5.400M10.2 3.400v6.300L7.7 14M13.8 3.400v6.300l2.5 4.3"/>'],
  cloud: ["Cloud", "blue", '<path class="f" d="M7 18.800a4.4 4.4 0 0 1-.5-8.8 5.8 5.8 0 0 1 11.2 1.2 3.8 3.8 0 0 1-.4 7.600z"/>'],
  people: ["Team", "green", '<circle cx="9" cy="8" r="3.3"/><path class="f" d="M2.9 19.500c.3-3.6 2.7-5.8 6.1-5.800s5.8 2.2 6.1 5.800z"/><circle cx="17" cy="8.9" r="2.4"/><path d="M17.4 13.700c2.2.3 3.6 2 3.8 4.8"/>'],
  leaf: ["Leaf", "green", '<path class="f" d="M5.4 18.400C4 10 9.8 4.3 20 3.900c.5 9.6-5 15.8-14.6 14.500z"/><path d="M3.7 20.800C6.2 15 9.8 11.6 14.3 9.5"/>'],
  key: ["Key", "amber", '<circle class="f" cx="8" cy="15.6" r="4.5"/><path d="M11.3 12.300l8.5-8.600M16 7.500l2.9 2.900M13.3 10.300l1.9 1.9"/>'],
  star: ["Favourite", "amber", '<path class="f" d="M12 3.400l2.6 5.5 6 .8-4.4 4.2 1.1 6L12 17l-5.3 2.9 1.1-6-4.4-4.2 6-.8z"/>'],
  atom: ["Core system", "rose", '<circle class="f" cx="12" cy="12" r="2"/><ellipse cx="12" cy="12" rx="9.3" ry="3.9" transform="rotate(38 12 12)"/><ellipse cx="12" cy="12" rx="9.3" ry="3.9" transform="rotate(-38 12 12)"/>'],
  bank: ["Finance", "ink", '<path class="f" d="M12 3.300L20.7 8H3.300z"/><path d="M5.7 11v6M9.9 11v6M14.1 11v6M18.3 11v6M3.3 20.300h17.4"/>'],
  rocket: ["Release", "clay", '<path class="f" d="M12 2.800c3.9 2.7 5.2 6.6 4.7 11.400H7.300C6.8 9.4 8.1 5.5 12 2.800z"/><circle cx="12" cy="9" r="1.7"/><path d="M7.3 11.800l-2.6 3.500v3l3.3-2M16.7 11.800l2.6 3.500v3l-3.3-2M10.4 17.400L12 21.200l1.6-3.8"/>'],
  tasks: ["Checks", "clay", '<path d="M3.7 6.900l1.9 1.9 3.3-3.900M3.7 16.100l1.9 1.9 3.3-3.900M12.3 7.300h8M12.3 16.500h8"/>'],
};
/* Only for the window itself, not in the picker */
const UI_ICONS = {
  flow: ["", "teal", '<path d="M4 8.600h15M15.3 4.900L19 8.600l-3.7 3.700M20 15.600H5M8.7 11.900L5 15.600l3.7 3.7"/>'],
  bolt: ["", "amber", '<path class="f" d="M13.6 2.900L5.3 13.500h5.300l-.9 7.6 8.9-11.200h-5.700z"/>'],
  spark: ["", "violet", '<path class="f" d="M11 3.700c.9 4.7 2.7 6.5 7.4 7.4-4.7.9-6.5 2.7-7.4 7.4-.9-4.7-2.7-6.5-7.4-7.4 4.7-.9 6.5-2.7 7.4-7.400z"/><path d="M18.7 15.800v4.600M16.4 18.100H21"/>'],
  box: ["", "clay", '<rect class="f" x="3.3" y="8" width="17.4" height="12" rx="1.9"/><path d="M8.8 8V5.700a1.7 1.7 0 0 1 1.7-1.700h3a1.7 1.7 0 0 1 1.7 1.700V8M3.3 13.500h17.400M12 12v3"/>'],
  pulse: ["", "rose", '<path class="f" d="M12 20.300C6.4 16.4 3.3 13 3.3 9.200a4.6 4.6 0 0 1 8.7-2 4.6 4.6 0 0 1 8.7 2c0 3.8-3.1 7.2-8.7 11.100z"/><path d="M6.9 11.700h2.500l1.5-2.5 2.2 4.7 1.3-2.200h2.7"/>'],
  book: ["", "blue", '<path class="f" d="M12 6.200C9.8 4.7 7 4.1 3.3 4.300v13.900c3.7-.2 6.5.4 8.7 1.9 2.2-1.5 5-2.1 8.7-1.900V4.300C17 4.1 14.2 4.7 12 6.200z"/><path d="M12 6.200v13.9"/>'],
  sheet: ["", "clay", '<rect class="f" x="4.8" y="4.7" width="14.4" height="16" rx="1.9"/><path d="M9 3.200h6v3H9zM8.5 11h7M8.5 15h4.5"/>'],
  look: ["", "ink", '<circle class="f" cx="10.6" cy="10.6" r="6.8"/><path d="M15.6 15.600l5.1 5.1"/>'],
  panes: ["", "violet", '<rect class="f" x="3.6" y="6.3" width="8.8" height="13.7" rx="1.9"/><path d="M12.4 17.300h6.300a1.9 1.9 0 0 0 1.9-1.900V5.500a1.9 1.9 0 0 0-1.9-1.900h-6a1.9 1.9 0 0 0-1.9 1.900v.8"/>'],
  file: ["", "ink", '<path class="f" d="M6 3.500h7.500L18.5 8.500v10.300a1.7 1.7 0 0 1-1.7 1.700H7.200a1.7 1.7 0 0 1-1.7-1.700V4z"/><path d="M13.3 3.700v5h5"/>'],
  drive: ["", "ink", '<rect class="f" x="3.3" y="7" width="17.4" height="10" rx="2"/><path d="M16.8 12h.01M6.7 12h5"/>'],
  chevron: ["", "mute", '<path d="M9 5.500l6.5 6.500L9 18.5"/>'],
  pin: ["", "mute", '<path d="M9 3.700h6l-.8 5.9 3.1 3.200H6.700l3.1-3.200zM12 12.800v7.7"/>'],
};
function icon(name, colour) {
  const d = (Object.hasOwn(ICONS, name) && ICONS[name]) || (Object.hasOwn(UI_ICONS, name) && UI_ICONS[name]) || ICONS.server;
  return `<svg class="ic t-${d[1]}" viewBox="0 0 24 24" aria-hidden="true"${/^#[0-9a-f]{3,8}$/i.test(colour || "") ? ` style="--ic:${colour}"` : ""}>${d[2]}</svg>`;
}

/* The icon nobody chose: from the kind of the session, else from words in its name */
const ICON_WORDS = [
  [/\b(db|sql|psql|postgres\w*|mysql|maria\w*|mongo\w*|redis|oracle|cassandra|elastic\w*|data\w*)\d*\b/, "database"],
  [/\b(k8s|k3s|rke2?|kube\w*|cluster|master|worker|node|director|eks|aks|gke|openshift)\d*\b/, "cluster"],
  [/\b(gw|gate\w*|bastion|jump\w*|vpn|proxy|fw|firewall)\d*\b/, "gateway"],
  [/\b(web|www|nginx|apache|http\w*|front\w*|portal|site|lb|haproxy)\d*\b/, "globe"],
  [/\b(ci|cd|build\w*|jenkins|runner|git\w*|deploy\w*)\d*\b/, "hammer"],
  [/\b(mon\w*|grafana|prom\w*|metrics?|log\w*|splunk|kibana|zabbix|nagios)\d*\b/, "chart"],
  [/\b(nas|storage|backup\w*|s3|minio|files?|nfs|archive)\d*\b/, "archive"],
  [/\b(mail\w*|smtp|imap|kafka|mq|rabbit\w*|queue)\d*\b/, "mail"],
  [/\b(sw|switch|router|rtr|ap|wifi)\d*\b/, "antenna"],
  [/\b(vault|iam|sso|auth\w*|ldap|keycloak|security)\d*\b/, "shield"],
  [/\b(aws|azure|gcp|cloud|ec2)\d*\b/, "cloud"],
];
const words = s => String(s || "").toLowerCase().replace(/[_./-]+/g, " ");
const wordIcons = new Map();          // name -> icon: the tree is drawn often, the names stay
const byWord = s => {
  let i = wordIcons.get(s);
  if (i === undefined) { const w = words(s); if (wordIcons.size > 20000) wordIcons.clear(); wordIcons.set(s, i = ICON_WORDS.find(([rx]) => rx.test(w))?.[1] || ""); }
  return i;
};
const autoIcon = s => ({ serial: "plug", telnet: "antenna", raw: "antenna", local: "terminal", rdp: "monitor", vnc: "monitor" }[s.protocol] || byWord(s.name) || "server");
const sessionIcon = s => icon(Object.hasOwn(ICONS, s.icon || "") ? s.icon : autoIcon(s), s.color);
const autoFolderIcon = path => { const n = words(path.split("/").pop()); return /\b(prod\w*|live)\b/.test(n) ? "production" : /\b(test\w*|lab|dev\w*|stag\w*|qa|uat|sandbox)\b/.test(n) ? "flask" : /\b(team|users?|people)\b/.test(n) ? "people" : byWord(n) || "folder"; };
const folderIcon = path => { const c = (S.settings?.folder_icons || {})[path]; return icon(Object.hasOwn(ICONS, c || "") ? c : autoFolderIcon(path)); };

/** Choose the icon of a session or a folder. "Automatic" goes back to the one DVSynq finds. */
function iconDlg(what, name, now, auto, save) {
  const card = (k, label) => `<button class="icc${k === now ? " sel" : ""}" data-i="${k}" aria-pressed="${k === now}">${icon(k || auto)}<span>${esc(label)}</span></button>`;
  const m = modal(`Icon of ${esc(name)}`, `<div class="ic-grid">${card("", "Automatic")}${Object.entries(ICONS).map(([k, v]) => card(k, v[0])).join("")}</div>
    <p class="muted small">Automatic goes by the ${what === "folder" ? "name of the folder" : "protocol and the name of the session"}.${what === "folder" ? "" : " A session with a tab colour shows its icon in that colour."}</p>`, [], { cls: "ic-win" });
  $$("[data-i]", m.el).forEach(b => b.onclick = guard(async () => { await save(b.dataset.i); m.close(); }));
  setTimeout(() => $(".icc.sel", m.el)?.focus(), 0);
}
const sessionIconDlg = s => iconDlg("session", s.name, Object.hasOwn(ICONS, s.icon || "") ? s.icon : "", autoIcon(s), i => post("/api/sessions", { ...s, icon: i }));
const folderIconDlg = f => iconDlg("folder", f, (S.settings.folder_icons || {})[f] || "", autoFolderIcon(f), async i => { S.settings = await post("/api/settings", { folder_icons: { [f]: i } }); renderSessions(); });
const pinSession = s => (pouring = s.pinned ? "" : s.id, post("/api/sessions", { ...s, pinned: !s.pinned })).catch(e => toast(e.message, "error"));
