(function () {
  const payloadEl = document.getElementById('eta-map-data');
  if (!payloadEl) return;

const {
  records: data,
  colors,
  names,
  boundary,
  wards,
  wardLabels,
  schools,
  schoolLabels,
  osmSchools
} = JSON.parse(payloadEl.textContent);

  const radius = {
    'No Apparent Injury': 4,
    'Possible Injury': 4.5,
    'Suspected Minor Injury': 5,
    'Suspected Serious Injury': 7,
    'Fatal Injury': 8.5
  };

  const map = L.map('crash-map', { scrollWheelZoom: true }).setView([42.0451, -87.6877], 13);

  // Draw boundaries and labels above crash markers, but below tooltips and popups.
  [['wardPane', 610], ['schoolPane', 615], ['wardLabelPane', 620], ['schoolLabelPane', 625]].forEach(([name, z]) => {
    map.createPane(name);
    map.getPane(name).style.zIndex = z;
    map.getPane(name).style.pointerEvents = 'none';
  });

  // Interactive pane for school pins (no pointerEvents = 'none', so tooltips work).
  map.createPane('schoolPinPane');
  map.getPane('schoolPinPane').style.zIndex = 630;

  L.tileLayer('https://tiles.stadiamaps.com/tiles/alidade_smooth/{z}/{x}/{y}{r}.png', {
    maxZoom: 20,
    attribution: '&copy; Stadia Maps &copy; OpenMapTiles &copy; OpenStreetMap contributors'
  }).addTo(map);

  L.geoJSON(boundary, {
    interactive: false,
    style: { color: '#555555', weight: 1.5, dashArray: '5 4', fillOpacity: 0 }
  }).addTo(map);

  function labelLayer(geojson, labels, pane, labelPane, color, iconClass, textClass, text) {
    const group = L.layerGroup([
      L.geoJSON(geojson, { pane, interactive: false, style: { color, weight: 2, opacity: 0.9, fill: false } })
    ]);
    labels.forEach(d => {
      const label = document.createElement('span');
      label.className = textClass;
      label.textContent = text(d);
      L.marker([d.lat, d.lon], {
        pane: labelPane,
        interactive: false,
        keyboard: false,
        icon: L.divIcon({ className: iconClass, html: label, iconSize: [0, 0], iconAnchor: [0, 0] })
      }).addTo(group);
    });
    return group;
  }

  const wardLayer = labelLayer(
    wards, wardLabels, 'wardPane', 'wardLabelPane', '#8a8676',
    'ward-label-icon', 'ward-label-text', d => `Ward ${d.ward}`
  );
  const schoolLayer = labelLayer(
    schools, schoolLabels, 'schoolPane', 'schoolLabelPane', '#1B75BC',
    'school-label-icon', 'school-label-text', d => d.name
  );

  document.getElementById('show-wards').addEventListener('change', function () {
    this.checked ? wardLayer.addTo(map) : map.removeLayer(wardLayer);
  });
  document.getElementById('show-schools').addEventListener('change', function () {
    this.checked ? schoolLayer.addTo(map) : map.removeLayer(schoolLayer);
  });

  const layerGroup = L.layerGroup().addTo(map);
  const canHover = window.matchMedia('(hover: hover)').matches;
  let shown = [];

  function details(loc) {
    const rank = s => Object.keys(radius).indexOf(s);
    const here = shown
      .filter(d => d.crash_location === loc)
      .sort((a, b) => rank(b.Most_Serious_Injury) - rank(a.Most_Serious_Injury));
    const rows = here.slice(0, 6).map(d =>
      `<div class="eta-e"><span class="eta-sw" style="background:${colors[d.Most_Serious_Injury]}"></span>` +
      `<span><b>${d.collision_mode}</b>, ${names[d.Most_Serious_Injury].toLowerCase()}<br>` +
      `<span class="eta-more">${d.date_str}</span></span></div>`
    ).join('');
    return `<div class="eta-t">${here.length === 1 ? '1 crash' : here.length + ' crashes'} at this location</div>` +
      rows + (here.length > 6 ? `<div class="eta-more">and ${here.length - 6} more</div>` : '');
  }

  const fmt = n => n.toLocaleString('en-US');
  const setText = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = fmt(v); };

  function updateMap() {
    const f = ETA.filters();
    shown = data.filter(d => f.years.has(d.year_label) && f.injuries.has(d.Most_Serious_Injury) && f.types.has(d.collision_mode));

    layerGroup.clearLayers();
    shown.forEach(d => {
      const sev = d.Most_Serious_Injury;
      const m = L.circleMarker([d.lat, d.lon], {
        radius: radius[sev] + (canHover ? 0 : 2.5),
        fillColor: colors[sev],
        fillOpacity: sev === 'Suspected Serious Injury' || sev === 'Fatal Injury' ? 1 : 0.85,
        color: sev === 'Fatal Injury' ? '#ffffff' : sev === 'Possible Injury' ? '#8a7d00' : 'rgba(0,0,0,.35)',
        weight: sev === 'Fatal Injury' ? 1.6 : 0.7
      });
      if (canHover) {
        m.bindTooltip(() => details(d.crash_location), { direction: 'top', offset: [0, -6], className: 'eta-tip', opacity: 1 });
      } else {
        m.bindPopup(() => details(d.crash_location), { className: 'eta-pop', closeButton: false });
      }
      m.addTo(layerGroup);
    });

    setText('kAll', shown.length);
    setText('kPed', shown.filter(d => d.collision_mode === 'Pedestrian').length);
    setText('kBike', shown.filter(d => d.collision_mode === 'Bicyclist').length);
    setText('kSer', shown.filter(d => d.Most_Serious_Injury === 'Suspected Serious Injury').length);
    setText('kFat', shown.filter(d => d.Most_Serious_Injury === 'Fatal Injury').length);

    document.querySelectorAll('[data-count]').forEach(el => {
      el.textContent = fmt(data.filter(d =>
        d.Most_Serious_Injury === el.dataset.count &&
        f.years.has(d.year_label) &&
        f.types.has(d.collision_mode)
      ).length);
    });
    const allYears = document.querySelectorAll('.filter-year:not(:checked)').length === 0;
    document.getElementById('year-toggle').textContent = allYears ? 'None' : 'All';
  }

  const announce = () => { updateMap(); document.dispatchEvent(new Event('eta-filters-change')); };

  document.querySelectorAll('.filter-year, .filter-injury, .filter-type').forEach(cb => {
    cb.addEventListener('change', announce);
  });
  document.getElementById('year-toggle').addEventListener('click', () => {
    const boxes = [...document.querySelectorAll('.filter-year')];
    const turnOn = boxes.some(b => !b.checked);
    boxes.forEach(b => { b.checked = turnOn; });
    announce();
  });
  const filterDrawer = document.getElementById('eta-filters');
  if (filterDrawer) {
    const mobileMq = window.matchMedia('(max-width: 860px)');
    const syncDrawer = () => { filterDrawer.open = !mobileMq.matches; };
    syncDrawer();
    mobileMq.addEventListener('change', syncDrawer);
  }

  const schoolSvg = `
  <svg viewBox="0 0 24 24" width="14" height="14" fill="currentColor" aria-hidden="true">
    <path d="M12 3L1 9l4 2.18v6L12 21l7-3.82v-6l2-1.09V17h2V9L12 3zm6.82 6L12 12.72 5.18 9 12 5.28 18.82 9zM17 15.99l-5 2.73-5-2.73v-3.72L12 15l5-2.73v3.72z"/>
  </svg>`;

  const osmSchoolLayer = L.layerGroup(
    (osmSchools || []).map(s => {
      const icon = L.divIcon({
        className: 'eta-school-pin',
        html: schoolSvg,
        iconSize: [24, 24],
        iconAnchor: [12, 12]
      });
      const marker = L.marker([s.lat, s.lon], { pane: 'schoolPinPane', icon });
      marker.bindTooltip(s.name, { direction: 'top', offset: [0, -10], className: 'eta-tip', opacity: 1 });
      return marker;
    })
  );

  document.getElementById('show-osm-schools').addEventListener('change', function () {
    this.checked ? osmSchoolLayer.addTo(map) : map.removeLayer(osmSchoolLayer);
  });

  updateMap();
})();