from pydantic import BaseModel, ConfigDict


class MedicationRead(BaseModel):
    """A medication as returned by the API — the clinical identity from NPL."""

    model_config = ConfigDict(from_attributes=True)

    nplid: str
    name: str
    atc: str
    form: str
    form_name: str
    strength: str | None
    route: str | None


class MedicationPage(BaseModel):
    """A page of medications together with the total matching the filters."""

    items: list[MedicationRead]
    total: int
    limit: int
    offset: int
