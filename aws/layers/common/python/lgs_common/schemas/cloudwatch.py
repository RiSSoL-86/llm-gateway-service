from pydantic import BaseModel


class MetricQuery(BaseModel):
    """One statistic of one metric, its values come back under the id."""

    id: str
    namespace: str
    name: str
    dimensions: dict[str, str]
    stat: str
