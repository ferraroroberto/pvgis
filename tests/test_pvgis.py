"""Unit tests for src/pvgis.py — the PVcalc response parser.

The HTTP call is stubbed so the suite is offline and deterministic; the
fixture mirrors the real v5_3 ``PVcalc`` JSON shape (totals.fixed,
monthly.fixed, inputs.location).
"""

from __future__ import annotations

import json

import pytest

from src import pvgis, safe_outbound

_FAKE_RESPONSE = {
    "inputs": {"location": {"latitude": 40.4, "longitude": -3.7, "elevation": 603}},
    "outputs": {
        "totals": {
            "fixed": {
                "E_d": 17.74,
                "E_m": 539.65,
                "E_y": 6475.78,
                "H(i)_y": 2093.1,
                "l_total": -22.65,
            }
        },
        "monthly": {
            "fixed": [
                {"month": i, "E_m": 400.0 + i, "H(i)_m": 100.0 + i}
                for i in range(1, 13)
            ]
        },
    },
}


def _fake_fetch(payload: dict, status: int = 200):
    """Stand in for ``safe_outbound.fetch`` so no request leaves the test."""

    def fetch(url: str, **_kwargs: object) -> safe_outbound.Response:
        return safe_outbound.Response(
            status=status,
            headers={},
            body=json.dumps(payload).encode("utf-8"),
            url=url,
        )

    return fetch


def test_estimate_parses_totals_and_months(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pvgis.safe_outbound, "fetch", _fake_fetch(_FAKE_RESPONSE))

    result = pvgis.estimate(lat=40.4, lon=-3.7, peakpower=4.0)

    assert result.yearly_energy_kwh == pytest.approx(6475.78)
    assert result.elevation_m == pytest.approx(603)
    assert len(result.monthly) == 12
    assert result.monthly[0].month == 1
    assert result.monthly[0].name == "Jan"
    assert result.monthly[11].name == "Dec"
    assert result.monthly[5].energy_kwh == pytest.approx(406.0)


def test_estimate_raises_on_http_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pvgis.safe_outbound, "fetch", _fake_fetch({}, status=400))

    with pytest.raises(pvgis.PVGISHTTPError):
        pvgis.estimate(lat=999.0, lon=999.0, peakpower=4.0)
