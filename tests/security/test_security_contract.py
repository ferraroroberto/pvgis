"""Remote-control security contract for this app.

The only outbound fetch is the PVGIS ``PVcalc`` call in ``src/pvgis.py``, routed through
``src/safe_outbound.py``. The app has no webhook route and no WebSocket ticket, so the replay and
single-use-ticket contract checks do not apply. Contract: docs/security-ratchet.md
("Safe remote control"); the checks: tests/security/_security_contract.py.
"""

from __future__ import annotations

import pytest

from src import pvgis
from src.safe_outbound import OutboundRefused, fetch
from tests.security._security_contract import assert_redirect_to_metadata_refused


def test_a_redirect_to_the_metadata_address_is_refused() -> None:
    assert_redirect_to_metadata_refused(
        lambda url: fetch(url, allow_loopback=True), refused=OutboundRefused
    )


def test_the_pvgis_call_refuses_a_non_public_base_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pvgis, "PVGIS_API_BASE", "http://127.0.0.1:9/api")

    with pytest.raises(OutboundRefused):
        pvgis.estimate(lat=40.4, lon=-3.7, peakpower=4.0)
