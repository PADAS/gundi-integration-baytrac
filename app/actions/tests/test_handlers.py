import os
from datetime import datetime, timezone

import pytest

from app.actions import handlers
from app.actions.baytrac_client import BaytracDeviceStatus, BaytracRoutePoint
from app.actions.configurations import PullHistoricalObservationsConfiguration, PullObservationsConfiguration


def _device():
    return BaytracDeviceStatus(
        imei="123456789012345",
        dt_tracker=datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc),
        lat=-1.28,
        lng=36.82,
        altitude=1600,
        angle=90,
        speed=40,
        name="Unit 7",
        device="FMB920",
        model="Hilux",
        vin="VIN123",
        odometer=1000.5,
    )


def _route_point():
    return BaytracRoutePoint(
        imei="123456789012345",
        dt_tracker=datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc),
        lat=-1.29,
        lng=36.81,
        altitude=1600,
        angle=45,
        speed=30,
    )


def _mock_client(mocker, devices=None, points=None):
    client = mocker.MagicMock()
    client.get_positions_list = mocker.AsyncMock(return_value=devices or [])
    client.get_historical_positions = mocker.AsyncMock(return_value=points or [])
    client_class = mocker.patch.object(handlers, "BaytracClient")
    client_class.return_value.__aenter__ = mocker.AsyncMock(return_value=client)
    client_class.return_value.__aexit__ = mocker.AsyncMock(return_value=False)
    return client


@pytest.mark.parametrize("configured, expected", [(None, "car"), ("", "car"), ("  truck ", "truck")])
def test_pull_config_subject_type_defaults_to_car(configured, expected):
    data = {"token": "secret"}
    if configured is not None:
        data["subject_type"] = configured

    assert PullObservationsConfiguration.parse_obj(data).subject_type == expected


@pytest.mark.asyncio
async def test_pull_observations_sends_the_configured_subject_type(mocker, integration_v2, mock_publish_event):
    mocker.patch("app.services.activity_logger.publish_event", mock_publish_event)
    _mock_client(mocker, devices=[_device()])
    send_observations = mocker.patch.object(handlers, "send_observations_to_gundi", mocker.AsyncMock(return_value=[]))

    await handlers.action_pull_observations(
        integration=integration_v2,
        action_config=PullObservationsConfiguration(token="secret", subject_type="truck"),
    )

    observations = send_observations.await_args.kwargs["observations"]
    assert [o["subject_type"] for o in observations] == ["truck"]


@pytest.mark.asyncio
@pytest.mark.parametrize("configured, expected", [(None, "car"), (" ", "car"), ("truck", "truck")])
async def test_pull_historical_observations_uses_the_live_action_subject_type(
    mocker, integration_v2, mock_publish_event, configured, expected
):
    mocker.patch("app.services.activity_logger.publish_event", mock_publish_event)
    _mock_client(mocker, points=[_route_point()])
    send_observations = mocker.patch.object(handlers, "send_observations_to_gundi", mocker.AsyncMock(return_value=[]))
    pull_config_data = {"token": "secret"}
    if configured is not None:
        pull_config_data["subject_type"] = configured
    mocker.patch.object(
        type(integration_v2),
        "get_action_config",
        lambda self, value: mocker.MagicMock(data=pull_config_data),
    )

    await handlers.action_pull_historical_observations(
        integration=integration_v2,
        action_config=PullHistoricalObservationsConfiguration(imei="123456789012345"),
    )

    observations = send_observations.await_args.kwargs["observations"]
    assert [o["subject_type"] for o in observations] == [expected]


def test_type_description_defaults_to_the_portal_text():
    from app import settings

    if os.environ.get("INTEGRATION_TYPE_DESCRIPTION") is not None:
        pytest.skip("INTEGRATION_TYPE_DESCRIPTION is set in this environment")
    assert settings.INTEGRATION_TYPE_DESCRIPTION == "Response vehicle locations and route history from Baytrac."
