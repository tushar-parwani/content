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
