import pytest

from CybleIncidentManagement import API_PREFIX, Client
from CybleIncidentManagement import test_module as check_connection  # not named test_* so pytest does not collect it

BASE_URL = "https://bifrost.example.com"
INCIDENTS_URL = BASE_URL + API_PREFIX + "/incidents"


@pytest.fixture
def client():
    return Client(base_url=BASE_URL + "/", api_key="key", verify=False, proxy=False)


def test_list_incidents_sends_body_and_key(client, requests_mock):
    """Given a where/select, list_incidents POSTs them with paging and the API key as Bearer."""
    requests_mock.post(INCIDENTS_URL, json={"success": True, "data": {"incidents": []}})

    client.list_incidents(where={"AND": []}, select={"incidentInfo": {"id": True}}, skip=5, take=2)

    request = requests_mock.last_request
    assert request.headers["Authorization"] == "Bearer key"
    assert request.json() == {"where": {"AND": []}, "select": {"incidentInfo": {"id": True}}, "skip": 5, "take": 2}


def test_test_module_ok(client, requests_mock):
    requests_mock.post(INCIDENTS_URL, json={"success": True, "data": {"incidents": []}})

    assert check_connection(client) == "ok"
    assert requests_mock.last_request.json()["take"] == 1


@pytest.mark.parametrize(
    "status, message",
    [
        (401, "Authorization error: check the API key."),
        (403, "The API key does not have access to the Incident Management service."),
    ],
)
def test_test_module_auth_errors(client, requests_mock, status, message):
    requests_mock.post(INCIDENTS_URL, status_code=status, json={"error": {"statusCode": status}})

    assert check_connection(client) == message


def test_test_module_other_error_raises(client, requests_mock):
    requests_mock.post(INCIDENTS_URL, status_code=500, json={"error": {"statusCode": 500}})

    with pytest.raises(Exception):
        check_connection(client)


# ---------- read and write commands ----------

from CybleIncidentManagement import (  # noqa: E402
    create_incident_command,
    get_incident_command,
    list_incident_alerts_command,
    list_incidents_command,
    update_incident_status_command,
)

API = BASE_URL + API_PREFIX
INFO = {
    "id": "CY0001",
    "title": "Leaked credentials",
    "status": "PUBLISHED",
    "severity": "HIGH",
    "alert_ids": ["a1", "a2"],
    "created_at": "2026-10-30T06:46:58.457Z",
}
ALERTS_INFO = {"alertsServicesDistribution": {"leaked_credentials": 2}, "alertsTypesDistribution": {"darkweb_intelligence": 2}}
# Shape returned by staging: incidents is a list of {"<incident id>": {...}}.
LIST_RESPONSE = {
    "success": True,
    "data": {
        "pagination": {"totalIncidentsCount": 29, "skip": 0, "limit": 50},
        "incidents": [{"CY0001": {"incidentInfo": INFO, "incidentAlertsInfo": ALERTS_INFO}}],
    },
}


def test_list_incidents_command_flattens_and_filters(client, requests_mock):
    requests_mock.post(API + "/incidents", json=LIST_RESPONSE)

    result = list_incidents_command(
        client,
        {
            "status": "published,in_progress",
            "severity": "HIGH",
            "service": "leaked_credentials",
            "created_from": "2026-11-01T00:00:00Z",
            "created_to": "2026-11-02T00:00:00Z",
            "page": "2",
            "page_size": "10",
        },
    )

    body = requests_mock.last_request.json()
    assert body["skip"] == 10 and body["take"] == 10
    assert {"created_at": {"gte": "2026-11-01T00:00:00.000Z", "lte": "2026-11-02T00:00:00.000Z"}} in body["where"]["AND"]
    assert {"status": {"in": ["PUBLISHED", "IN_PROGRESS"]}} in body["where"]["AND"]
    assert {"severity": {"in": ["HIGH"]}} in body["where"]["AND"]
    assert {"service": {"in": ["leaked_credentials"]}} in body["where"]["AND"]
    assert result.outputs == [{**INFO, "services": {"leaked_credentials": 2}, "alert_types": {"darkweb_intelligence": 2}}]
    assert "page 2, 1 of 29" in result.readable_output


def test_list_incidents_created_from_only_sends_both_ends(client, requests_mock):
    """The API errors on a created_at range without lte, so the command always sends both."""
    requests_mock.post(API + "/incidents", json=LIST_RESPONSE)

    list_incidents_command(client, {"created_from": "2026-11-01T00:00:00Z"})

    created = requests_mock.last_request.json()["where"]["AND"][0]["created_at"]
    assert created["gte"] == "2026-11-01T00:00:00.000Z" and created["lte"].endswith("Z")


