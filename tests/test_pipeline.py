import io
import json
import os
import shutil
import sys
import zipfile
from datetime import date, datetime

import geopandas as gpd
import numpy as np
import pytest
import requests
from shapely.geometry import box

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import icechart_caching as ic

PING = "https://status.example/heartbeat/key"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

THEME_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Themes xmlns="http://www.deegree.org/themes/standard"
        xmlns:d="http://www.deegree.org/metadata/description">
  <Theme><Identifier>icechart</Identifier><d:Abstract>old</d:Abstract></Theme>
  <Theme><Identifier>other</Identifier><d:Abstract>keep</d:Abstract></Theme>
</Themes>
"""


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    """Run from an empty directory, like the job runs from its app directory."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


class FakeResponse:
    def __init__(self, content=b"", status=200):
        self.content = content
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error")

    def iter_content(self, chunk_size):
        for i in range(0, len(self.content), chunk_size):
            yield self.content[i : i + chunk_size]


def zip_bytes(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def shapefile_files(gdf, stem):
    """{name: bytes} of a shapefile written by geopandas, for a fake download."""
    folder = os.path.join(os.getcwd(), "_build")
    os.makedirs(folder, exist_ok=True)
    gdf.to_file(os.path.join(folder, f"{stem}.shp"))
    out = {}
    for name in os.listdir(folder):
        with open(os.path.join(folder, name), "rb") as f:
            out[name] = f.read()
    shutil.rmtree(folder)
    return out


def icechart():
    return gpd.GeoDataFrame(
        {"NIS_CLASS": ["Fast Ice", "Open Water", "Close Drift Ice"]},
        geometry=[box(10, 76, 12, 78), box(12, 76, 14, 78), box(30, 79, 40, 85)],
        crs="EPSG:4326",
    )


def land(crs=3857):
    """Land west of 11E, in another CRS by default to exercise the reprojection. It
    overlaps the chart on three sides, so reprojection rounding leaves no sliver."""
    land = gpd.GeoDataFrame(geometry=[box(9, 75, 11, 79)], crs="EPSG:4326")
    return land.to_crs(crs)


# --- downloads ----------------------------------------------------------------------


def test_land_contour_is_downloaded_once(workdir, monkeypatch):
    files = {
        f"S250_SHP/{k}": v for k, v in shapefile_files(land(), "S250_Land_f").items()
    }
    calls = []
    monkeypatch.setattr(
        ic.requests,
        "get",
        lambda url, stream: calls.append(url) or FakeResponse(zip_bytes(files)),
    )

    path = ic.get_land_contour()

    assert path == os.path.join(ic.PATH_LANDCONTOUR_DATA, "S250_SHP/S250_Land_f.shp")
    assert os.path.isfile(path)
    assert not os.path.exists(ic.ZIP_FILE_PATH)  # the archive is removed
    assert ic.get_land_contour() == path
    assert calls == [ic.S250_ZIP_URL]  # the second call used the extracted copy


def test_land_contour_download_error_is_raised(workdir, monkeypatch):
    monkeypatch.setattr(
        ic.requests, "get", lambda url, stream: FakeResponse(status=503)
    )
    with pytest.raises(requests.HTTPError):
        ic.get_land_contour()


def test_latest_icechart_is_extracted(workdir, monkeypatch):
    files = shapefile_files(icechart(), "NIS_arctic")
    monkeypatch.setattr(
        ic.requests, "get", lambda url, stream: FakeResponse(zip_bytes(files))
    )
    path = ic.get_latest_icechart()
    assert path == os.path.join(ic.PATH_ICECHART_DATA, "NIS_arctic.shp")
    assert len(gpd.read_file(path)) == 3
    assert not os.path.exists(
        os.path.join(ic.PATH_ICECHART_DATA, "NIS_arctic_latest.zip")
    )


def test_latest_icechart_without_shapefile_fails(workdir, monkeypatch):
    archive = zip_bytes({"readme.txt": "no chart today"})
    monkeypatch.setattr(ic.requests, "get", lambda url, stream: FakeResponse(archive))
    with pytest.raises(FileNotFoundError, match="No shapefile"):
        ic.get_latest_icechart()


# --- clipping -----------------------------------------------------------------------


def write_chart(folder, pubdate="20261007", land_crs=3857):
    folder.mkdir(exist_ok=True)
    chart = folder / "chart.shp"
    icechart().to_file(chart)
    land(land_crs).to_file(folder / "land.shp")
    if pubdate:
        (folder / "chart.xml").write_text(
            f"<metadata><idinfo><citation><pubdate>{pubdate}</pubdate></citation></idinfo></metadata>"
        )
    return str(chart), str(folder / "land.shp")


def test_clip_removes_open_water_land_and_outside_of_svalbard(tmp_path):
    chart, land_path = write_chart(tmp_path / "in")

    gdf, pubdate = ic.clip_land_area(chart, land_path)

    assert pubdate == datetime(2026, 10, 7)
    assert set(gdf["NIS_CLASS"]) == {"Fast Ice", "Close Drift Ice"}
    assert set(gdf["pubtime"]) == {"07.10.2026"}
    fast = gdf[gdf["NIS_CLASS"] == "Fast Ice"].geometry.iloc[0]
    assert fast.bounds == pytest.approx((11, 76, 12, 78))  # land part removed
    drift = gdf[gdf["NIS_CLASS"] == "Close Drift Ice"].geometry.iloc[0]
    assert drift.bounds == pytest.approx((30, 79, 36, 81))  # clipped to the bbox


def test_clip_without_metadata_has_no_pubdate(tmp_path):
    chart, land_path = write_chart(tmp_path / "in", pubdate=None, land_crs=4326)
    gdf, pubdate = ic.clip_land_area(chart, land_path)
    assert np.isnan(pubdate)
    assert "pubtime" not in gdf


def test_clip_unreadable_chart_is_raised(tmp_path):
    (tmp_path / "chart.shp").write_text("not a shapefile")
    with pytest.raises((OSError, RuntimeError, ValueError)):
        ic.clip_land_area(str(tmp_path / "chart.shp"), str(tmp_path / "chart.shp"))


# --- Deegree helpers (kept for the WMS theme) -----------------------------------------


@pytest.fixture
def deegree(monkeypatch):
    """Deegree settings set; requests.get answers `status` (or raises it) and records calls."""
    monkeypatch.setenv("SWI-DEEGREE-URL", "https://deegree.example")
    monkeypatch.setenv("SWI_DEEGREE_REST_API_KEY", "key")
    calls = []

    def answer(status):
        def get(url, params):
            calls.append((url, params))
            if isinstance(status, Exception):
                raise status
            return FakeResponse(status=status)

        monkeypatch.setattr(ic.requests, "get", get)
        return calls

    return answer


@pytest.mark.parametrize(
    "status, result",
    [(200, 200), (401, 401), (requests.ConnectionError("down"), -1)],
    ids=["ok", "refused", "unreachable"],
)
def test_trigger_reload(deegree, status, result):
    calls = deegree(status)
    assert ic.trigger_reload() == result
    assert calls == [
        ("https://deegree.example/deegree-webservices/config/update", {"token": "key"})
    ]


def test_trigger_reload_needs_its_settings(monkeypatch):
    monkeypatch.delenv("SWI-DEEGREE-URL", raising=False)
    monkeypatch.setenv("SWI_DEEGREE_REST_API_KEY", "k")
    assert ic.trigger_reload() == -1


def test_update_theme_abstract(tmp_path):
    path = tmp_path / "theme.xml"
    path.write_text(THEME_XML)
    assert (
        ic.update_theme_wms_xml(
            str(path), datetime(2026, 10, 7), datetime(2026, 10, 7, 9, 30)
        )
        == 200
    )
    text = path.read_text(encoding="utf-8")
    assert "published on 2026-10-07 and fetched on 2026-10-07 09:30:00" in text
    assert "keep" in text


def test_update_theme_without_abstract_changes_nothing(tmp_path):
    path = tmp_path / "theme.xml"
    path.write_text(THEME_XML.replace("<d:Abstract>old</d:Abstract>", ""))
    assert (
        ic.update_theme_wms_xml(str(path), datetime(2026, 10, 7), datetime(2026, 10, 7))
        == 200
    )
    assert "fetched on" not in path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "content, pubdate",
    [
        ("<broken", datetime(2026, 1, 1)),
        (None, datetime(2026, 1, 1)),
        (THEME_XML, None),
    ],
    ids=["parse-error", "missing-file", "bad-date"],
)
def test_update_theme_errors(tmp_path, content, pubdate):
    path = tmp_path / "theme.xml"
    if content is not None:
        path.write_text(content)
    assert ic.update_theme_wms_xml(str(path), pubdate, datetime(2026, 1, 1)) == -1


