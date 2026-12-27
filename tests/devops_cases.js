// Calls functions of the window with test data. stdin: [[function, args…], …]; stdout: the results. Used by tests/test_v152.py.
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "../dvsynq/static");
const v = fs.readFileSync(path.join(dir, "devops.js"), "utf8"), b = fs.readFileSync(path.join(dir, "builder.js"), "utf8"), part = (s, a, z) => s.slice(s.indexOf(a), s.indexOf(z));
eval(part(v, "const PROMPT", "function cursorLine") + part(v, "const HASH", "function harvest") + part(v, "function kubeOf", "// ---- typing") + part(v, "const shellQuote", "function deckFill") + part(v, "/** All tables in", "function outputView") + part(v, "const ERROR_LINE", "function jump") + part(b, "const F = ", "// options that most people") + `
const api = { parseTables: t => parseTables(t).map(x => ({ title: x.title || "", head: x.head, rows: x.rows })), sortValue, kubeOf: l => { const k = kubeOf(l); return [k.ctx, k.ns, k.kube]; }, isError: s => ERROR_LINE.test(s),
  names: s => TOKENS.flatMap(([k, rx]) => [...s.matchAll(rx)].map(m => [k, m[0]])), kinds: s => [...s.matchAll(KIND_NAME)].map(m => [KIND_OF[m[1].slice(0, 2)], m[2]]), find: q => buildFind(q).map(i => BUILD.flatMap(g => g[1])[i][0]) };
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0, "utf8")).map(([f, ...a]) => api[f](...a))));`);
