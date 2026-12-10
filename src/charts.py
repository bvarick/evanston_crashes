import json

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.data import (
    DEFAULT_CHECKED_INJURIES,
    INJURY_COLORS,
    INJURY_LEVELS,
    LEGEND_NAMES,
    PLOT_SEVERITIES,
)

MODES = ["Bicyclist", "Pedestrian"]
MODE_TITLES = {"Bicyclist": "Bicyclists", "Pedestrian": "Pedestrians"}
ETA_FONT = "Mulish, Arial, sans-serif"
ETA_INK = "#232323"
ETA_SOFT = "#555555"
ETA_RULE = "#e8e6dc"


def style_crash_chart(fig):
    """Apply the ETA chart style: no gridlines, no y-axis numbers, labels on bars."""
    fig.update_layout(
        barmode="stack",
        bargap=0.28,
        height=400,
        template="simple_white",
        font=dict(family=ETA_FONT, size=13, color=ETA_SOFT),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.18,
            xanchor="left",
            x=0,
            title=None,
            traceorder="reversed",
            itemdoubleclick=False,
            font=dict(size=14, color=ETA_INK),
        ),
        margin=dict(t=70, b=90, l=4, r=4),
        hoverlabel=dict(font_family=ETA_FONT, bgcolor="white", bordercolor=ETA_RULE, font_color=ETA_INK),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(domain=[0, 0.47]),
        xaxis2=dict(domain=[0.53, 1]),
        yaxis=dict(domain=[0, 0.86]),
        yaxis2=dict(domain=[0, 0.86]),
    )
    fig.update_xaxes(
        fixedrange=True, 
        showline=True, 
        linecolor=ETA_RULE, 
        ticks="", 
        showgrid=False
        )
    fig.update_yaxes(
        fixedrange=True, 
        showgrid=False, 
        showticklabels=False, 
        showline=False, ticks="", 
        zeroline=False, 
        title_text=None
        )
    for ann, x in zip(fig.layout.annotations, [0, 0.53]):
        ann.update(
            x=x, xanchor="left", y=1, yanchor="bottom",
            font=dict(family=ETA_FONT, size=18, color=ETA_INK),
            text=f"<b>{ann.text}</b>",
        )
    return fig


def build_map_section(data):
    map_vuln = data["map_vuln"]
    severity_rank = {lvl: i for i, lvl in enumerate(INJURY_LEVELS)}

    records = (
        map_vuln.sort_values("Most_Serious_Injury", key=lambda s: s.map(severity_rank))[
            [
                "lat", "lon", "crash_location", "collision_mode",
                "Most_Serious_Injury", "date_str", "year_label",
            ]
        ]
        .to_dict(orient="records")
    )

    years_list = sorted(map_vuln["year_label"].unique().tolist())
    legend_levels = [lvl for lvl in INJURY_LEVELS if lvl != "Unknown"]

    year_checkboxes = "".join(
        f'<label class="eta-chip"><input class="filter-year" type="checkbox" value="{y}" checked>{y}</label>'
        for y in years_list
    )
    injury_checkboxes = "".join(
        f'<label class="eta-row">'
        f'<input class="filter-injury" type="checkbox" value="{lvl}" {"checked" if lvl in DEFAULT_CHECKED_INJURIES else ""}>'
        f'<span class="eta-box"></span>'
        f'<span class="eta-sw" style="background:{INJURY_COLORS[lvl]}"></span>'
        f'<span>{LEGEND_NAMES[lvl]}</span><span class="n" data-count="{lvl}"></span></label>'
        for lvl in legend_levels
    )
    type_checkboxes = "".join(
        f'<label class="eta-chip"><input class="filter-type" type="checkbox" value="{t}" checked>{t}s</label>'
        for t in ["Pedestrian", "Bicyclist"]
    )

    payload = {
        "records": records,
        "colors": INJURY_COLORS,
        "names": LEGEND_NAMES,
        "boundary": json.loads(data["boundary_geojson"]),
        "wards": json.loads(data["wards_geojson"]),
        "wardLabels": data["ward_labels"],
        "schools": json.loads(data["schools_geojson"]),
        "schoolLabels": data["school_labels"],
        "osmSchools": data["osm_schools"],
    }

    return f"""
<div class="eta-mapgrid">
  <details class="eta-filters" id="eta-filters" open>
    <summary class="eta-filters-toggle">Filters</summary>
    <div class="eta-filters-body">
      <div class="eta-fg">
        <div class="eta-fh">Year <button type="button" id="year-toggle">None</button></div>
        <div class="eta-years">{year_checkboxes}</div>
      </div>
      <div class="eta-fg">
        <div class="eta-fh">Injury severity</div>
        {injury_checkboxes}
      </div>
      <div class="eta-fg">
        <div class="eta-fh">Road user</div>
        <div class="eta-users">{type_checkboxes}</div>
      </div>
      <div class="eta-fg">
        <div class="eta-fh">Map Layers</div>
        <label class="eta-row">
            <input type="checkbox" id="show-wards">
            <span class="eta-box"></span>
            <span class="eta-ln" style="border-color:#8a8676"></span>
            <span>Wards</span>
        </label>
        <label class="eta-row">
            <input type="checkbox" id="show-schools">
            <span class="eta-box"></span>
            <span class="eta-ln" style="border-color:#1B75BC">
            </span><span>Elementary school areas (2025–26)</span>
        </label>
        <label class="eta-row">
            <input type="checkbox" id="show-osm-schools">
            <span class="eta-box"></span>
            <span class="eta-school-dot"></span>
            <span>Schools</span>
        </label>
      </div>
    </div>
  </details>
  <div id="crash-map"></div>
</div>
<script id="eta-map-data" type="application/json">{json.dumps(payload)}</script>
"""


