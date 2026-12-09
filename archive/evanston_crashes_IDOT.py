import glob
import os

import geopandas as gpd
import pandas as pd
import pyarrow

cache_file = 'data/idot_evanston_crashes.parquet'
TARGET_CRS = 'EPSG:4326'
evanston_boundary = gpd.read_file('data/evanston_boundary.geojson').to_crs(TARGET_CRS).geometry.union_all()


if os.path.exists(cache_file):
    # load directly from the cached GeoParquet file if it exists
    all_crashes = gpd.read_parquet(cache_file)
else:
    data_dir = 'data/IDOT_crashes'

    geojson_files = glob.glob(os.path.join(data_dir, '*.geojson'))

    required_fields = [
        'CrashID',
        'CityName',
        'CrashYr',
        'CrashMonth',
        'CrashDay',
        'TypeOfFirstCrash',
        'TotalFatals',
        'TotalInjured',
        'AInjuries',
        'BInjuries',
        'CInjuries',
        'geometry'
    ]

    numeric_fields = [
        'CrashYr',
        'CrashMonth',
        'CrashDay',
        'TotalFatals',
        'TotalInjured',
        'AInjuries',
        'BInjuries',
        'CInjuries',
    ]

    # read all the geojson files and normalize columns
    gdfs = []
    for f in geojson_files:
        gdf = gpd.read_file(f).to_crs(TARGET_CRS)

        # filter to Evanson boundary
        gdf = gdf.loc[gdf.within(evanston_boundary)].copy()

        # normalize the year column name
        gdf = gdf.rename(columns={'CrashYear': 'CrashYr'})

        # select required columns, filling any missing ones with NaN/None
        gdf = gdf.reindex(columns=required_fields)

        gdfs.append(gdf)

    # combine into a single GeoDataFrame
    all_crashes = gpd.GeoDataFrame(
            pd.concat(gdfs, ignore_index=True),
            geometry='geometry',
            crs=TARGET_CRS,
            )

    for col in numeric_fields:
        all_crashes[col] = pd.to_numeric(all_crashes[col], errors='coerce').astype('Int64')

    all_crashes.to_parquet(cache_file)

    # save to cache for future runs
    all_crashes.to_parquet(cache_file)

# change 2-digit years to 4-digit years
all_crashes["CrashYr"] += 2000

crash_type_map = {
    "Pedalcyclist": "Bicyclist",
}

all_crashes["TypeOfFirstCrash"] = (
    all_crashes["TypeOfFirstCrash"].str.strip().replace(crash_type_map)
)

# define crash types
vuln_crash_type = ['Pedestrian', 'Bicyclist']

# filter to just crashes with vulnerable road users
vuln_crashes = all_crashes[all_crashes["TypeOfFirstCrash"].isin(vuln_crash_type)].copy()