def test_list_incidents_no_filters(client, requests_mock):
    requests_mock.post(API + "/incidents", json=LIST_RESPONSE)

    list_incidents_command(client, {})

    assert requests_mock.last_request.json()["where"] == {"AND": []}


@pytest.mark.parametrize(
    "args",
    [
        {"status": "OPEN"},
        {"severity": "URGENT"},
        {"page": "0"},
        {"page_size": "1001"},
        {"created_from": "2026-11-02T00:00:00Z", "created_to": "2026-11-01T00:00:00Z"},
    ],
)
def test_list_incidents_bad_args(client, args):
    with pytest.raises(Exception):
        list_incidents_command(client, args)


def test_get_incident_command(client, requests_mock):
    requests_mock.post(
        API + "/incident/details",
        json={
            "success": True,
            "data": {
                "incidentInfo": INFO,
                "incidentAlertsInfo": ALERTS_INFO,
                "comments": [{"created_at": "2026-11-12T06:05:36.556Z", "content": "Looking", "firstname": "A", "lastname": "B"}],
                "attachments": [],
            },
        },
    )

    result = get_incident_command(client, {"incident_id": "CY0001"})

    assert requests_mock.last_request.json()["incidentId"] == "CY0001"
    assert result.outputs["id"] == "CY0001"
    assert result.outputs["services"] == {"leaked_credentials": 2}
    assert result.outputs["comments"][0]["content"] == "Looking"
    assert "| A B | Looking |" in result.readable_output


def test_list_incident_alerts_command(client, requests_mock):
    requests_mock.post(
        API + "/incident/alerts",
        json={"success": True, "data": {"data": [{"id": "a1", "title": "Leak", "service": "leaked_credentials"}]}},
    )

    result = list_incident_alerts_command(client, {"incident_id": "CY0001", "page": "1", "page_size": "5"})

    body = requests_mock.last_request.json()
    assert body == {"incidentId": "CY0001", "skip": 0, "take": 5, "countOnly": False, "alert_ids": []}
    assert result.outputs == [{"id": "a1", "title": "Leak", "service": "leaked_credentials", "incident_id": "CY0001"}]


def test_create_incident_command(client, requests_mock):
    requests_mock.post(API + "/incident", json={"success": True, "data": {**INFO, "status": "OPEN"}})

    result = create_incident_command(
        client,
        {"title": "T", "reason": "R", "severity": "high", "alert_ids": "a1, a2", "service": "darkweb_data_breaches"},
    )

    assert requests_mock.last_request.json() == {
        "title": "T",
        "reason": "R",
        "severity": "HIGH",
        "alert_ids": ["a1", "a2"],
        "service": "darkweb_data_breaches",
    }
    assert result.outputs["id"] == "CY0001"


@pytest.mark.parametrize(
    "args",
    [
        {"title": "T", "reason": "R", "severity": "HIGH", "alert_ids": "", "service": "s"},
        {"title": "T", "reason": "R", "severity": "URGENT", "alert_ids": "a1", "service": "s"},
    ],
)
def test_create_incident_bad_args(client, args):
    with pytest.raises(Exception):
        create_incident_command(client, args)


def test_update_incident_status_command(client, requests_mock):
    requests_mock.put(API + "/incident/status", json={"success": True, "data": {**INFO, "status": "CLOSED"}})

    result = update_incident_status_command(
        client, {"incident_id": "CY0001", "status": "closed", "resolution": "remediation_done", "reason": "Fixed"}
    )

    assert requests_mock.last_request.json() == {
        "incidentId": "CY0001",
        "status": "CLOSED",
        "reason": "Fixed",
        "resolution": "REMEDIATION_DONE",
    }
    assert result.outputs["status"] == "CLOSED"
    assert "is now CLOSED" in result.readable_output


def test_update_incident_status_without_optional_fields(client, requests_mock):
    requests_mock.put(API + "/incident/status", json={"success": True, "data": {**INFO, "status": "IN_PROGRESS"}})

    update_incident_status_command(client, {"incident_id": "CY0001", "status": "IN_PROGRESS"})

    assert requests_mock.last_request.json() == {"incidentId": "CY0001", "status": "IN_PROGRESS"}


@pytest.mark.parametrize("status", ["PUBLISHED", "OPEN", ""])
def test_update_incident_status_bad_status(client, status):
    with pytest.raises(Exception):
        update_incident_status_command(client, {"incident_id": "CY0001", "status": status})