# --- legend failures ----------------------------------------------------------------


def test_legend_html_into_a_missing_directory_fails(tmp_path):
    with pytest.raises(OSError):
        ic.create_legend_html(
            str(tmp_path / "no" / "legend.html"), datetime.now(), datetime.now()
        )


def test_legend_json_failure_leaves_no_temp_file(tmp_path, monkeypatch):
    def boom(*args, **kwargs):
        raise ValueError("cannot serialise")

    monkeypatch.setattr(ic.json, "dump", boom)
    with pytest.raises(ValueError):
        ic.create_legend_json(
            str(tmp_path / "legend.json"), datetime.now(), datetime.now()
        )
    assert list(tmp_path.iterdir()) == []


# --- main ---------------------------------------------------------------------------


class FixedDatetime(datetime):
    today_value = datetime(2026, 10, 7, 9, 0)  # a Wednesday

    @classmethod
    def now(cls, tz=None):
        return cls.today_value if tz is None else cls.today_value.replace(tzinfo=tz)


@pytest.fixture
def job(workdir, monkeypatch):
    shutil.copy(os.path.join(REPO, "mapnik_map_file.xml"), workdir)
    os.makedirs("export")
    gdf = icechart().iloc[:1]
    state = {"pubdate": datetime(2026, 10, 7), "calls": []}
    monkeypatch.setattr(ic, "get_latest_icechart", lambda: "chart.shp")
    monkeypatch.setattr(ic, "get_land_contour", lambda: "land.shp")
    monkeypatch.setattr(ic, "clip_land_area", lambda a, b: (gdf, state["pubdate"]))
    monkeypatch.setattr(ic, "datetime", FixedDatetime)

    def call(url, data=None, **kwargs):
        state["calls"].append(url)
        state["log"] = data
        return FakeResponse(status=200)

    monkeypatch.setattr(ic.requests, "get", call)
    monkeypatch.setattr(ic.requests, "post", call)
    monkeypatch.setenv("SWI_SEAICE_MONITORING_ENDPOINT", PING)
    for var in ("SWI-SEAICE-LAYER-FILE-NAME", "SWI-SEAICE-LAYER-LEGEND-FILE-NAME"):
        monkeypatch.delenv(var, raising=False)
    os.makedirs(ic.PATH_ICECHART_DATA)
    return state


