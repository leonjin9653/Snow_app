from pydantic import BaseModel


class Resort(BaseModel):
    slug: str
    name: str
    latitude: float
    longitude: float
    website_url: str | None