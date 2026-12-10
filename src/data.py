import glob
import json
import os

import geopandas as gpd
import numpy as np
import osmnx as ox
import pandas as pd

TARGET_CRS = "EPSG:4326"
CACHE_FILE = "data/idot_evanston_crashes.parquet"

INJURY_LEVELS = [
    "No Apparent Injury",
    "Possible Injury",
    "Suspected Minor Injury",
    "Suspected Serious Injury",
    "Fatal Injury",
    "Unknown",
]

# ETA severity scale: warm gray, ETA yellow, amber, red, near-black.
INJURY_COLORS = {
    "No Apparent Injury": "#BDB9AC",
    "Possible Injury": "#FCEE21",
    "Suspected Minor Injury": "#F59E1B",
    "Suspected Serious Injury": "#DC3B26",
    "Fatal Injury": "#1E1E1E",
    "Unknown": "#756BB1",
}

LEGEND_NAMES = {
    "No Apparent Injury": "No apparent injury",
    "Possible Injury": "Possible injury",
    "Suspected Minor Injury": "Suspected minor injury",
    "Suspected Serious Injury": "Suspected serious injury",
    "Fatal Injury": "Fatal injury",
}

DEFAULT_CHECKED_INJURIES = {
    "Suspected Minor Injury",
    "Suspected Serious Injury",
    "Fatal Injury",
}

PLOT_SEVERITIES = [
    "Fatal Injury",
    "Suspected Serious Injury",
    "Suspected Minor Injury",
    "Possible Injury",
    "No Apparent Injury",
]


def _load_or_build_crashes(study_area, cache_file=CACHE_FILE, data_dir="data/IDOT_crashes"):
    if os.path.exists(cache_file):
        return gpd.read_parquet(cache_file)

    geojson_files = glob.glob(os.path.join(data_dir, "*.geojson"))

    required_fields = [
        "CrashID", "CityName", "CrashYr", "CrashMonth", "CrashDay",
        "TypeOfFirstCrash", "TotalFatals", "TotalInjured",
        "AInjuries", "BInjuries", "CInjuries", "geometry",
    ]
    numeric_fields = [
        "CrashYr", "CrashMonth", "CrashDay",
        "TotalFatals", "TotalInjured", "AInjuries", "BInjuries", "CInjuries",
    ]

    gdfs = []
    for f in geojson_files:
        gdf = gpd.read_file(f).to_crs(TARGET_CRS)
        gdf = gdf.loc[gdf.geometry.intersects(study_area)].copy()
        gdf = gdf.rename(columns={"CrashYear": "CrashYr"})
        gdf = gdf.reindex(columns=required_fields)
        gdfs.append(gdf)

    all_crashes = gpd.GeoDataFrame(
        pd.concat(gdfs, ignore_index=True),
        geometry="geometry",
        crs=TARGET_CRS,
    )
    for col in numeric_fields:
        all_crashes[col] = pd.to_numeric(all_crashes[col], errors="coerce").astype("Int64")

    all_crashes.to_parquet(cache_file)
    return all_crashes


