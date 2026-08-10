import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components


APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"
ASSET_DIR = APP_DIR / "assets"

st.set_page_config(
    page_title="Borneo ConnectAI",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      [data-testid="stAppViewContainer"] { background: #eef3f8; color: #172033; }
      [data-testid="stHeader"] { background: rgba(238,243,248,.82); }
      [data-testid="stSidebar"] { background: #172033; }
      [data-testid="stSidebar"] * { color: #f7f9fc; }
      .block-container { max-width: 1500px; padding-top: 2.1rem; padding-bottom: 3rem; }
      h1, h2, h3 { color: #172033; letter-spacing: -.03em; }
      h1 { font-size: clamp(2.6rem, 5vw, 4.6rem) !important; line-height: 1 !important; }
      .eyebrow { color: #1f78d1; font-size: .75rem; font-weight: 800; letter-spacing: .13em; text-transform: uppercase; margin-bottom: .4rem; }
      .lead { color: #59667a; font-size: 1.05rem; line-height: 1.7; max-width: 900px; }
      .review-note { border: 1px solid #bbd1e7; border-radius: 16px; padding: 14px 17px; background: #f4f9ff; color: #315573; margin: .6rem 0 1.4rem; }
      .interpret-note { border: 1px solid #f0c36c; border-radius: 14px; padding: 13px 16px; background: #fff9e8; color: #624c1b; margin: 10px 0 14px; }
      .boundary { border: 1px solid #f2c2ce; border-radius: 17px; padding: 16px 18px; background: #fff5f7; color: #734755; }
      [data-testid="stMetric"] { background: white; border: 1px solid #dbe3ec; padding: 17px; border-radius: 17px; }
      [data-testid="stMetricLabel"] { color: #667085; }
      [data-testid="stDataFrame"] { border: 1px solid #dbe3ec; border-radius: 15px; overflow: hidden; }
      .stTabs [data-baseweb="tab-list"] { gap: 8px; }
      .stTabs [data-baseweb="tab"] { border-radius: 10px; padding: 8px 13px; background: #f7f9fc; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data():
    def read_geojson(filename):
        return json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))

    return {
        "Planning Assessment": pd.read_csv(DATA_DIR / "phase5_2_planning_assessment_grid_top20.csv"),
        "Communities": pd.read_csv(DATA_DIR / "phase5_2_unique_community_priorities.csv"),
        "Confidence": pd.read_csv(DATA_DIR / "phase5_2_public_data_confidence.csv"),
        "Sensitivity": pd.read_csv(DATA_DIR / "phase5_2_sensitivity.csv"),
        "Grid GeoJSON": read_geojson("phase5_2_priority_grid_5km.geojson"),
        "Settlements GeoJSON": read_geojson("phase5_2_named_settlements.geojson"),
        "Towers GeoJSON": read_geojson("phase5_2_mapped_communication_structures.geojson"),
        "Power GeoJSON": read_geojson("phase5_2_mapped_power_infrastructure.geojson"),
        "Rivers GeoJSON": read_geojson("phase5_2_river_context.geojson"),
        "Boundary GeoJSON": read_geojson("phase5_2_simunjan_boundary.geojson"),
        "Facilities GeoJSON": read_geojson("phase5_2_publicly_mapped_facilities.geojson"),
    }


datasets = load_data()


def resolve_assessment_reference(record):
    """Return an in-cell reference point and transparent nearby-place context."""
    latitude = float(record.get("latitude"))
    longitude = float(record.get("longitude"))
    source = "Representative point inside the prioritised 5 km planning cell"
    note = (
        "This marker identifies the ranked planning cell. It is not an exact survey "
        "point or proposed tower location."
    )

    community_key = str(record.get("community_key", ""))
    community_label = str(record.get("community_label", ""))
    rank_value = record.get("planning_assessment_rank")
    try:
        rank_label = str(int(float(rank_value)))
    except (TypeError, ValueError):
        rank_label = str(rank_value)
    priority_area_label = f"Priority Area #{rank_label} — {community_label}"
    label_context = "Community label associated with the ranked planning cell."

    if community_key.startswith("osm_place_"):
        try:
            place_index = int(community_key.rsplit("_", 1)[1])
        except (TypeError, ValueError):
            place_index = None

        settlement_features = datasets["Settlements GeoJSON"].get("features", [])
        settlement = None
        if place_index is not None and 0 <= place_index < len(settlement_features):
            candidate = settlement_features[place_index]
            if candidate.get("properties", {}).get("name") == community_label:
                settlement = candidate
        if settlement is None:
            settlement = next(
                (
                    feature for feature in settlement_features
                    if feature.get("properties", {}).get("name") == community_label
                    and feature.get("geometry", {}).get("type") == "Point"
                ),
                None,
            )

        if settlement and settlement.get("geometry", {}).get("type") == "Point":
            place_longitude, place_latitude = map(
                float, settlement["geometry"]["coordinates"][:2]
            )
            latitude_delta = radians(place_latitude - latitude)
            longitude_delta = radians(place_longitude - longitude)
            haversine = (
                sin(latitude_delta / 2) ** 2
                + cos(radians(latitude))
                * cos(radians(place_latitude))
                * sin(longitude_delta / 2) ** 2
            )
            label_distance_km = 2 * 6371.0088 * asin(sqrt(haversine))
            priority_area_label = (
                f"Priority Area #{rank_label} — near {community_label}"
            )
            label_context = (
                f"{community_label} is the nearest OpenStreetMap place name, "
                f"approximately {label_distance_km:.1f} km from this reference point. "
                "The mapped settlement point may lie outside the ranked cell."
            )
            note = (
                "The numbered marker stays inside the ranked cell. The nearby place name "
                "is used only to help identify the area and does not receive the score itself."
            )
    elif "cluster" in str(record.get("community_label_source", "")).lower():
        priority_area_label = f"Priority Area #{rank_label} — {community_label}"
        label_context = (
            "This is an analytical building-cluster label because a suitable mapped "
            "village name was unavailable."
        )
        note = (
            "The numbered marker identifies the prioritised 5 km cell, not an official "
            "village centre, exact survey point or tower site."
        )

    return {
        "priority_area_label": priority_area_label,
        "community_label_context": label_context,
        "assessment_reference_latitude": latitude,
        "assessment_reference_longitude": longitude,
        "assessment_reference_source": source,
        "assessment_reference_note": note,
        "assessment_reference_map_url": (
            f"https://www.google.com/maps?q={latitude:.6f},{longitude:.6f}"
        ),
    }


def add_assessment_reference_columns(frame):
    references = frame.apply(
        lambda row: pd.Series(resolve_assessment_reference(row)), axis=1
    )
    return pd.concat([frame.reset_index(drop=True), references.reset_index(drop=True)], axis=1)

VIEW_CONFIG = {
    "Planning Assessment": {
        "frame": datasets["Planning Assessment"],
        "rank": "planning_assessment_rank",
        "score": "planning_assessment_priority_score",
        "explanation": "planning_assessment_explanation",
        "description": "Balances measurement evidence gaps, public value, accessibility and environmental resilience.",
    },
}

MAP_CONFIG = {
    "Planning Assessment": {
        "score": "planning_assessment_priority_score",
        "rank": "planning_assessment_rank",
        "explanation": "planning_assessment_explanation",
        "title": "Top 10 field-assessment priorities",
        "rank_label": "Overall investigation rank",
        "top_label": "Highest field-assessment priority",
        "priority_meaning": "High priority means assess this area early. It does not confirm weak coverage.",
        "palette": ["#ffffcc", "#fed976", "#fd8d3c", "#bd0026"],
    },
}

TOP_N = 10


def build_decision_map():
    """Return the main field-assessment map with selectable evidence layers."""
    map_config = MAP_CONFIG["Planning Assessment"]
    score_column = map_config["score"]
    rank_column = map_config["rank"]

    grid_data = json.loads(json.dumps(datasets["Grid GeoJSON"]))
    for feature in grid_data.get("features", []):
        properties = feature.get("properties", {})
        if properties.get(rank_column) is not None:
            properties.update(resolve_assessment_reference(properties))

    eligible_scores = sorted(
        feature["properties"][score_column]
        for feature in grid_data["features"]
        if feature["properties"].get(rank_column) is not None
        and feature["properties"].get(rank_column) <= TOP_N
        and feature["properties"].get(score_column) is not None
    )
    score_series = pd.Series(eligible_scores, dtype=float)
    thresholds = [
        float(score_series.quantile(0.25)),
        float(score_series.quantile(0.50)),
        float(score_series.quantile(0.75)),
    ]

    template = r"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <style>
    html, body, #map { height: 100%; width: 100%; margin: 0; }
    body { font-family: Inter, Arial, sans-serif; color: #172033; }
    .leaflet-container { background: #eef3f8; }
    .map-title, .legend, .support-control {
      background: rgba(255,255,255,.96); border: 1px solid #c7d5e2;
      box-shadow: 0 4px 16px rgba(24,50,74,.16); border-radius: 12px;
    }
    .map-title { position: relative; padding: 10px 38px 10px 13px; font-size: 14px; line-height: 1.35; }
    .map-title strong { display: block; color: #173b57; font-size: 15px; }
    .map-title-close { position: absolute; top: 5px; right: 7px; width: 24px; height: 24px; border: 0; border-radius: 50%; background: transparent; color: #667085; cursor: pointer; font-size: 20px; line-height: 20px; }
    .map-title-close:hover { background: #e8eef5; color: #172033; }
    .legend { padding: 12px 13px; min-width: 205px; font-size: 12px; line-height: 1.35; }
    .legend-title { font-size: 13px; font-weight: 800; color: #173b57; margin-bottom: 7px; }
    .legend-row { display: flex; align-items: center; gap: 8px; margin: 5px 0; }
    .swatch { width: 20px; height: 12px; border: 1px solid #8c98a5; border-radius: 3px; flex: 0 0 auto; }
    .legend-note { margin-top: 8px; padding-top: 7px; border-top: 1px solid #dbe3ec; color: #5d6978; }
    .evidence-dot { width: 11px; height: 11px; border-radius: 50%; display: inline-block; flex: 0 0 auto; }
    .support-control { padding: 9px 11px; min-width: 218px; font-size: 12px; }
    .support-control summary { cursor: pointer; font-weight: 800; color: #173b57; }
    .support-control label { display: block; margin: 8px 0 2px; cursor: pointer; }
    .layer-dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; margin: 0 5px 0 2px; border: 1px solid rgba(0,0,0,.25); }
    .support-note { color: #6b7280; font-size: 10px; margin-top: 5px; max-width: 205px; }
    .community-label { color: #173b57; background: rgba(255,255,255,.88); border: 1px solid #b8c9d8; border-radius: 5px; padding: 1px 4px; white-space: nowrap; font-size: 10px; }
    .leaflet-popup-content { line-height: 1.45; min-width: 285px; }
    .popup-warning { margin-top: 8px; padding: 7px 9px; border-radius: 7px; background: #fff7e6; color: #6b4f16; }
    .reference-icon { background: transparent; border: 0; }
    .reference-pin {
      width: 27px; height: 27px; border-radius: 50% 50% 50% 0;
      transform: rotate(-45deg); background: #0f766e; border: 2px solid white;
      box-shadow: 0 2px 7px rgba(15,23,42,.38); display: grid; place-items: center;
    }
    .reference-pin span { transform: rotate(45deg); color: white; font-size: 11px; font-weight: 800; }
    .reference-symbol { width: 13px; height: 13px; border-radius: 50%; background: #0f766e; border: 2px solid white; box-shadow: 0 0 0 1px #0f766e; display: inline-block; }
    .popup-link { display: inline-block; margin-top: 6px; color: #0f5fa8; font-weight: 700; text-decoration: none; }
  </style>
</head>
<body>
<div id="map"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
  const gridData = __GRID_DATA__;
  const settlementData = __SETTLEMENT_DATA__;
  const towerData = __TOWER_DATA__;
  const powerData = __POWER_DATA__;
  const riverData = __RIVER_DATA__;
  const boundaryData = __BOUNDARY_DATA__;
  const facilityData = __FACILITY_DATA__;
  const cfg = __MAP_CONFIG__;
  const thresholds = __THRESHOLDS__;
  const topN = __TOP_N__;

  function safe(value) {
    const node = document.createElement('div');
    node.textContent = value === null || value === undefined ? '' : String(value);
    return node.innerHTML;
  }

  function category(score) {
    if (score >= thresholds[2]) return 3;
    if (score >= thresholds[1]) return 2;
    if (score >= thresholds[0]) return 1;
    return 0;
  }

  const map = L.map('map', { zoomControl: true });
  L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
    attribution: '&copy; OpenStreetMap contributors &copy; CARTO', maxZoom: 19
  }).addTo(map);

  const boundaryLayer = L.geoJSON(boundaryData, {
    style: {fillOpacity: 0, color: '#0f4c81', weight: 3, opacity: .95},
    // Keep the boundary visible without allowing its transparent polygon to
    // intercept clicks intended for the priority cells underneath.
    interactive: false
  }).addTo(map);

  const contextLayer = L.geoJSON(gridData, {
    filter: feature => feature.properties[cfg.rank] !== null && feature.properties[cfg.rank] !== undefined,
    style: {fillColor: '#e5e7eb', fillOpacity: .08, color: '#b9c3cf', weight: .55},
    interactive: false
  }).addTo(map);

  const primaryLayer = L.geoJSON(gridData, {
    filter: feature => feature.properties[cfg.rank] !== null
      && feature.properties[cfg.rank] !== undefined
      && Number(feature.properties[cfg.rank]) <= topN,
    style: feature => {
      const p = feature.properties;
      const idx = category(Number(p[cfg.score]));
      return {
        fillColor: cfg.palette[idx], fillOpacity: .76,
        color: Number(p[cfg.rank]) <= topN ? '#172033' : '#687586',
        weight: Number(p[cfg.rank]) <= topN ? 2.2 : .7
      };
    },
    onEachFeature: (feature, layer) => {
      const p = feature.properties;
      const reason = cfg.explanation && p[cfg.explanation]
        ? `<br><b>Main reasons:</b> ${safe(p[cfg.explanation])}` : '';
      const supported = Number(p.nearest_reliable_observation_km) <= 3;
      const status = supported
        ? 'Qualifying public measurement available within 3 km'
        : 'No qualifying public measurement within 3 km — field measurement needed';
      const facilityCount = Number(p.facility_count || 0);
      const serviceContext = facilityCount > 0
        ? `${facilityCount} publicly mapped school, clinic or community-facility record(s) in this planning cell.`
        : 'No school, clinic or community-facility record is currently mapped in this planning cell.';
      const nextAction = supported
        ? 'Review the nearby public measurement and verify local conditions during field assessment.'
        : 'Collect mobile signal and performance measurements before any infrastructure decision.';
      const stability = cfg.isMainView
        ? 'The Top 10 list retained 8–9 communities across the tested assumptions.'
        : 'This is a supporting view; ranking-stability testing applies to the main field-assessment view.';
      const referenceLatitude = Number(p.assessment_reference_latitude);
      const referenceLongitude = Number(p.assessment_reference_longitude);
      const referenceCoordinate = `${referenceLatitude.toFixed(6)}, ${referenceLongitude.toFixed(6)}`;
      layer.bindTooltip(safe(p.priority_area_label), {sticky: true});
      layer.bindPopup(
        `<b>${safe(p.priority_area_label)}</b><br>` +
        `<b>${safe(cfg.rankLabel)}:</b> ${safe(p[cfg.rank])}<br>` +
        `<b>Ranked-cell reference coordinate:</b> ${safe(referenceCoordinate)}<br>` +
        `<b>Reference source:</b> ${safe(p.assessment_reference_source)}<br>` +
        `<a class="popup-link" href="${safe(p.assessment_reference_map_url)}" target="_blank" rel="noopener">Open reference point in Google Maps ↗</a><br>` +
        `<b>Location-label context:</b> ${safe(p.community_label_context)}<br>` +
        `<b>Relative priority score (0–1):</b> ${Number(p[cfg.score]).toFixed(3)}<br>` +
        `<b>Estimated people in this 5 km cell:</b> ${Number(p.population_sum || 0).toLocaleString()}<br>` +
        `<b>Mapped schools, clinics or community facilities:</b> ${safe(facilityCount)}<br>` +
        `<b>Public-service context:</b> ${safe(serviceContext)}<br>` +
        `<b>Distance to nearest qualifying public measurement:</b> ${Number(p.nearest_reliable_observation_km).toFixed(1)} km<br>` +
        `<b>Nearby measurement evidence:</b> ${safe(status)}` + reason +
        `<br><b>Recommended next action:</b> ${safe(nextAction)}` +
        `<br><b>Confidence guidance:</b> ${safe(stability)}` +
        `<div class="popup-warning"><b>Coordinate guidance:</b> ${safe(p.assessment_reference_note)}<br><br><b>Important:</b> ${safe(cfg.priorityMeaning)}</div>`
      );
    }
  }).addTo(map);

  if (boundaryLayer.getBounds().isValid()) map.fitBounds(boundaryLayer.getBounds(), {padding: [14,14]});

  const evidenceLayer = L.layerGroup();
  gridData.features.forEach(feature => {
    const p = feature.properties;
    if (p[cfg.rank] === null || p[cfg.rank] === undefined || Number(p[cfg.rank]) > topN || p.latitude === null || p.longitude === null) return;
    const supported = Number(p.nearest_reliable_observation_km) <= 3;
    L.circleMarker([p.latitude, p.longitude], {
      radius: supported ? 4 : 6,
      color: supported ? '#1f78d1' : '#d97706',
      fillColor: supported ? '#1f78d1' : '#fff7ed',
      fillOpacity: supported ? .85 : 1,
      weight: supported ? 1 : 2
    }).bindTooltip(
      supported ? 'Qualifying public measurement within 3 km' : 'More measurement evidence needed'
    ).addTo(evidenceLayer);
  });
  evidenceLayer.addTo(map);

  const referenceLayer = L.layerGroup();
  const referenceCommunities = new Set();
  gridData.features.forEach(feature => {
    const p = feature.properties;
    if (p[cfg.rank] === null || p[cfg.rank] === undefined || Number(p[cfg.rank]) > topN) return;
    if (referenceCommunities.has(p.community_key)) return;
    referenceCommunities.add(p.community_key);
    const lat = Number(p.assessment_reference_latitude);
    const lon = Number(p.assessment_reference_longitude);
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) return;
    const coordinate = `${lat.toFixed(6)}, ${lon.toFixed(6)}`;
    const icon = L.divIcon({
      className: 'reference-icon',
      html: `<div class="reference-pin"><span>${safe(p[cfg.rank])}</span></div>`,
      iconSize: [27, 27], iconAnchor: [13, 27], popupAnchor: [0, -29]
    });
    L.marker([lat, lon], {icon}).bindTooltip(
      `${safe(p.priority_area_label)} — ranked-cell reference`,
      {direction: 'top'}
    ).bindPopup(
      `<b>${safe(p.priority_area_label)}</b><br>` +
      `<b>Ranked-cell reference coordinate:</b> ${safe(coordinate)}<br>` +
      `<b>Reference source:</b> ${safe(p.assessment_reference_source)}<br>` +
      `<a class="popup-link" href="${safe(p.assessment_reference_map_url)}" target="_blank" rel="noopener">Open reference point in Google Maps ↗</a>` +
      `<br><b>Location-label context:</b> ${safe(p.community_label_context)}` +
      `<div class="popup-warning">${safe(p.assessment_reference_note)}</div>`
    ).addTo(referenceLayer);
  });
  referenceLayer.addTo(map);

  const communityLayer = L.layerGroup();
  settlementData.features.forEach(feature => {
    if (!feature.geometry || feature.geometry.type !== 'Point') return;
    const name = feature.properties.name;
    if (!name) return;
    const c = feature.geometry.coordinates;
    L.circleMarker([c[1], c[0]], {
      radius: 3, color: '#334155', fillColor: '#ffffff', fillOpacity: .9, weight: 1
    }).bindTooltip(safe(name), {direction: 'top'}).addTo(communityLayer);
  });

  const schoolLayer = L.layerGroup();
  const healthLayer = L.layerGroup();
  const communityFacilityLayer = L.layerGroup();
  facilityData.features.forEach(feature => {
    if (!feature.geometry || feature.geometry.type !== 'Point') return;
    const p = feature.properties || {};
    const c = feature.geometry.coordinates;
    let targetLayer = communityFacilityLayer;
    let style = {radius: 6, color: '#b45309', fillColor: '#f59e0b'};
    if (p.facility_type === 'school') {
      targetLayer = schoolLayer;
      style = {radius: 6, color: '#1d4ed8', fillColor: '#60a5fa'};
    } else if (p.facility_type === 'clinic' || p.facility_type === 'hospital') {
      targetLayer = healthLayer;
      style = {radius: 7, color: '#b91c1c', fillColor: '#f87171'};
    }
    L.circleMarker([c[1], c[0]], {
      ...style, fillOpacity: .95, weight: 2
    }).bindTooltip(
      `<b>${safe(p.name || p.facility_label)}</b><br>${safe(p.facility_label)}<br>` +
      '<span style="color:#6b7280">Publicly mapped facility; records may be incomplete.</span>'
    ).addTo(targetLayer);
  });

  const towerLayer = L.geoJSON(towerData, {
    pointToLayer: (feature, latlng) => L.circleMarker(latlng, {
      radius: 7, color: '#be185d', fillColor: '#f472b6', fillOpacity: .9, weight: 2
    }).bindTooltip('Publicly mapped tower — incomplete record')
  });

  const powerLayer = L.geoJSON(powerData, {
    style: {color: '#7c3aed', weight: 3, opacity: .8},
    pointToLayer: (feature, latlng) => L.circleMarker(latlng, {
      radius: 6, color: '#6d28d9', fillColor: '#a78bfa', fillOpacity: .9, weight: 2
    }),
    onEachFeature: (feature, layer) => layer.bindTooltip('Publicly mapped power asset — incomplete record')
  });

  const riverLayer = L.geoJSON(riverData, {
    style: {color: '#0284c7', weight: 1.5, opacity: .65},
    onEachFeature: (feature, layer) => layer.bindTooltip('OpenStreetMap waterway')
  });

  const titleControl = L.control({position: 'topleft'});
  titleControl.onAdd = () => {
    const div = L.DomUtil.create('div', 'map-title');
    div.innerHTML = `<button class="map-title-close" type="button" aria-label="Close map explanation" title="Close">&times;</button><strong>${safe(cfg.question)}</strong>Showing the Top 10. Click a coloured cell for its evidence and next action.`;
    L.DomEvent.disableClickPropagation(div);
    div.querySelector('.map-title-close').addEventListener('click', event => {
      event.preventDefault();
      event.stopPropagation();
      div.style.display = 'none';
    });
    return div;
  };
  titleControl.addTo(map);

  const supportControl = L.control({position: 'topright'});
  supportControl.onAdd = () => {
    const div = L.DomUtil.create('div', 'support-control');
    div.innerHTML = `
      <details>
        <summary>Supporting evidence — choose any</summary>
        <label><input type="checkbox" data-layer="reference" checked><span class="reference-symbol"></span> Ranked-cell reference points</label>
        <label><input type="checkbox" data-layer="evidence" checked> Public measurement availability</label>
        <label><input type="checkbox" data-layer="school"><span class="layer-dot" style="background:#60a5fa"></span>Schools</label>
        <label><input type="checkbox" data-layer="health"><span class="layer-dot" style="background:#f87171"></span>Clinics and hospitals</label>
        <label><input type="checkbox" data-layer="communityfacility"><span class="layer-dot" style="background:#f59e0b"></span>Community centres</label>
        <label><input type="checkbox" data-layer="community"> Community locations</label>
        <label><input type="checkbox" data-layer="tower"> Public tower records — incomplete</label>
        <label><input type="checkbox" data-layer="power"> Public power records — incomplete</label>
        <label><input type="checkbox" data-layer="river"> Rivers</label>
        <div class="support-note">The Simunjan boundary is always displayed. Supporting layers explain the prepared ranking; turning them on or off does not recalculate it.</div>
      </details>`;
    L.DomEvent.disableClickPropagation(div);
    const layers = {
      reference: referenceLayer,
      evidence: evidenceLayer,
      school: schoolLayer,
      health: healthLayer,
      communityfacility: communityFacilityLayer,
      community: communityLayer,
      tower: towerLayer,
      power: powerLayer,
      river: riverLayer
    };
    div.querySelectorAll('input[type="checkbox"]').forEach(input => {
      input.addEventListener('change', event => {
        const layer = layers[event.target.dataset.layer];
        if (event.target.checked) map.addLayer(layer); else map.removeLayer(layer);
        boundaryLayer.bringToFront();
      });
    });
    return div;
  };
  supportControl.addTo(map);
  boundaryLayer.bringToFront();

  const legendControl = L.control({position: 'bottomright'});
  legendControl.onAdd = () => {
    const div = L.DomUtil.create('div', 'legend');
    div.innerHTML = `
      <div class="legend-title">${safe(cfg.title)}</div>
      <div class="legend-row"><span class="swatch" style="background:${cfg.palette[3]}"></span>${safe(cfg.topLabel)}</div>
      <div class="legend-row"><span class="swatch" style="background:${cfg.palette[2]}"></span>High relative priority</div>
      <div class="legend-row"><span class="swatch" style="background:${cfg.palette[1]}"></span>Moderate relative priority</div>
      <div class="legend-row"><span class="swatch" style="background:${cfg.palette[0]}"></span>Lower relative priority</div>
      <div class="legend-note">Only the Top 10 are coloured. Grey outlines show other eligible cells. Priority is relative within Simunjan.</div>
      <div class="legend-title" style="margin-top:9px">Navigation reference</div>
      <div class="legend-row"><span class="reference-symbol"></span>Ranked-cell reference point</div>
      <div class="legend-title" style="margin-top:9px">Public measurement availability</div>
      <div class="legend-row"><span class="evidence-dot" style="background:#1f78d1"></span>Qualifying measurement within 3 km</div>
      <div class="legend-row"><span class="evidence-dot" style="background:#fff7ed;border:2px solid #d97706"></span>More measurement evidence needed</div>`;
    return div;
  };
  legendControl.addTo(map);
</script>
</body>
</html>
"""

    browser_config = {
        **map_config,
        "question": "Where should field assessment be conducted first?",
        "topLabel": map_config["top_label"],
        "rankLabel": map_config["rank_label"],
        "priorityMeaning": map_config["priority_meaning"],
        "isMainView": True,
    }
    replacements = {
        "__GRID_DATA__": json.dumps(grid_data, ensure_ascii=False),
        "__SETTLEMENT_DATA__": json.dumps(datasets["Settlements GeoJSON"], ensure_ascii=False),
        "__TOWER_DATA__": json.dumps(datasets["Towers GeoJSON"], ensure_ascii=False),
        "__POWER_DATA__": json.dumps(datasets["Power GeoJSON"], ensure_ascii=False),
        "__RIVER_DATA__": json.dumps(datasets["Rivers GeoJSON"], ensure_ascii=False),
        "__BOUNDARY_DATA__": json.dumps(datasets["Boundary GeoJSON"], ensure_ascii=False),
        "__FACILITY_DATA__": json.dumps(datasets["Facilities GeoJSON"], ensure_ascii=False),
        "__MAP_CONFIG__": json.dumps(browser_config, ensure_ascii=False),
        "__THRESHOLDS__": json.dumps(thresholds),
        "__TOP_N__": str(TOP_N),
    }
    for placeholder, value in replacements.items():
        template = template.replace(placeholder, value)
    return template

with st.sidebar:
    st.markdown("## Borneo ConnectAI")
    st.caption("Simunjan, Sarawak")
    st.markdown("---")
    st.markdown("### Main recommendation")
    st.markdown("**Overall field-assessment priority**")
    st.caption(
        "Shows where a telecommunications field-assessment team should investigate first."
    )
    st.markdown("### Supporting evidence")
    st.caption(
        "Open the map menu and select any combination of measurement availability, schools, clinics, community centres and other context."
    )
    st.markdown("---")
    st.caption("ASEAN GeoAI Fusion 2026")
    st.caption("Challenge domain: Telecommunications")
    st.caption("Theme: Connectivity")

config = VIEW_CONFIG["Planning Assessment"]
ranking = config["frame"].copy()
ranking = ranking.nsmallest(TOP_N, config["rank"])
ranking = add_assessment_reference_columns(ranking)

st.markdown('<div class="eyebrow">Evidence-aware rural connectivity planning</div>', unsafe_allow_html=True)
st.title("Know where to investigate first.")
st.markdown(
    '<p class="lead">A preliminary decision-support tool that combines population, public facilities, '
    'accessibility, terrain, environmental context and mobile-performance evidence into explainable '
    'community priorities—and shows the strength of the evidence supporting them.</p>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="review-note"><strong>Reviewer note:</strong> The app opens prepared Phase 5.2 outputs. '
    'It does not rerun public-data downloads, so the prototype can be reviewed immediately.</div>',
    unsafe_allow_html=True,
)

metric_columns = st.columns(4)
metric_columns[0].metric("Planning cells analysed", "108")
metric_columns[1].metric("Eligible cells", "62")
metric_columns[2].metric("Unique communities", "59")
metric_columns[3].metric("Stable top-10 priorities", "8–9 / 10")

dashboard_tab, method_tab, confidence_tab, about_tab = st.tabs(
    ["Decision dashboard", "Methodology", "Data confidence", "About and limitations"]
)

with dashboard_tab:
    st.markdown("### Interactive investigation workspace")
    st.markdown("**Main result: Top 10 overall field-assessment priorities**")
    st.caption(
        "The coloured cells are the main recommendation. Selectable measurement and facility points explain why an area may require attention."
    )
    st.markdown(
        '<div class="interpret-note"><strong>How to interpret red:</strong> It means the area should receive field-assessment attention first. It does <strong>not</strong> confirm weak coverage. Measurement gaps and mapped facilities are supporting evidence, not separate recommendations.</div>',
        unsafe_allow_html=True,
    )
    components.html(build_decision_map(), height=700, scrolling=False)

    with st.expander("How to read the map, popup and confidence guidance"):
        st.markdown(
            """
            - **Overall field-assessment rank:** The main recommendation. **#1 means assess first**; it does not mean the community has the worst coverage.
            - **Ranked-cell reference point:** A representative coordinate located inside the prioritised 5 km planning cell. It identifies the scored area but is not an exact measurement or construction location.
            - **Nearby place name:** A label such as **near Kampung Nap** means that it is the nearest OpenStreetMap place name within 5 km of the cell reference point. The mapped settlement may be outside the ranked cell and does not receive the score itself.
            - **Coordinate limitation:** The reference point is not an exact measurement location, official village centre, proposed tower site or engineering-grade coordinate.
            - **Relative priority score:** A combined score from 0 to 1 used to order communities within Simunjan. It is not a coverage percentage.
            - **Estimated people in 5 km cell:** WorldPop estimate for the planning cell, not an official village population count.
            - **Why show measurement availability?** It tells the field team whether public mobile-performance evidence can be reviewed or whether new measurements should be collected.
            - **Why show facilities?** Schools, clinics and community centres indicate potential public-service importance. They support the main recommendation but are not separate final recommendations.
            - **Qualifying public measurement:** An Ookla observation seen in at least two quarters or supported by at least three tests.
            - **Measurement availability:** A blue marker means a qualifying observation exists within 3 km. An orange-ring marker means more field measurement is needed. Neither symbol confirms good or poor coverage.
            - **Confidence guidance:** Describes the strength and stability of the evidence supporting the survey priority. It is not the probability that coverage is poor.
            - **Public tower and fibre records:** These records are incomplete and used only as context. Missing records are not treated as proof that no network exists.
            - **Simunjan boundary:** The district outline is always displayed using the geoBoundaries ADM2 boundary used in the analysis.
            - **Facility points:** The selectable facility layer is refreshed from OpenStreetMap and may differ slightly from the prepared Phase 5.2 scoring snapshot. It is display context and does not recalculate the ranking.
            """
        )

    st.markdown("### Top 10 ranked-cell reference points")
    st.caption(
        "Every coordinate is inside its ranked 5 km planning cell. A nearby place name "
        "helps identify the general area but may be located outside that cell."
    )
    display_columns = [
        config["rank"], "priority_area_label",
        "assessment_reference_latitude", "assessment_reference_longitude",
        "assessment_reference_source", "community_label_context",
        "assessment_reference_map_url",
        config["score"], "population_sum",
        "facility_count", "nearest_reliable_observation_km",
    ]
    if config["explanation"]:
        display_columns.append(config["explanation"])
    display_table = ranking[display_columns].copy()
    display_table.columns = [
        "Rank", "Priority area", "Latitude", "Longitude", "Reference source",
        "Location-label context", "Open map",
        "Score", "Population", "Facilities",
        "Qualifying measurement distance (km)",
        *( ["Reason"] if config["explanation"] else [] ),
    ]
    st.dataframe(
        display_table,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Score": st.column_config.NumberColumn(format="%.3f"),
            "Latitude": st.column_config.NumberColumn(format="%.6f"),
            "Longitude": st.column_config.NumberColumn(format="%.6f"),
            "Open map": st.column_config.LinkColumn("Open map"),
            "Population": st.column_config.NumberColumn(format="%.0f"),
            "Qualifying measurement distance (km)": st.column_config.NumberColumn(format="%.1f"),
        },
    )
    download_columns = [
        "Rank", "Priority area", "Latitude", "Longitude", "Reference source",
        "Location-label context", "Score", "Reason",
    ]
    st.download_button(
        "Download Top 10 reference points (CSV)",
        data=display_table[download_columns].to_csv(index=False).encode("utf-8"),
        file_name="borneo_connectai_top10_field_assessment_reference_points.csv",
        mime="text/csv",
    )

with method_tab:
    st.markdown("### Methodology overview")
    st.image(str(ASSET_DIR / "methodology.png"))
    st.markdown(
        "The workflow combines cleaned public spatial data in a 5 km planning grid. Candidate predictive "
        "models were tested with geographical blocks and excluded when they failed the acceptance guardrails. "
        "The final output therefore uses an explainable, evidence-aware weighted MCDA ranking. Unavailable or "
        "incomplete network-information layers do not control the main recommendation."
    )

with confidence_tab:
    st.markdown("### Public-data confidence register")
    confidence = datasets["Confidence"].copy()
    confidence["availability"] = confidence["available"].map({True: "Available", False: "Unavailable"})
    st.dataframe(
        confidence[["data_group", "availability", "feature_count", "source", "confidence", "scoring_role"]]
        .rename(columns={
            "data_group": "Data group", "availability": "Availability",
            "feature_count": "Features", "source": "Source",
            "confidence": "Confidence", "scoring_role": "Role in prototype",
        }),
        hide_index=True,
        use_container_width=True,
    )

    st.markdown("### Ranking sensitivity")
    sensitivity = datasets["Sensitivity"].copy()
    sensitivity["scenario"] = sensitivity["scenario"].str.replace("_", " ").str.title()
    st.dataframe(
        sensitivity.rename(columns={
            "scenario": "Scenario",
            "spearman_correlation_with_current": "Spearman correlation",
            "top10_overlap_count": "Top-10 overlap",
        }),
        hide_index=True,
        use_container_width=True,
    )

with about_tab:
    st.markdown("### Intended use")
    st.markdown(
        "Borneo ConnectAI helps telecommunications planners, regulators, local authorities and field teams "
        "decide where additional evidence and planning attention may be needed."
    )
    st.markdown("### Important limitations")
    st.markdown(
        """
        - Ookla observations exist only where users performed speed tests and are not a complete coverage map.
        - OpenStreetMap tower, power, settlement and facility records may be incomplete.
        - Fibre routes and dependable protected-area layers were unavailable for this proof of concept.
        - Building clusters are analytical identifiers rather than official village boundaries.
        - Field-assessment coordinates are navigation references, not official village centres, exact measurement locations or proposed tower sites.
        - Environmental scores are comparative screening indicators, not official hazard assessments.
        """
    )
    st.markdown(
        '<div class="boundary"><strong>Decision boundary:</strong> The prototype does not confirm poor coverage, '
        'identify official provider assets, recommend exact tower locations, predict radio-frequency performance, '
        'estimate costs or replace field and engineering verification.</div>',
        unsafe_allow_html=True,
    )
