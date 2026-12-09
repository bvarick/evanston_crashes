(function () {
  const modeOf = { x: 'Bicyclist', x2: 'Pedestrian' };

  function initTrendsChart() {
    const payloadEl = document.getElementById('eta-trends-data');
    const gd = document.getElementById('crash-trends-chart');
    if (!payloadEl || !gd) return;

    const { summary: summaryData } = JSON.parse(payloadEl.textContent);

    function updateChart() {
      if (!gd.data) return;
      const f = ETA.filters();
      const idx = [], visible = [], opacity = [], ys = [], text = [], textColor = [];
      let maxTotal = 0;

      gd.data.forEach((trace, i) => {
        const mode = modeOf[trace.xaxis || 'x'];
        const userOn = f.types.has(mode);
        const on = trace.x.map(y => userOn && f.years.has(String(y)));

        if (trace.type === 'bar') {
          idx.push(i);
          visible.push(f.injuries.has(trace.meta) ? true : 'legendonly');
          opacity.push(on.map(o => o ? 1 : 0.28));
          ys.push(trace.y);
          text.push(null);
          textColor.push(null);
        } else if (trace.type === 'scatter' && trace.meta) {
          const totals = trace.x.map(y => summaryData
            .filter(d => d.year === y && d.collision_mode === trace.meta && f.injuries.has(d.Most_Serious_Injury))
            .reduce((s, d) => s + d.total, 0));
          totals.forEach(t => { maxTotal = Math.max(maxTotal, t); });
          idx.push(i);
          visible.push(true);
          opacity.push(null);
          ys.push(totals);
          text.push(totals.map(t => t || ''));
          textColor.push(on.map(o => ETA.fade('#232323', o)));
        }
      });

      Plotly.restyle(gd, { visible, 'marker.opacity': opacity, y: ys, text, 'textfont.color': textColor }, idx)
        .then(() => {
          const yMax = Math.max(maxTotal * 1.15, 1);
          return Plotly.relayout(gd, { 'yaxis.range': [0, yMax], 'yaxis2.range': [0, yMax] });
        });
    }

    ETA.onChange(updateChart);
    ETA.bindSeverityLegend(gd);
    ETA.layout(gd);
    updateChart();
    new ResizeObserver(() => ETA.layout(gd)).observe(gd);
  }

  function initWardsChart() {
    const payloadEl = document.getElementById('eta-wards-data');
    const gd = document.getElementById('crash-wards-chart');
    if (!payloadEl || !gd) return;

    const { summary: summaryData, wardOrder, colors } = JSON.parse(payloadEl.textContent);

    function countByWard(mode, keep) {
      const totals = new Map(wardOrder.map(w => [w, 0]));
      summaryData.forEach(d => {
        if (d.collision_mode === mode && keep(d)) {
          totals.set(d.ward_label, totals.get(d.ward_label) + d.total);
        }
      });
      return wardOrder.map(w => totals.get(w));
    }

    function updateWardChart() {
      if (!gd.data) return;
      const f = ETA.filters();
      document.getElementById('ward-years').textContent = ETA.yearRanges(f.years);
      const inYears = d => f.years.has(String(d.year));

      const idx = [], visible = [], color = [], ys = [], text = [], textColor = [];
      let maxTotal = 0;

      gd.data.forEach((trace, i) => {
        const mode = modeOf[trace.xaxis || 'x'];
        const userOn = f.types.has(mode);

        if (trace.type === 'bar') {
          idx.push(i);
          visible.push(f.injuries.has(trace.meta) ? true : 'legendonly');
          color.push(ETA.fade(colors[trace.meta], userOn));
          ys.push(countByWard(mode, d => inYears(d) && d.Most_Serious_Injury === trace.meta));
          text.push(null);
          textColor.push(null);
        } else if (trace.type === 'scatter' && trace.meta) {
          const totals = countByWard(mode, d => inYears(d) && f.injuries.has(d.Most_Serious_Injury));
          totals.forEach(t => { maxTotal = Math.max(maxTotal, t); });
          idx.push(i);
          visible.push(true);
          color.push(null);
          ys.push(totals);
          text.push(totals.map(t => t || ''));
          textColor.push(ETA.fade('#232323', userOn));
        }
      });

      Plotly.restyle(gd, { visible, 'marker.color': color, y: ys, text, 'textfont.color': textColor }, idx)
        .then(() => {
          const yMax = Math.max(maxTotal * 1.15, 1);
          return Plotly.relayout(gd, { 'yaxis.range': [0, yMax], 'yaxis2.range': [0, yMax] });
        });
    }

    ETA.onChange(updateWardChart);
    ETA.bindSeverityLegend(gd);
    ETA.layout(gd);
    updateWardChart();
    new ResizeObserver(() => ETA.layout(gd)).observe(gd);
  }

  function initAll() {
    initTrendsChart();
    initWardsChart();
  }

  if (document.readyState === 'complete') {
    initAll();
  } else {
    window.addEventListener('load', initAll, { once: true });
  }
})();