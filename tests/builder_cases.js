// Every task of the command builder with its defaults, with all options, with one option at a time, and with hostile text. Used by tests/test_v150.py.
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "../dvsynq/static");
const v = fs.readFileSync(path.join(dir, "devops.js"), "utf8"), b = fs.readFileSync(path.join(dir, "builder.js"), "utf8");
const src=v.match(/const SAFE_VALUE = .*;/)[0]+"\n"+v.match(/const shellQuote = .*;/)[0]+"\n"+b.slice(0,b.indexOf("// options that most people need"))+`
const out=[];for(const [g,ts] of BUILD)for(const t of ts){const ps=[...buildParts(t),...BUILD_THEN],own=buildParts(t).length;
 const one=(p,i,full)=>p.type==="check"?(full?i<own:!!p.on):p.type==="choice"?(p.def&&!full?p.def:p.need||full&&i<own?(Array.isArray(p.choices[0])?p.choices[0][0]:p.choices[0]):""):(p.def??(p.need||full&&i<own?(p.eg.split(", ")[0]||"x"):""));
 out.push({g,t:t[0],min:buildCommand(t,ps.map((p,i)=>one(p,i,false))),full:buildCommand(t,ps.map((p,i)=>one(p,i,true))),
  evil:buildCommand(t,ps.map((p,i)=>p.type==="field"&&!p.raw?"a'; touch /tmp/PWNED_$(id) \\n#":one(p,i,true))),empty:buildCommand(t,[]),
  
  each:ps.flatMap((p,i)=>i>=own?[]:(p.type==="choice"?p.choices.map(c=>Array.isArray(c)?c[0]:c):p.type==="check"?[true]:p.def===undefined?[(p.eg.split(", ")[0]||"x").split(": ")[0]]:[]).map(c=>[p.label,buildCommand(t,ps.map((x,j)=>j===i?c:one(x,j,false)))]))});}
console.log(JSON.stringify(out));`;
eval(src);
