# The substance link: a medication points at one substance (or none). Confirms the
# nullable foreign key resolves both ways. See notebooks/explore_substances.ipynb.
from sqlalchemy.ext.asyncio import AsyncSession

from mediatrack_api.catalog.models import Medication, Substance


async def test_medication_links_to_its_substance(session: AsyncSession) -> None:
    alvedon = await session.get(Medication, "00000000000001")
    assert alvedon is not None
    assert alvedon.substance_mpa_id == "MPA1000000000001"

    substance = await session.get(Substance, alvedon.substance_mpa_id)
    assert substance is not None
    assert substance.name_sv == "Paracetamol"


async def test_medication_without_substance_is_null(session: AsyncSession) -> None:
    furix = await session.get(Medication, "00000000000003")
    assert furix is not None
    assert furix.substance_mpa_id is None
