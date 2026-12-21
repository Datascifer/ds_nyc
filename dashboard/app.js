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

// injury share by hour: one line and interval band per day type
function hourChart(id, rows) {
  const m = { top: 10, right: 16, bottom: 24, left: 40 }, w = 1080, h = 300;
  const g = frame(id, w, h, m);
  const iw = w - m.left - m.right, ih = h - m.top - m.bottom;
  const x = d3.scaleLinear([0, 23], [0, iw]);
  const y = d3.scaleLinear(d3.extent(rows.flatMap(d => [d.per_1000_lo, d.per_1000_hi])), [ih, 0]).nice();
  const series = d3.groups(rows, d => d.day_type);

  g.append("g").attr("transform", `translate(0,${ih})`)
    .call(axis, x, "bottom", { ticks: 8, format: d => `${String(d).padStart(2, "0")}:00` });
  g.append("g").call(axis, y, "left", { size: -iw }).selectAll("line").attr("class", "gridline");
  const band = d3.area().x(d => x(d.hour)).y0(d => y(d.per_1000_lo)).y1(d => y(d.per_1000_hi));
  const line = d3.line().x(d => x(d.hour)).y(d => y(d.per_1000));
  series.forEach(([, pts], i) => {
    g.append("path").attr("class", `band s${i + 1}`).attr("d", band(pts));
    g.append("path").attr("class", `line s${i + 1}`).attr("d", line(pts));
  });
  g.selectAll(".hover").data(d3.range(24)).join("rect").attr("class", "hover")
    .attr("x", d => x(d) - iw / 46).attr("width", iw / 23).attr("height", ih)
    .on("mousemove", (e, hr) => showTip(e, `${String(hr).padStart(2, "0")}:00\n` + series.map(([name, pts]) => {
      const p = pts.find(d => d.hour === hr);
      return p ? `${name}: ${fmt(p.per_1000)} (${fmt(p.per_1000_lo)} to ${fmt(p.per_1000_hi)})` : "";
    }).join("\n")))
    .on("mouseleave", hideTip);
}

// vertical bars; pass a density function to overlay a curve
function columns(id, bars, { x0, x1, value, xFormat, tipText, curve, median }) {
  const m = { top: 14, right: 12, bottom: 24, left: 44 }, w = 520, h = 260;
  const g = frame(id, w, h, m);
  const iw = w - m.left - m.right, ih = h - m.top - m.bottom;
  const x = (bars[0][x0] instanceof Date ? d3.scaleTime : d3.scaleLinear)([bars[0][x0], bars.at(-1)[x1]], [0, iw]);
  const y = d3.scaleLinear([0, d3.max(bars, d => d[value])], [ih, 0]).nice();

  g.append("g").attr("transform", `translate(0,${ih})`).call(axis, x, "bottom", { ticks: 6, format: xFormat });
  g.append("g").call(axis, y, "left", { ticks: 4, size: -iw, format: d3.format("~s") })
    .selectAll("line").attr("class", "gridline");
  g.selectAll(".bar").data(bars).join("rect").attr("class", "s1")
    .attr("x", d => x(d[x0]) + 1).attr("width", d => Math.max(1, x(d[x1]) - x(d[x0]) - 2))
    .attr("y", d => y(d[value])).attr("height", d => ih - y(d[value]))
    .on("mousemove", (e, d) => showTip(e, tipText(d))).on("mouseleave", hideTip);
  if (curve) g.append("path").attr("class", "line s2")
    .attr("d", d3.line().curve(d3.curveBasis).x(d => x(d[0])).y(d => y(d[1]))(curve));
  if (median) {
    g.append("line").attr("class", "ref").attr("x1", x(median)).attr("x2", x(median)).attr("y2", ih);
    g.append("text").attr("class", "value").attr("x", x(median) + 5).attr("y", -3).text(`median ${fmt(median)}`);
  }
}

function dailyChart(id, rows) {
  const v = rows.map(d => d.crashes);
  const bins = d3.bin().thresholds(24)(v).filter(b => b.x1 > b.x0);
  const step = bins[0].x1 - bins[0].x0;
  const bw = 1.06 * d3.deviation(v) * v.length ** -0.2;  // Silverman's rule
  const kde = t => d3.mean(v, d => Math.exp(-0.5 * ((t - d) / bw) ** 2)) / (bw * Math.sqrt(2 * Math.PI));
  const curve = d3.ticks(bins[0].x0, bins.at(-1).x1, 80).map(t => [t, kde(t) * v.length * step]);
  columns(id, bins.map(b => ({ x0: b.x0, x1: b.x1, days: b.length })), {
    x0: "x0", x1: "x1", value: "days", curve, median: d3.median(v),
    tipText: d => `${d.x0} to ${d.x1} crashes\n${d.days} days`,
  });
}

function kpis(years, boroughs) {
  const crashes = d3.sum(years, d => d.crashes);
  const items = [
    [fmt(crashes), "crashes reported"],
    [fmt(1000 * d3.sum(boroughs, d => d.injury_crashes) / crashes), "injury crashes per 1,000"],
    [fmt(d3.sum(years, d => d.severe_crashes)), "severe crashes (a death or 3+ injured)"],
    [fmt(d3.sum(years, d => d.persons_killed)), "people killed"],
  ];
  d3.select("#kpis").selectAll("div").data(items).join("div").attr("class", "kpi")
    .html(d => `<b>${d[0]}</b><span>${d[1]}</span>`);
}

const title = s => s !== s.toUpperCase() ? s : s.toLowerCase().replace(/\b[a-z]/g, c => c.toUpperCase());

async function main() {
  const [hour, month, daily, borough, vehicle, corridor, factor, years] = await Promise.all(
    ["injury_share_by_hour", "injury_share_by_month", "daily_crashes", "injury_share_by_borough",
      "injury_share_by_vehicle", "corridors", "contributing_factors", "severe_crash_count"].map(load));
  const city = 1000 * d3.sum(borough, d => d.injury_crashes) / d3.sum(borough, d => d.crashes);
  const share = { value: "per_1000", lo: "per_1000_lo", hi: "per_1000_hi", ref: city };
  const { pulled_at_utc, synthetic } = hour.meta;

  d3.select("#meta").text(`Police-reported crashes, 2023 to 2025. Data pulled ${(pulled_at_utc || "").slice(0, 10)}`
    + (synthetic ? ". SYNTHETIC TEST DATA" : "."));
  kpis(years, borough);
  hourChart("#hour", hour);
  columns("#month", month.map(d => ({ ...d, end: d3.timeMonth.offset(d.month_start, 1) })), {
    x0: "month_start", x1: "end", value: "crashes",
    tipText: d => `${d3.timeFormat("%B %Y")(d.month_start)}\n${fmt(d.crashes)} crashes`,
  });
  dailyChart("#daily", daily);
  borough.forEach(d => d.borough = title(d.borough));
  hbar("#borough", d3.sort(borough, d => -d.per_1000), { label: "borough", ...share });
  hbar("#vehicle", d3.sort(vehicle.filter(d => d.crashes >= 300), d => -d.per_1000), { label: "vehicle_group", ...share });
  corridor.forEach(d => d.name = `${title(d.street)}, ${title(d.borough)}`);
  hbar("#corridor", corridor.slice(0, 10), { label: "name", ...share });
  hbar("#factor", factor.slice(0, 10), { label: "factor", value: "pct_of_crashes", unit: "%" });
}

main();
