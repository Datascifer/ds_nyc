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
function hbar(id, rows, { label, value, lo, hi, ref, unit = "" }) {
  const m = { top: 4, right: 44, bottom: 22, left: 178 };
  const w = 520, h = rows.length * 26 + m.top + m.bottom;
  const g = frame(id, w, h, m);
  const x = d3.scaleLinear([0, d3.max(rows, d => d[hi || value]) * 1.05], [0, w - m.left - m.right]).nice();
  const y = d3.scaleBand(rows.map(d => d[label]), [0, h - m.top - m.bottom]).padding(0.45);
  const mid = d => y(d[label]) + y.bandwidth() / 2;

  g.append("g").attr("transform", `translate(0,${h - m.top - m.bottom})`).call(axis, x, "bottom");
  g.append("g").call(axis, y, "left");
  g.selectAll(".bar").data(rows).join("rect").attr("class", "s1")
    .attr("y", d => y(d[label])).attr("height", y.bandwidth()).attr("width", d => x(d[value])).attr("rx", 3);
  if (lo) g.selectAll(".whisker").data(rows).join("line").attr("class", "whisker")
    .attr("x1", d => x(d[lo])).attr("x2", d => x(d[hi])).attr("y1", mid).attr("y2", mid);
  if (ref) g.append("line").attr("class", "ref")
    .attr("x1", x(ref)).attr("x2", x(ref)).attr("y2", h - m.top - m.bottom);
  g.selectAll(".value").data(rows).join("text").attr("class", "value")
    .attr("x", d => x(d[hi || value]) + 6).attr("y", mid).attr("dy", "0.35em")
    .text(d => d3.format(unit ? ".1f" : ",.0f")(d[value]) + unit);
  g.selectAll(".hover").data(rows).join("rect").attr("class", "hover")
    .attr("x", -m.left).attr("width", w).attr("y", d => y(d[label]) - 6).attr("height", y.bandwidth() + 12)
    .on("mousemove", (e, d) => showTip(e, `${d[label]}\n${d3.format(",.1f")(d[value])}${unit}`
      + (lo ? ` (${fmt(d[lo])} to ${fmt(d[hi])})` : "") + `\n${fmt(d.crashes)} crashes`))
    .on("mouseleave", hideTip);
}
