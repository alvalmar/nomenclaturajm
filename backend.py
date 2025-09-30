
import geopandas
from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from shapely.geometry import Polygon
import pathlib

# --- Configuration ---
BASE_DIR = pathlib.Path(__file__).parent.resolve()
GEOJSON_PATH_CALLES = BASE_DIR / "layers" / "calles.geojson"
GEOJSON_PATH_NUMEROS = BASE_DIR / "layers" / "Numeros oficiales.geojson"

# --- Globals ---
gdf_calles = None
gdf_numeros = None

# --- FastAPI App ---
app = FastAPI()

@app.on_event("startup")
def startup_event():
    """On startup, read all GeoJSON files into memory."""
    global gdf_calles, gdf_numeros
    
    # Load Calles
    print(f"Loading GeoJSON data from: {GEOJSON_PATH_CALLES}")
    try:
        gdf_calles = geopandas.read_file(GEOJSON_PATH_CALLES)
        if gdf_calles.crs is None: gdf_calles.set_crs("EPSG:4326", inplace=True)
        print("Creating spatial index for calles...")
        gdf_calles.sindex
        print("Calles data loaded and indexed successfully.")
    except Exception as e:
        print(f"Error loading calles GeoJSON file: {e}")
        gdf_calles = None

    # Load Numeros
    print(f"Loading GeoJSON data from: {GEOJSON_PATH_NUMEROS}")
    try:
        gdf_numeros = geopandas.read_file(GEOJSON_PATH_NUMEROS)
        if gdf_numeros.crs is None: gdf_numeros.set_crs("EPSG:4326", inplace=True)
        print("Creating spatial index for numeros...")
        gdf_numeros.sindex
        print("Numeros data loaded and indexed successfully.")
    except Exception as e:
        print(f"Error loading numeros GeoJSON file: {e}")
        gdf_numeros = None

@app.get("/calles")
def get_calles_in_bbox(min_lon: float, min_lat: float, max_lon: float, max_lat: float):
    """Returns GeoJSON of features from the 'calles' layer within the bbox."""
    if gdf_calles is None: return Response(content='{"error": "Calles data not loaded"}', media_type="application/json", status_code=500)
    bounding_box = Polygon([(min_lon, min_lat), (max_lon, min_lat), (max_lon, max_lat), (min_lon, max_lat)])
    possible_matches_index = list(gdf_calles.sindex.intersection(bounding_box.bounds))
    possible_matches = gdf_calles.iloc[possible_matches_index]
    precise_matches = possible_matches[possible_matches.intersects(bounding_box)]
    if precise_matches.empty: return Response(content='{"type": "FeatureCollection", "features": []}', media_type="application/json")
    return Response(content=precise_matches.to_json(), media_type="application/json")

@app.get("/numeros")
def get_numeros_in_bbox(min_lon: float, min_lat: float, max_lon: float, max_lat: float):
    """Returns GeoJSON of features from the 'numeros' layer within the bbox."""
    if gdf_numeros is None: return Response(content='{"error": "Numeros data not loaded"}', media_type="application/json", status_code=500)
    bounding_box = Polygon([(min_lon, min_lat), (max_lon, min_lat), (max_lon, max_lat), (min_lon, max_lat)])
    possible_matches_index = list(gdf_numeros.sindex.intersection(bounding_box.bounds))
    possible_matches = gdf_numeros.iloc[possible_matches_index]
    precise_matches = possible_matches[possible_matches.intersects(bounding_box)]
    if precise_matches.empty: return Response(content='{"type": "FeatureCollection", "features": []}', media_type="application/json")
    return Response(content=precise_matches.to_json(), media_type="application/json")

# --- Static Files ---
app.mount("/layers", StaticFiles(directory=BASE_DIR / "layers"), name="layers")

@app.get("/")
def read_root():
    """Serve the main index.html file."""
    return FileResponse(BASE_DIR / 'index.html')

