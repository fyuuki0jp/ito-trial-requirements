import { readFileSync } from "node:fs";
const [head, ...rows] = readFileSync(process.argv[2], "utf8").trimEnd().split("\n").map((l) => l.split(","));
const out = rows.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] !== "" && !Number.isNaN(Number(r[i])) ? Number(r[i]) : r[i]])));
console.log(JSON.stringify(out, null, 2));
