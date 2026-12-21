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

function showTip(event, text) {
  tip.text(text).style("opacity", 1)
    .style("left", `${event.clientX + 12}px`).style("top", `${event.clientY + 12}px`);
}
const hideTip = () => tip.style("opacity", 0);

function frame(id, w, h, m) {
  const svg = d3.select(id).attr("viewBox", `0 0 ${w} ${h}`);
  svg.selectAll("*").remove();
  return svg.append("g").attr("transform", `translate(${m.left},${m.top})`);
}

function axis(g, scale, side, { ticks = 5, format, size = 0 } = {}) {
  const make = side === "left" ? d3.axisLeft : d3.axisBottom;
  g.append("g").attr("class", "axis")
    .call(make(scale).ticks(ticks).tickFormat(format).tickSize(size).tickPadding(6))
    .call(a => a.select(".domain").remove());
}

// horizontal bars with an optional 95% interval and reference line
