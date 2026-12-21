const TABLES = "../reports/tables/";
const fmt = d3.format(",.0f");
const tip = d3.select("#tip");

async function load(name) {
  const text = await d3.text(`${TABLES}${name}.csv`);
  const lines = text.split("\n");
  const rows = d3.csvParse(lines.filter(l => !l.startsWith("#")).join("\n"), d3.autoType);
  rows.meta = lines[0].startsWith("#") ? JSON.parse(lines[0].slice(14)) : {};
  return rows;
}
