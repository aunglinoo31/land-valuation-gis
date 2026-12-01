// =====================================================================
// 02 — Export the remote-sensing feature rasters ONCE (build time).
// Output: gee_features.tif (10 bands, 30 m, UTM) -> data/layers/gee_features.tif
// The web application never calls GEE: all bands are stored in the backend.
// BAND ORDER MUST MATCH src/meta.py GEE_BANDS:
//  ndvi, ndbi, mndwi, ntl, elevation, slope,
//  builtup_share, tree_share, crop_share, builtup_change
// =====================================================================
// Serdivan İlçe boundary (OpenStreetMap, simplified ~50 m) = data/layers/study_area.geojson
var studyArea = ee.Geometry.Polygon([[[30.2154,40.82074],[30.21756,40.81858],[30.21564,40.81718],[30.21568,40.81644],[30.21701,40.81548],[30.21711,40.81262],[30.21858,40.8104],[30.22178,40.80877],[30.22206,40.80675],[30.22701,40.80364],[30.22456,40.80392],[30.22304,40.80285],[30.22341,40.80229],[30.22087,40.80056],[30.21994,40.79863],[30.21819,40.79805],[30.21896,40.7969],[30.21693,40.79467],[30.21909,40.79061],[30.22664,40.78458],[30.22733,40.78304],[30.22961,40.784],[30.23298,40.78254],[30.23697,40.78283],[30.23787,40.77903],[30.24099,40.77722],[30.24332,40.77399],[30.24346,40.77139],[30.24547,40.76771],[30.24152,40.76212],[30.24464,40.76007],[30.24121,40.75574],[30.24196,40.75565],[30.24328,40.7527],[30.24361,40.74905],[30.24759,40.74683],[30.24904,40.74517],[30.24888,40.74405],[30.25032,40.74404],[30.24982,40.74314],[30.25085,40.742],[30.25185,40.74209],[30.25216,40.73932],[30.25377,40.73975],[30.25427,40.73882],[30.25354,40.73827],[30.25362,40.73523],[30.26214,40.71842],[30.3119,40.71234],[30.31562,40.72668],[30.32198,40.73012],[30.3281,40.73058],[30.33639,40.72919],[30.33839,40.72725],[30.34773,40.726],[30.34867,40.72987],[30.35138,40.73017],[30.35284,40.73177],[30.36107,40.73231],[30.36235,40.73072],[30.36352,40.73287],[30.36649,40.73306],[30.37054,40.73205],[30.37049,40.73381],[30.37501,40.73488],[30.37404,40.74108],[30.3771,40.74828],[30.37548,40.75336],[30.3757,40.75555],[30.38167,40.76555],[30.38619,40.76859],[30.38692,40.77325],[30.38537,40.77434],[30.38449,40.77618],[30.38171,40.77711],[30.37702,40.78022],[30.36404,40.80682],[30.34405,40.83482],[30.34182,40.83546],[30.33892,40.83435],[30.33623,40.83136],[30.33213,40.83075],[30.32946,40.82767],[30.32892,40.82229],[30.31899,40.81892],[30.31263,40.81836],[30.30285,40.81417],[30.30281,40.81924],[30.30178,40.81927],[30.30256,40.8187],[30.30251,40.81707],[30.30173,40.81684],[30.2982,40.81749],[30.29421,40.81714],[30.28386,40.81461],[30.28109,40.81574],[30.28102,40.81246],[30.27992,40.80979],[30.27772,40.80964],[30.27414,40.81275],[30.27153,40.8123],[30.26616,40.81756],[30.26563,40.8174],[30.26609,40.8166],[30.26502,40.81605],[30.26581,40.81422],[30.26518,40.81248],[30.26749,40.81095],[30.26354,40.80889],[30.2603,40.80878],[30.25906,40.8077],[30.25387,40.807],[30.25287,40.80834],[30.25142,40.80689],[30.2483,40.80863],[30.24883,40.80932],[30.24569,40.8104],[30.24647,40.81094],[30.24566,40.81205],[30.24737,40.81417],[30.24699,40.81493],[30.24869,40.81619],[30.25042,40.81921],[30.25549,40.82089],[30.25406,40.82194],[30.2556,40.82278],[30.25776,40.82191],[30.26155,40.82257],[30.26195,40.82457],[30.26324,40.82587],[30.25917,40.8276],[30.25715,40.83171],[30.25721,40.83381],[30.25546,40.83402],[30.25618,40.84082],[30.25709,40.84188],[30.263,40.84097],[30.2648,40.84213],[30.26669,40.84217],[30.26699,40.84297],[30.26605,40.84284],[30.2613,40.84687],[30.25608,40.84976],[30.25706,40.84779],[30.25688,40.84561],[30.25505,40.84582],[30.25549,40.84702],[30.25313,40.84749],[30.24815,40.84449],[30.24483,40.84573],[30.24362,40.84474],[30.24042,40.84584],[30.2387,40.84446],[30.23757,40.84526],[30.23804,40.84629],[30.23131,40.84836],[30.2299,40.84749],[30.22907,40.8478],[30.23012,40.84209],[30.22974,40.83816],[30.22689,40.83469],[30.22687,40.83678],[30.22499,40.8367],[30.22381,40.832],[30.22133,40.83006],[30.22074,40.82791],[30.21723,40.8277],[30.21671,40.82366],[30.21758,40.82173],[30.2154,40.82074]]]);
var region = studyArea.buffer(2000).bounds();   // 2 km margin for buffers & distances
var CRS = 'EPSG:32636';                           // = config.yaml crs_projected
var SCALE = 30;                                   // = config.yaml grid_res_m