def test_main_exports_layer_legends_and_reload_trigger(job, workdir):
    ic.main()

    assert len(gpd.read_file(workdir / "export" / "latest_seaice" / "latest.shp")) == 1
    assert (workdir / "export" / "latest_seaice" / "latest.xml").exists()
    legend = json.loads(
        (workdir / "metadata" / "met_icechart" / "legend.json").read_text()
    )
    assert legend["published"] == "2026-10-07T15:00:00Z"  # charts are valid from 15 UTC
    assert (workdir / "metadata" / "met_icechart" / "legend.html").exists()
    assert (workdir / "export" / "reload.trigger").exists()
    assert not os.path.exists(ic.PATH_ICECHART_DATA)  # download folder cleaned up
    assert job["calls"] == [f"{PING}/start", PING]


def test_main_custom_names(job, workdir, monkeypatch):
    monkeypatch.setenv("SWI-SEAICE-LAYER-FILE-NAME", "seaice")
    monkeypatch.setenv(
        "SWI-SEAICE-LAYER-LEGEND-FILE-NAME", str(workdir / "legends" / "ice.html")
    )
    ic.main()
    assert (workdir / "export" / "latest_seaice" / "seaice.shp").exists()
    assert (workdir / "legends" / "ice.json").exists()


@pytest.mark.parametrize(
    ("now", "due"),
    [
        (datetime(2026, 10, 7, 14, 59), date(2026, 10, 6)),  # Wednesday, not out yet
        (datetime(2026, 10, 7, 15, 0), date(2026, 10, 7)),
        (datetime(2026, 10, 10, 16, 0), date(2026, 10, 9)),  # Saturday: Friday's
        (datetime(2026, 10, 11, 9, 0), date(2026, 10, 9)),  # Sunday
        (datetime(2026, 10, 12, 9, 0), date(2026, 10, 9)),  # Monday morning
        (datetime(2026, 10, 12, 15, 0), date(2026, 10, 12)),
    ],
)
def test_latest_chart_due(now, due):
    assert ic.latest_chart_due(now) == due


def test_main_publishes_an_old_chart_but_reports_a_failure(job, workdir, monkeypatch):
    monkeypatch.setattr(FixedDatetime, "today_value", datetime(2026, 10, 7, 16))
    job["pubdate"] = datetime(2026, 10, 6)
    ic.main()
    assert (workdir / "export" / "reload.trigger").exists()
    assert job["calls"] == [f"{PING}/start", f"{PING}/fail"]
    assert job["log"] == b"The latest chart is from 2026-10-06, expected 2026-10-07"


def test_main_accepts_yesterdays_chart_before_todays_is_out(job):
    job["pubdate"] = datetime(2026, 10, 6)
    ic.main()
    assert job["calls"] == [f"{PING}/start", PING]


def test_main_publishes_while_the_monitoring_service_is_down(job, workdir, monkeypatch):
    def down(url, **kwargs):
        raise requests.ConnectionError("monitoring down")

    monkeypatch.setattr(ic.requests, "get", down)
    ic.main()
    assert (workdir / "export" / "reload.trigger").exists()


def test_main_without_monitoring_endpoint(job, monkeypatch):
    monkeypatch.delenv("SWI_SEAICE_MONITORING_ENDPOINT")
    ic.main()
    assert job["calls"] == []


def test_main_failure_is_raised(job, monkeypatch):
    def fail():
        raise requests.ConnectionError("cryo.met.no down")

    monkeypatch.setattr(ic, "get_latest_icechart", fail)
    with pytest.raises(requests.ConnectionError):
        ic.main()
    assert job["calls"] == [f"{PING}/start", f"{PING}/fail"]
    assert job["log"] == b"cryo.met.no down"


@pytest.mark.xfail(
    strict=True,
    reason="bug: without a pubdate in the chart metadata clip_land_area returns NaN, "
    "and main() fails on NaN + timedelta instead of publishing the layer",
)
def test_main_publishes_a_chart_without_pubdate(job, workdir):
    job["pubdate"] = np.nan
    ic.main()
    assert (workdir / "export" / "reload.trigger").exists()
