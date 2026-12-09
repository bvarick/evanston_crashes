/* Shared helpers: current filter state, change notifications, and chart layout. */
window.ETA = {
  filters() {
    const pick = cls => new Set([...document.querySelectorAll('.' + cls + ':checked')].map(el => el.value));
    return { years: pick('filter-year'), injuries: pick('filter-injury'), types: pick('filter-type') };
  },
  onChange(fn) {
    document.addEventListener('eta-filters-change', fn);
  },
  /* Bicyclist and pedestrian panels side by side on wide screens, stacked on narrow ones. */
  layout(gd) {
    if (!gd || !gd.layout) return;
    const narrow = gd.clientWidth < 640;
    const wards = gd.id === 'crash-wards-chart';
    const upd = narrow ? {
      'xaxis.domain': [0, 1], 'xaxis2.domain': [0, 1],
      'yaxis.domain': [0.6, 0.93], 'yaxis2.domain': [0.06, 0.43],
      'annotations[0].x': 0, 'annotations[0].y': 0.96, 'annotations[1].x': 0, 'annotations[1].y': 0.48,
      'height': 640, 'xaxis.dtick': wards ? null : 2, 'xaxis2.dtick': wards ? null : 2,
      'margin.b': 130,
      'height': 680
    } : {
      'xaxis.domain': [0, 0.47], 'xaxis2.domain': [0.53, 1],
      'yaxis.domain': [0, 0.86], 'yaxis2.domain': [0, 0.86],
      'annotations[0].x': 0, 'annotations[0].y': 1, 'annotations[1].x': 0.53, 'annotations[1].y': 1,
      'height': 400, 'xaxis.dtick': wards ? null : 1, 'xaxis2.dtick': wards ? null : 1,
      'margin.b': 90,
      'height': 400
    };
    if (wards) {
      // Short tick labels and no axis title on phones.
      const vals = gd.layout.xaxis.tickvals || [];
      const ticks = vals.map(w => w === 'Unassigned' ? (narrow ? 'n/a' : 'Unassigned') : w.replace('Ward ', ''));
      Object.assign(upd, {
        'xaxis.ticktext': ticks, 'xaxis2.ticktext': ticks, 'xaxis.tickangle': 0, 'xaxis2.tickangle': 0,
        'xaxis.title.text': narrow ? '' : 'Ward', 'xaxis2.title.text': narrow ? '' : 'Ward'
      });
    }
    // Skip if nothing changed, so the resize observer does not loop.
    if (gd.layout.height === upd.height && gd.clientHeight === upd.height) return;
    gd.style.height = upd.height + 'px';
    // Plotly's wrapper div has a fixed height; let it grow with the chart.
    if (gd.parentElement) gd.parentElement.style.height = 'auto';
    Plotly.relayout(gd, upd);
  },
  /* Compress consecutive selected years into ranges. */
  yearRanges(years) {
    const sorted = [...years].map(Number).sort((a, b) => a - b);
    if (!sorted.length) return 'None selected';

    const ranges = [];
    let start = sorted[0];
    let end = start;

    const addRange = () => {
      ranges.push(start === end ? String(start) : `${start}–${end}`);
    };

    sorted.slice(1).forEach(year => {
      if (year === end + 1) {
        end = year;
      } else {
        addRange();
        start = end = year;
      }
    });
    addRange();

    return ranges.join(', ');
  },
  /* Use either chart's legend to toggle the shared injury-severity filters. */
  bindSeverityLegend(gd) {
    gd.on('plotly_legendclick', event => {
      const trace = gd.data[event.curveNumber];
      if (!trace || trace.type !== 'bar') return false;

      const checkbox = [...document.querySelectorAll('.filter-injury')]
        .find(el => el.value === trace.meta);

      if (checkbox) {
        checkbox.checked = !checkbox.checked;
        checkbox.dispatchEvent(new Event('change', { bubbles: true }));
      }

      // The checkbox change updates the map and both charts.
      // Prevent Plotly from independently toggling this chart's trace.
      return false;
    });
  },
  /* Lighten a hex color for faded bars and labels. */
  fade(hex, on) {
    if (on) return hex;
    const n = parseInt(hex.slice(1), 16);
    return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},0.28)`;
  }
};