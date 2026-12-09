## Evanston Pedestrian and Bike crashes

These `evanston_crashes_IDOT.qmd` ingests data from IDOT and generate a website that has a map and bar graph

To run:
- Download all the IDOT crash data as GeoJSONs and save them in a `data/IDOT_crashes` directory
  - 2025: https://gis-idot.opendata.arcgis.com/datasets/IDOT::crashes-2025
  - 2024: https://gis-idot.opendata.arcgis.com/datasets/IDOT::crashes-2024
  - 2023: https://gis-idot.opendata.arcgis.com/datasets/IDOT::crashes-2023
  - 2022: https://gis-idot.opendata.arcgis.com/datasets/IDOT::crashes-2022
  - 2021: https://gis-idot.opendata.arcgis.com/datasets/IDOT::crashes-2021
  - 2020: https://gis-idot.opendata.arcgis.com/datasets/IDOT::crashes-2020
  - 2019: https://gis-idot.opendata.arcgis.com/datasets/IDOT::crashes-2019
  - 2018: https://gis-idot.opendata.arcgis.com/datasets/IDOT::crashes-2018
  - 2017: https://gis-idot.opendata.arcgis.com/datasets/IDOT::crashes-2017
  - 2016: https://gis-idot.opendata.arcgis.com/datasets/IDOT::crashes-2016
  - 2015: https://gis-idot.opendata.arcgis.com/datasets/IDOT::crashes-2015
  - 2014: https://gis-idot.opendata.arcgis.com/datasets/IDOT::crashes-2014
- Download the Evanston city boundary geometry as a GeoJSON and save it as `data/evanston_boundary.geojson`
  - https://data.cityofevanston.org/maps/5c93d52c04f540bfa7a7b514d18f2961
- Download the Evanston ward boundary geometry as a GeoJSON and save it as `data/Wards.geojson`
  - https://data.cityofevanston.org/datasets/ed7701eaa7cd4d898a8884d02eeb15e6
- Download the school locations as a kml file and save it as `data/2025-26 Elementary School Boundaries.kmz`
  - https://www.google.com/maps/d/viewer?hl=en&mid=1mvqxAi6H-pWrBpdD5QwbeWJKPYCl8p9l
- Render evanston_crashes_IDOT.qmd

The first time this runs, it loads and filters the data and will take a few minutes. It then saves a cache (`data/idot_evanston_crashes.parquet`) of that data and will be faster on subsequent renders. Remove the cache file and rerun if you want to update the data.