def build_trends_section(data):
    vuln_crashes = data["vuln_crashes"]
    summary = (
        vuln_crashes[vuln_crashes["Most_Serious_Injury"].isin(PLOT_SEVERITIES)]
        .groupby(["year", "collision_mode", "Most_Serious_Injury"])
        .size()
        .reset_index(name="total")
    )
    all_years = list(range(int(vuln_crashes["year"].min()), int(vuln_crashes["year"].max()) + 1))

    fig = make_subplots(
        rows=1, cols=2, shared_yaxes=True,
        subplot_titles=[MODE_TITLES[m] for m in MODES],
        horizontal_spacing=0.06,
    )

    for col_idx, mode in enumerate(MODES, start=1):
        mode_df = summary[summary["collision_mode"] == mode]

        for sev in PLOT_SEVERITIES:
            sev_counts = (
                mode_df.loc[mode_df["Most_Serious_Injury"] == sev, ["year", "total"]]
                .set_index("year")["total"]
                .reindex(all_years, fill_value=0)
            )
            fig.add_trace(
                go.Bar(
                    x=all_years,
                    y=sev_counts.to_list(),
                    name=LEGEND_NAMES[sev],
                    meta=sev,
                    legendgroup=sev,
                    showlegend=(col_idx == 1),
                    visible=True if sev in DEFAULT_CHECKED_INJURIES else "legendonly",
                    marker_color=INJURY_COLORS[sev],
                    marker_line=dict(width=0),
                    customdata=[[MODE_TITLES[mode], LEGEND_NAMES[sev]]] * len(all_years),
                    hovertemplate="%{x}<br>%{customdata[0]}, %{customdata[1]}<br><b>%{y}</b> crashes<extra></extra>",
                ),
                row=1, col=col_idx,
            )

        totals = (
            mode_df[mode_df["Most_Serious_Injury"].isin(DEFAULT_CHECKED_INJURIES)]
            .groupby("year")["total"].sum()
            .reindex(all_years, fill_value=0)
        )
        fig.add_trace(
            go.Scatter(
                x=all_years, y=totals.to_list(), text=totals.to_list(),
                mode="text", textposition="top center", showlegend=False,
                hoverinfo="skip", meta=mode, cliponaxis=False,
                texttemplate="<b>%{text}</b>",
                textfont=dict(size=13, color=ETA_INK, family=ETA_FONT),
            ),
            row=1, col=col_idx,
        )

    style_crash_chart(fig)
    fig.update_xaxes(dtick=1, tickformat="d", range=[all_years[0] - 0.5, all_years[-1] + 0.5])

    chart_html = fig.to_html(
        full_html=False,
        include_plotlyjs="cdn",
        div_id="crash-trends-chart",
        config={"displayModeBar": False, "responsive": True},
    )
    payload = {"summary": summary.to_dict(orient="records")}
    return f'{chart_html}\n<script id="eta-trends-data" type="application/json">{json.dumps(payload)}</script>'


