(function () {
  "use strict";

  var COLORS = ["var(--s0)", "var(--s1)"];

  function load(url) {
    return fetch(url, { cache: "no-store" }).then(function (r) {
      if (!r.ok) { throw new Error(url + " " + r.status); }
      return r.json();
    });
  }

  function fmtTime(iso) {
    var d = new Date(iso);
    return d.toISOString().slice(11, 16) + "Z";
  }

  function lineChart(el, data, key, opts) {
    var W = 860, H = 220, L = 44, R = 12, T = 12, B = 26;
    var trunks = data.trunks;
    var all = data.series.map(function (p) { return p[key]; });
    var lo = opts.min !== undefined ? opts.min : 0;
    var hi = Math.max.apply(null, all.concat([opts.threshold || 0])) * 1.1;
    if (opts.max !== undefined) { hi = opts.max; }
    var n = data.series.length / trunks.length;
    function x(i) { return L + (W - L - R) * i / (n - 1); }
    function y(v) { return T + (H - T - B) * (1 - (v - lo) / (hi - lo)); }

    var svg = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + opts.label + '">';
    for (var g = 0; g <= 4; g++) {
      var gv = lo + (hi - lo) * g / 4;
      svg += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y(gv) + '" y2="' + y(gv) +
        '" stroke="var(--border)" stroke-width="0.5"/>';
      svg += '<text x="' + (L - 6) + '" y="' + (y(gv) + 4) + '" text-anchor="end">' + gv.toFixed(opts.dec) + "</text>";
    }
    var first = data.series.filter(function (p) { return p.trunk === trunks[0]; });
    [0, Math.floor(n / 4), Math.floor(n / 2), Math.floor(3 * n / 4), n - 1].forEach(function (i) {
      var anchor = i === 0 ? "start" : (i === n - 1 ? "end" : "middle");
      svg += '<text x="' + x(i) + '" y="' + (H - 6) + '" text-anchor="' + anchor + '">' + fmtTime(first[i].ts) + "</text>";
    });
    if (opts.threshold !== undefined) {
      svg += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y(opts.threshold) + '" y2="' + y(opts.threshold) +
        '" stroke="var(--th)" stroke-width="1" stroke-dasharray="5 4"/>';
    }
    trunks.forEach(function (t, ti) {
      var pts = data.series.filter(function (p) { return p.trunk === t; });
      var d = pts.map(function (p, i) { return (i ? "L" : "M") + x(i).toFixed(1) + " " + y(p[key]).toFixed(1); }).join("");
      var dash = ti === 1 ? ' stroke-dasharray="2 3"' : "";
      svg += '<path d="' + d + '" fill="none" stroke="' + COLORS[ti] + '" stroke-width="1.6"' + dash + "/>";
    });
    svg += "</svg>";
    el.innerHTML = svg;
  }

  function kpis(el, data) {
    var total = 0, failed = 0, lossSum = 0, mosMin = 5;
    data.series.forEach(function (p) {
      total += p.calls; failed += p.failed_calls; lossSum += p.packet_loss_pct;
      mosMin = Math.min(mosMin, p.mos);
    });
    var items = [
      [total.toLocaleString(), "calls (24h)"],
      [(100 * failed / total).toFixed(1) + "%", "failed calls"],
      [(lossSum / data.series.length).toFixed(2) + "%", "avg packet loss"],
      [mosMin.toFixed(2), "worst MOS"]
    ];
    el.innerHTML = items.map(function (i) {
      return '<div class="kpi"><div class="v">' + i[0] + '</div><div class="l">' + i[1] + "</div></div>";
    }).join("");
  }

  function incidents(el, sum) {
    if (!sum.incidents.length) {
      el.innerHTML = '<div class="ok">No incidents in the last 24 hours.</div>';
      return;
    }
    el.innerHTML = sum.incidents.map(function (i) {
      return '<div class="incident"><strong>' + i.trunk + "</strong> &middot; " + i.reasons.join(", ") +
        "<br>" + fmtTime(i.start) + " to " + fmtTime(i.end) + " &middot; peak loss " + i.peak_loss +
        "%, peak jitter " + i.peak_jitter + " ms, worst MOS " + i.worst_mos + "</div>";
    }).join("");
  }

  Promise.all([load("data/metrics.json"), load("data/summary.json")]).then(function (res) {
    var data = res[0], sum = res[1], th = data.thresholds;
    document.getElementById("meta").textContent =
      "Last generated " + data.generated_at + " (UTC). Refreshes on a schedule via GitHub Actions.";
    document.getElementById("summary").textContent = sum.summary;
    document.getElementById("mode").textContent = sum.mode === "ai" ? "AI-written" : "rule-based";
    kpis(document.getElementById("kpis"), data);
    lineChart(document.getElementById("chart-loss"), data, "packet_loss_pct",
      { threshold: th.packet_loss_pct, dec: 1, label: "Packet loss percent over 24 hours" });
    lineChart(document.getElementById("chart-jitter"), data, "jitter_ms",
      { threshold: th.jitter_ms, dec: 0, label: "Jitter in milliseconds over 24 hours" });
    lineChart(document.getElementById("chart-mos"), data, "mos",
      { threshold: th.mos_min, min: 1, max: 4.6, dec: 1, label: "Estimated MOS over 24 hours" });
    incidents(document.getElementById("incidents"), sum);
  }).catch(function (e) {
    document.getElementById("summary").textContent = "Could not load data: " + e.message;
  });
})();
