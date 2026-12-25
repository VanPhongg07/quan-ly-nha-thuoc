import fs from "node:fs";
import path from "node:path";

const root = "C:/Users/LENOVO/quan-ly-nha-thuoc";
const bannersDir = path.join(root, "src/frontend/public/banners");
const outFile = path.join(bannersDir, "banners.json");
const exts = new Set([".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif"]);

const files = fs
.readdirSync(bannersDir, { withFileTypes: true })
.filter((d) => d.isFile() && exts.has(path.extname(d.name).toLowerCase()))
.map((d) => d.name)
.sort();

const payload = files.map((name, idx) => ({
src: `/public/banners/${name}`,
alt: `Banner ${idx + 1}`,
href: "#",
}));

fs.writeFileSync(outFile, JSON.stringify(payload, null, 2), "utf8");
console.log(`Da ghi ${payload.length} banner vao ${outFile}`);