var s2Start = '2026-06-01', s2End = '2026-09-30'; // = config.yaml features.gee
var viirsYear = 2025;

// --- Sentinel-2 cloud-masked median composite (SCL mask) ---------------
function maskS2(img) {
  var scl = img.select('SCL');
  var ok = scl.neq(3).and(scl.neq(8)).and(scl.neq(9)).and(scl.neq(10)).and(scl.neq(11));
  return img.updateMask(ok).divide(10000);
}
var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(region).filterDate(s2Start, s2End)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 40))
  .map(maskS2).median();
var ndvi  = s2.normalizedDifference(['B8', 'B4']).rename('ndvi');
var ndbi  = s2.normalizedDifference(['B11', 'B8']).rename('ndbi');
var mndwi = s2.normalizedDifference(['B3', 'B11']).rename('mndwi');

// --- VIIRS night-time lights (annual mean of monthly composites) -------
var ntl = ee.ImageCollection('NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG')
  .filterDate(viirsYear + '-01-01', (viirsYear + 1) + '-01-01')
  .select('avg_rad').mean().rename('ntl');

// --- Terrain (SRTM 30 m) ----------------------------------------------
var dem = ee.Image('USGS/SRTMGL1_003');
var elevation = dem.rename('elevation');
var slope = ee.Terrain.slope(dem).rename('slope');

// --- ESA WorldCover 2021 shares (10 m binary -> mean at 30 m) -----------
var wc = ee.ImageCollection('ESA/WorldCover/v200').first();
var builtup = wc.eq(50).rename('builtup_share');
var tree    = wc.eq(10).rename('tree_share');
var crop    = wc.eq(40).rename('crop_share');

// --- GHSL built-up surface change 2000 -> 2020 (urban growth) ----------
var ghs = ee.ImageCollection('JRC/GHSL/P2023A/GHS_BUILT_S');
var b2000 = ghs.filterDate('2000-01-01', '2001-01-01').first().select('built_surface');
var b2020 = ghs.filterDate('2020-01-01', '2021-01-01').first().select('built_surface');
var bchg = b2020.subtract(b2000).rename('builtup_change');

// shares are averaged when aggregating 10 m -> 30 m
function agg(img) {
  return img.reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 1024})
            .reproject({crs: CRS, scale: SCALE});
}

var stack = ee.Image.cat([
  ndvi, ndbi, mndwi, ntl, elevation, slope,
  agg(builtup), agg(tree), agg(crop), bchg
]).toFloat().clip(region);

print('Bands (order matters):', stack.bandNames());
Map.centerObject(studyArea, 12);
Map.addLayer(stack.select('ndvi'), {min: -0.2, max: 0.8, palette: ['brown', 'yellow', 'green']}, 'NDVI');
Map.addLayer(stack.select('ntl'), {min: 0, max: 40}, 'VIIRS');

Export.image.toDrive({
  image: stack,
  description: 'gee_features',
  fileNamePrefix: 'gee_features',
  region: region, crs: CRS, scale: SCALE,
  maxPixels: 1e11, fileFormat: 'GeoTIFF'
});
// After the export: download from Google Drive and save as
//   data/layers/gee_features.tif
// Record the export date in the report (feature dates are listed in data_dictionary.md).
