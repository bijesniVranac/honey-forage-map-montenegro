"""Read only the Montenegro window of the CGLS-LC100 2019 forest type layer (100 m, CC BY 4.0, Zenodo 3939050).

Used to separate conifer from broadleaf forest while CORINE is unavailable. Run with QGIS Python.
"""
from pathlib import Path
from osgeo import gdal
import numpy as np
gdal.UseExceptions()
gdal.SetConfigOption("GDAL_HTTP_USERAGENT", "honey-gis-download/1.0")
gdal.SetConfigOption("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")
gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
URL = "/vsicurl/https://zenodo.org/records/3939050/files/PROBAV_LC100_global_v3.0.1_2019-nrt_Forest-Type-layer_EPSG-4326.tif"
out = Path(__file__).resolve().parents[1] / "data/raw/cgls/forest_type_2019.tif"
out.parent.mkdir(parents=True, exist_ok=True)
gdal.Translate(str(out), URL, projWin=[18.3, 43.7, 20.5, 41.7], creationOptions=["COMPRESS=DEFLATE"])
a = gdal.Open(str(out)).ReadAsArray()
print(a.shape, dict(zip(*np.unique(a, return_counts=True))))
