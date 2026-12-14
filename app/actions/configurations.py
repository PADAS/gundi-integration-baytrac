from typing import Optional
from pydantic import Field, HttpUrl, SecretStr, validator

from app.actions.core import PullActionConfiguration, ExecutableActionMixin


# The subject type Baytrac positions have always carried.
DEFAULT_SUBJECT_TYPE = "car"


class PullObservationsConfiguration(ExecutableActionMixin, PullActionConfiguration):
    endpoint: HttpUrl = Field(
        "https://advantage.baytrac.co.za/api/api.php",
        description="Base URL of the Baytrac API.",
    )
    token: SecretStr = Field(
        ...,
        description="Secret API key. Obtain this from Baytrac.",
    )
    filter_invalid_gps: bool = Field(
        True,
        description="If enabled, positions with an invalid GPS fix (loc_valid != 1) are excluded.",
    )
    subject_type: str = Field(
        DEFAULT_SUBJECT_TYPE,
        title="Subject type",
        description=(
            "The EarthRanger subject type given to vehicles seen for the first time, for example car "
            "or truck. Defaults to car. Vehicles already in EarthRanger keep their type."
        ),
    )

    @validator("subject_type", pre=True)
    def _blank_subject_type_is_the_default(cls, value):
        if isinstance(value, str):
            value = value.strip()
        return value or DEFAULT_SUBJECT_TYPE


class PullHistoricalObservationsConfiguration(ExecutableActionMixin, PullActionConfiguration):
    hours: int = Field(
        1,
        description="Number of hours of historical data to fetch per device.",
        ge=1,
        le=48,
    )
    end_hours_ago: int = Field(
        0,
        description="End of the time window, expressed as hours before now. Default 0 means now.",
        ge=0,
    )
    imei: Optional[str] = Field(
        None,
        description="If set, only fetch historical data for this specific device IMEI.",
    )
