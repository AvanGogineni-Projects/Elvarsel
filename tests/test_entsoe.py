import pandas as pd

from elvarsel.ingest import entsoe_client


def test_trim_drops_end_boundary_and_dedups():
    end = pd.Timestamp("2026-11-05T23:00:00Z")  # exclusive UTC end
    times = pd.to_datetime(
        [
            "2026-11-05T22:00:00Z",
            "2026-11-05T22:00:00Z",  # duplicate same (metric, time)
            "2026-11-05T23:00:00Z",  # boundary -> dropped
        ],
        utc=True,
    )
    df = pd.DataFrame(
        {"time_start": times, "zone": "SE3", "metric": "load_mw", "value": [1.0, 1.0, 2.0]}
    )
    out = entsoe_client._trim(df, end)
    assert len(out) == 1
    assert out["time_start"].iloc[0] == pd.Timestamp("2026-11-05T22:00:00Z")


def test_fundamentals_fetch_only_the_load_forecast(monkeypatch):
    start = pd.Timestamp("2026-11-05", tz="Europe/Stockholm")
    end = start + pd.Timedelta(days=1)

    class Client:  # no wind/solar method, so asking for them would fail
        def query_load_forecast(self, area, start, end):
            idx = pd.date_range(start, end, freq="1h")  # ENTSO-E includes the end boundary
            return pd.DataFrame({"Forecasted Load": 5000.0}, index=idx)

    monkeypatch.setattr(entsoe_client, "_client", Client)
    out = entsoe_client.fetch_fundamentals_range("SE3", start, end)
    assert len(out) == 24 and set(out["metric"]) == {"load_forecast_mw"} and (out["value"] == 5000.0).all()