def load_crash_data():
    evanston_boundary = gpd.read_file("data/evanston_boundary.geojson").to_crs(TARGET_CRS).geometry
    boundary_geojson = evanston_boundary.to_json()

    schools = gpd.read_file(
        "data/2025-26 Elementary School Boundaries.kml",
        driver="KML",
    ).to_crs(TARGET_CRS)
    schools = schools.loc[schools.geometry.notna() & ~schools.geometry.is_empty].copy()
    schools["school_name"] = schools["Name"].astype("string").str.strip().str.title()
    schools_geojson = schools[["geometry"]].to_json()
    school_labels = [
        {"name": name, "lat": pt.y, "lon": pt.x}
        for name, pt in zip(schools["school_name"], schools.geometry.representative_point())
        if pd.notna(name) and name
    ]

    wards = gpd.read_file("data/Wards.geojson").to_crs(TARGET_CRS)
    wards["ward"] = (
        wards["WARD"].astype("string").str.strip().str.replace(r"\.0$", "", regex=True)
    )
    wards = wards.loc[
        wards["ward"].notna() & wards.geometry.notna() & ~wards.geometry.is_empty,
        ["ward", "geometry"],
    ].copy()
    wards = wards.dissolve(by="ward", as_index=False)
    wards_geojson = wards.to_json()
    ward_labels = [
        {"ward": ward, "lat": pt.y, "lon": pt.x}
        for ward, pt in zip(wards["ward"], wards.geometry.representative_point())
    ]

    study_area = gpd.GeoSeries(
        pd.concat([evanston_boundary, schools.geometry], ignore_index=True),
        crs=TARGET_CRS,
    ).union_all()

    osm_schools = _load_or_fetch_osm_schools(study_area)

    all_crashes = _load_or_build_crashes(study_area)
    all_crashes["CrashYr"] += 2000
    all_crashes["TypeOfFirstCrash"] = (
        all_crashes["TypeOfFirstCrash"].str.strip().replace({"Pedalcyclist": "Bicyclist"})
    )

    crash_type_text = all_crashes["TypeOfFirstCrash"].astype(str).str.strip().str.upper()
    all_crashes["collision_mode"] = np.select(
        [
            crash_type_text.str.contains("PEDESTRIAN", na=False),
            crash_type_text.str.contains("PEDALCYCL|BICYCL", na=False),
        ],
        ["Pedestrian", "Bicyclist"],
        default="Other",
    )
    vuln_crashes = all_crashes[all_crashes["collision_mode"].isin(["Pedestrian", "Bicyclist"])].copy()

    vuln_crashes["year"] = vuln_crashes["CrashYr"].astype(int)
    vuln_crashes["crash_date"] = pd.to_datetime(
        dict(year=vuln_crashes["year"], month=vuln_crashes["CrashMonth"], day=vuln_crashes["CrashDay"]),
        errors="coerce",
    )
    vuln_crashes["Most_Serious_Injury"] = np.select(
        [
            vuln_crashes["TotalFatals"] > 0,
            vuln_crashes["AInjuries"] > 0,
            vuln_crashes["BInjuries"] > 0,
            vuln_crashes["CInjuries"] > 0,
            (vuln_crashes["TotalFatals"] == 0) & (vuln_crashes["TotalInjured"] == 0),
        ],
        [
            "Fatal Injury",
            "Suspected Serious Injury",
            "Suspected Minor Injury",
            "Possible Injury",
            "No Apparent Injury",
        ],
        default="Unknown",
    )

    ward_matches = gpd.sjoin(
        vuln_crashes[["geometry"]],
        wards[["ward", "geometry"]],
        how="left",
        predicate="within",
    )
    if ward_matches.index.has_duplicates:
        raise ValueError(
            "Some crashes match multiple wards. Check Wards.geojson for overlapping ward boundaries."
        )

    vuln_crashes["ward"] = (
        ward_matches["ward"].reindex(vuln_crashes.index).astype("string").fillna("Unassigned")
    )
    vuln_crashes["ward_label"] = vuln_crashes["ward"].map(
        lambda w: "Unassigned" if w == "Unassigned" else f"Ward {w}"
    )

    map_vuln = vuln_crashes[
        vuln_crashes.geometry.notna()
        & ~vuln_crashes.geometry.is_empty
        & (vuln_crashes["Most_Serious_Injury"] != "Unknown")
    ].copy()
    map_vuln["lat"] = map_vuln.geometry.y
    map_vuln["lon"] = map_vuln.geometry.x
    map_vuln["crash_location"] = map_vuln.apply(lambda r: f"{r['lat']:.5f}, {r['lon']:.5f}", axis=1)
    map_vuln["date_str"] = map_vuln["crash_date"].dt.strftime("%B %-d, %Y")
    map_vuln["year_label"] = map_vuln["year"].map(lambda y: f"{y:04d}")

    return {
        "vuln_crashes": vuln_crashes,
        "map_vuln": map_vuln,
        "boundary_geojson": boundary_geojson,
        "wards_geojson": wards_geojson,
        "ward_labels": ward_labels,
        "schools_geojson": schools_geojson,
        "school_labels": school_labels,
        "osm_schools": osm_schools,
    }

OSM_SCHOOLS_CACHE = "data/osm_schools.json"

def _load_or_fetch_osm_schools(study_area, cache_file=OSM_SCHOOLS_CACHE):
    if os.path.exists(cache_file):
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)

    gdf = ox.features_from_polygon(study_area, tags={"amenity": "school"})
    gdf = gdf[gdf["name"].notna()].copy()

    op_type = (
        gdf["operator:type"].astype("string").str.lower()
        if "operator:type" in gdf.columns
        else pd.Series("", index=gdf.index, dtype="string")
    )
    operator = (
        gdf["operator"].astype("string").str.lower()
        if "operator" in gdf.columns
        else pd.Series("", index=gdf.index, dtype="string")
    )

    is_public = (
        (op_type == "public")
        | operator.str.contains("district 65|district 202|evanston", na=False)
    )
    gdf = gdf[is_public].copy()

    # Use representative_point() so polygon schools become a point inside their campus
    pts = gdf.geometry.representative_point()
    school_points = [
        {"name": str(name).strip(), "lat": pt.y, "lon": pt.x}
        for name, pt in zip(gdf["name"], pts)
    ]

    with open(cache_file, "w", encoding="utf-8") as f:
        json.dump(school_points, f, indent=2)
    return school_points