# Pins the package's *time-dependent* orderability: a future withdrawal date means
# the pack is scheduled to be withdrawn but is still orderable today. These caught the
# boolean model that conflated scheduled with withdrawn (see explore_packages.ipynb).
from datetime import date, timedelta

from mediatrack_api.catalog.models import Package, PackageStatus


def _package(withdrawal_date: date | None) -> Package:
    return Package(
        nplpackid="00000000000099",
        nplid="00000000000001",
        pack_text="Blister, 20 tabletter",
        withdrawal_date=withdrawal_date,
    )


def test_future_withdrawal_is_scheduled_and_orderable() -> None:
    pkg = _package(date.today() + timedelta(days=30))
    assert pkg.status is PackageStatus.SCHEDULED
    assert pkg.orderable is True


def test_past_withdrawal_is_withdrawn_and_not_orderable() -> None:
    pkg = _package(date.today() - timedelta(days=1))
    assert pkg.status is PackageStatus.WITHDRAWN
    assert pkg.orderable is False


def test_no_withdrawal_date_is_active_and_orderable() -> None:
    pkg = _package(None)
    assert pkg.status is PackageStatus.ACTIVE
    assert pkg.orderable is True