def _ward_sort_key(label):
    identifier = label.removeprefix("Ward ")
    if identifier.isdigit():
        return (0, int(identifier), "")
    if label == "Unassigned":
        return (2, 0, "")
    return (1, 0, identifier)


def build_wards_section(data):
    vuln_crashes = data["vuln_crashes"]
    ward_summary = (
        vuln_crashes[vuln_crashes["Most_Serious_Injury"].isin(PLOT_SEVERITIES)]
        .groupby(["year", "ward_label", "collision_mode", "Most_Serious_Injury"])
        .size()
        .reset_index(name="total")
    )
    ward_order = sorted(ward_summary["ward_label"].unique().tolist(), key=_ward_sort_key)

    fig = make_subplots(
        rows=1, cols=2, shared_yaxes=True,
        subplot_titles=[MODE_TITLES[m] for m in MODES],
        horizontal_spacing=0.06,
    )

    for col_idx, mode in enumerate(MODES, start=1):
        mode_df = ward_summary[ward_summary["collision_mode"] == mode]

        for sev in PLOT_SEVERITIES:
            sev_counts = (
                mode_df.loc[mode_df["Most_Serious_Injury"] == sev]
                .groupby("ward_label")["total"].sum()
                .reindex(ward_order, fill_value=0)
            )
            fig.add_trace(
                go.Bar(
                    x=ward_order,
                    y=sev_counts.to_list(),
                    name=LEGEND_NAMES[sev],
                    meta=sev,
                    legendgroup=sev,
                    showlegend=(col_idx == 1),
                    visible=True if sev in DEFAULT_CHECKED_INJURIES else "legendonly",
                    marker_color=INJURY_COLORS[sev],
                    marker_line=dict(width=0),
                    customdata=[[MODE_TITLES[mode], LEGEND_NAMES[sev]]] * len(ward_order),
                    hovertemplate="%{x}<br>%{customdata[0]}, %{customdata[1]}<br><b>%{y}</b> crashes<extra></extra>",
                ),
                row=1, col=col_idx,
            )

        totals = (
            mode_df[mode_df["Most_Serious_Injury"].isin(DEFAULT_CHECKED_INJURIES)]
            .groupby("ward_label")["total"].sum()
            .reindex(ward_order, fill_value=0)
        )
        fig.add_trace(
            go.Scatter(
                x=ward_order, y=totals.to_list(), text=totals.to_list(),
                mode="text", textposition="top center", showlegend=False,
                hoverinfo="skip", meta=mode, cliponaxis=False,
                texttemplate="<b>%{text}</b>",
                textfont=dict(size=13, color=ETA_INK, family=ETA_FONT),
            ),
            row=1, col=col_idx,
        )

    style_crash_chart(fig)
    fig.update_xaxes(
        type="category",
        categoryorder="array",
        categoryarray=ward_order,
        tickvals=ward_order,
        ticktext=[w.removeprefix("Ward ") for w in ward_order],
        title_text="Ward",
        title_font=dict(size=13, color=ETA_SOFT),
    )

    chart_html = fig.to_html(
        full_html=False,
        include_plotlyjs=False,
        div_id="crash-wards-chart",
        config={"displayModeBar": False, "responsive": True},
    )
    payload = {
        "summary": ward_summary.to_dict(orient="records"),
        "wardOrder": ward_order,
        "colors": INJURY_COLORS,
    }
    return f'{chart_html}\n<script id="eta-wards-data" type="application/json">{json.dumps(payload)}</script>'