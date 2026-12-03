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
    requests_mock.post(
        INCIDENTS_URL, status_code=status, json={"error": {"statusCode": status}}, headers={"Content-Type": "application/json"}
    )

    assert check_connection(client) == message


def test_test_module_firewall_block(client, requests_mock):
    """An HTML 403 (Cloudflare block page) is not an API key problem."""
    requests_mock.post(
        INCIDENTS_URL,
        status_code=403,
        text="<html>Attention Required! | Cloudflare</html>",
        headers={"Content-Type": "text/html"},
    )

    assert "blocked before reaching the Cyble API" in check_connection(client)


def test_test_module_other_error_raises(client, requests_mock):
    requests_mock.post(INCIDENTS_URL, status_code=500, json={"error": {"statusCode": 500}})

    with pytest.raises(Exception):
        check_connection(client)


# ---------- read and write commands ----------

from CybleIncidentManagement import (  # noqa: E402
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
    assert body["skip"] == 10
    assert body["take"] == 10
    assert {"created_at": {"gte": "2026-11-01T00:00:00.000Z", "lte": "2026-11-02T00:00:00.000Z"}} in body["where"]["AND"]
    assert {"status": {"in": ["PUBLISHED", "IN_PROGRESS"]}} in body["where"]["AND"]
    assert {"severity": {"in": ["HIGH"]}} in body["where"]["AND"]
    assert {"service": {"in": ["leaked_credentials"]}} in body["where"]["AND"]
    assert result.outputs == [{**INFO, "services": {"leaked_credentials": 2}, "alert_types": {"darkweb_intelligence": 2}}]
    assert "page 2, 1 of 29" in result.readable_output
    assert "| leaked_credentials (2) | darkweb_intelligence (2) | 2 |" in result.readable_output


def test_list_incidents_created_from_only_sends_both_ends(client, requests_mock):
    """The API errors on a created_at range without lte, so the command always sends both."""
    requests_mock.post(API + "/incidents", json=LIST_RESPONSE)

    list_incidents_command(client, {"created_from": "2026-11-01T00:00:00Z"})

    created = requests_mock.last_request.json()["where"]["AND"][0]["created_at"]
    assert created["gte"] == "2026-11-01T00:00:00.000Z"
    assert created["lte"].endswith("Z")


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


@pytest.mark.parametrize("status", ["OPENED", "RESOLVED", ""])
def test_update_incident_status_bad_status(client, status):
    with pytest.raises(Exception):
        update_incident_status_command(client, {"incident_id": "CY0001", "status": status})


# ---------- fetch ----------

import json  # noqa: E402

from CommonServerPython import IncidentStatus  # noqa: E402
from CybleIncidentManagement import (  # noqa: E402
    fetch_incidents,
    get_mapping_fields_command,
    get_modified_remote_data_command,
    get_remote_data_command,
    update_remote_system_command,
)

# Published-only statuses: an incident is new from its publishing (reviewed_at).
FETCH_PARAMS = {
    "max_fetch": "2",
    "first_fetch": "2026-11-01T00:00:00Z",
    "mirror_direction": "Incoming And Outgoing",
    "fetch_status": "OPEN,PUBLISHED,IN_PROGRESS",
}


def list_response(*incidents):
    return {"success": True, "data": {"incidents": [{i["id"]: {"incidentInfo": i, "incidentAlertsInfo": {}}} for i in incidents]}}


def incident(incident_id, reviewed_at, **extra):
    return {
        "id": incident_id,
        "title": f"Title {incident_id}",
        "severity": "HIGH",
        "reviewed_at": reviewed_at,
        "is_published": 1 if reviewed_at else None,
        **extra,
    }


def test_fetch_first_run_window_and_filters(client, requests_mock, mocker):
    """First run reads updated_at from first_fetch to now, published/in-progress only, and builds Cortex incidents."""
    mocker.patch("CybleIncidentManagement.demisto.integrationInstance", return_value="inst1")
    requests_mock.post(INCIDENTS_URL, json=list_response(incident("CY1", "2026-11-02T10:00:00.000Z")))

    next_run, incidents = fetch_incidents(client, {**FETCH_PARAMS, "fetch_severity": "HIGH,CRITICAL"}, {})

    where = requests_mock.last_request.json()["where"]["AND"]
    assert where[0]["updated_at"]["gte"] == "2026-11-01T00:00:00.000Z"
    assert {"status": {"in": ["OPEN", "PUBLISHED", "IN_PROGRESS"]}} in where
    assert {"severity": {"in": ["HIGH", "CRITICAL"]}} in where
    assert incidents[0]["name"] == "Title CY1"
    assert incidents[0]["severity"] == 3
    assert incidents[0]["occurred"] == "2026-11-02T10:00:00.000Z"
    assert incidents[0]["dbotMirrorId"] == "CY1"
    raw = json.loads(incidents[0]["rawJSON"])
    assert raw["severity_score"] == 3
    assert raw["published_at"] == "2026-11-02T10:00:00.000Z"
    assert raw["mirror_direction"] == "Both"
    assert raw["mirror_instance"] == "inst1"
    # Page not full: next run starts a new window at this window's end.
    assert next_run["window_from"] == where[0]["updated_at"]["lte"]
    assert "skip" not in next_run


def test_fetch_skips_old_incidents_that_were_only_updated(client, requests_mock):
    """An incident published before the window was fetched earlier; mirroring handles its updates."""
    requests_mock.post(INCIDENTS_URL, json=list_response(incident("OLD", "2026-10-01T00:00:00.000Z")))

    _, incidents = fetch_incidents(client, FETCH_PARAMS, {"window_from": "2026-11-20T00:00:00.000Z"})

    assert incidents == []


def test_fetch_full_page_continues_same_window(client, requests_mock):
    requests_mock.post(
        INCIDENTS_URL,
        json=list_response(incident("CY1", "2026-11-20T00:01:00.000Z"), incident("CY2", "2026-11-20T00:02:00.000Z")),
    )
    last_run = {"window_from": "2026-11-20T00:00:00.000Z", "window_to": "2026-11-20T01:00:00.000Z", "skip": 2}

    next_run, incidents = fetch_incidents(client, FETCH_PARAMS, last_run)

    assert requests_mock.last_request.json()["skip"] == 2
    assert len(incidents) == 2
    assert next_run["window_from"] == "2026-11-20T00:00:00.000Z"
    assert next_run["window_to"] == "2026-11-20T01:00:00.000Z"
    assert next_run["skip"] == 4
    assert set(next_run["seen_ids"]) == {"CY1", "CY2"}


def test_fetch_boundary_incident_not_created_twice(client, requests_mock):
    """Published just before the window start: taken once, then remembered."""
    requests_mock.post(INCIDENTS_URL, json=list_response(incident("CY1", "2026-11-19T23:58:00.000Z")))
    last_run = {"window_from": "2026-11-20T00:00:00.000Z", "window_to": "2026-11-20T00:01:00.000Z"}

    next_run, first = fetch_incidents(client, FETCH_PARAMS, last_run)
    # It comes back in the next window (updated again); the remembered id stops a second Cortex incident.
    _, second = fetch_incidents(client, FETCH_PARAMS, {**next_run, "window_to": "2026-11-20T00:02:00.000Z"})

    assert next_run["window_from"] == "2026-11-20T00:01:00.000Z"
    assert len(first) == 1
    assert second == []


def test_fetch_seen_ids_are_pruned(client, requests_mock):
    requests_mock.post(INCIDENTS_URL, json=list_response())
    last_run = {"window_from": "2026-11-20T00:00:00.000Z", "seen_ids": {"OLD": "2026-11-01T00:00:00.000Z"}}

    next_run, _ = fetch_incidents(client, FETCH_PARAMS, last_run)

    assert next_run["seen_ids"] == {}


def test_fetch_falls_back_to_created_at(client, requests_mock):
    """Incidents created by the customer (not reviewed by Cyble) have no reviewed_at."""
    requests_mock.post(INCIDENTS_URL, json=list_response(incident("CY1", None, created_at="2026-11-20T00:10:00.000Z")))

    _, incidents = fetch_incidents(client, FETCH_PARAMS, {"window_from": "2026-11-20T00:00:00.000Z"})

    assert incidents[0]["occurred"] == "2026-11-20T00:10:00.000Z"


def test_fetch_all_statuses_when_none_picked(client, requests_mock):
    """No status picked: no status filter, and an incident is new from its publish time, so one created long ago
    but published in this window (what a customer's key sees) is fetched."""
    requests_mock.post(
        INCIDENTS_URL,
        json=list_response(
            incident("NEW1", None, status="OPEN", created_at="2026-11-20T00:10:00.000Z"),
            incident("LATE", "2026-11-20T00:20:00.000Z", created_at="2026-10-01T00:00:00.000Z"),
        ),
    )

    _, incidents = fetch_incidents(client, {**FETCH_PARAMS, "fetch_status": ""}, {"window_from": "2026-11-20T00:00:00.000Z"})

    assert all("status" not in c for c in requests_mock.last_request.json()["where"]["AND"])
    assert [i["dbotMirrorId"] for i in incidents] == ["NEW1", "LATE"]
    assert json.loads(incidents[1]["rawJSON"])["occurred_at"] == "2026-11-20T00:20:00.000Z"


def test_fetch_from_creation_when_under_review_picked(client, requests_mock):
    requests_mock.post(
        INCIDENTS_URL, json=list_response(incident("OLD", "2026-11-20T00:20:00.000Z", created_at="2026-10-01T00:00:00.000Z"))
    )

    _, incidents = fetch_incidents(
        client, {**FETCH_PARAMS, "fetch_status": "UNDER_REVIEW,PUBLISHED"}, {"window_from": "2026-11-20T00:00:00.000Z"}
    )

    assert incidents == []


@pytest.mark.parametrize(
    "params",
    [
        {"max_fetch": "0"},
        {"max_fetch": "201"},
        {"fetch_status": "OPENED"},
    ],
)
def test_fetch_bad_params(client, params):
    with pytest.raises(Exception):
        fetch_incidents(client, {**FETCH_PARAMS, **params}, {})


# ---------- mirroring in ----------


def test_get_modified_remote_data(client, requests_mock):
    requests_mock.post(
        INCIDENTS_URL,
        json=list_response(
            {"id": "CY1", "updated_at": "2026-11-20T00:00:00.000Z"},
            {"id": "CY2", "updated_at": "2026-11-21T00:00:00.000Z"},
            {"id": "OLD", "updated_at": "2026-11-19T23:59:59.000Z"},  # the API ignored the filter
            {"id": "NO_TIME"},
        ),
    )

    result = get_modified_remote_data_command(client, {"lastUpdate": "2026-11-20T00:00:00Z"})

    where = requests_mock.last_request.json()["where"]["AND"]
    assert where[0]["updated_at"]["gte"] == "2026-11-20T00:00:00.000Z"
    assert result.modified_incident_ids == ["CY1", "CY2"]


DETAILS = {
    "success": True,
    "data": {
        "incidentInfo": {**INFO, "status": "CLOSED", "resolution": "REMEDIATION_DONE"},
        "incidentAlertsInfo": ALERTS_INFO,
        "comments": [
            {"created_at": "2026-11-19T00:00:00.000Z", "content": "old", "firstname": "A", "lastname": "B"},
            {"created_at": "2026-11-21T00:00:00.000Z", "content": "new", "firstname": "A", "lastname": "B"},
        ],
        "attachments": [],
    },
}


def test_get_remote_data_new_comments_and_close(client, requests_mock):
    requests_mock.post(API + "/incident/details", json=DETAILS)

    result = get_remote_data_command(client, {"id": "CY0001", "lastUpdate": "2026-11-20T00:00:00Z"}, {"close_incident": "true"})

    assert result.mirrored_object["status"] == "CLOSED"
    assert result.mirrored_object["services"] == {"leaked_credentials": 2}
    assert result.mirrored_object["service_names"] == ["leaked_credentials"]
    assert result.mirrored_object["alert_type_names"] == ["darkweb_intelligence"]
    notes, close = result.entries[:-1], result.entries[-1]
    assert len(notes) == 1
    assert "new" in notes[0]["Contents"]
    assert "A B" in notes[0]["Contents"]
    assert close["Contents"]["dbotIncidentClose"] is True
    assert close["Contents"]["closeReason"] == "Resolved"


def test_get_remote_data_keeps_cortex_values_when_api_leaves_fields_out(client, requests_mock):
    """The API sometimes returns an incident without title, status and severity: nothing is cleared or closed."""
    requests_mock.post(
        API + "/incident/details",
        json={"success": True, "data": {"incidentInfo": {"id": "CY0001", "resolution": None, "alert_ids": ["a1"]}}},
    )

    result = get_remote_data_command(client, {"id": "CY0001", "lastUpdate": "2026-11-20T00:00:00Z"}, {"close_incident": "true"})

    for key in ("title", "status", "severity", "severity_score", "resolution", "published_at"):
        assert key not in result.mirrored_object
    assert result.mirrored_object["alert_ids"] == ["a1"]
    assert result.entries == []


def test_get_remote_data_no_close_when_disabled(client, requests_mock):
    requests_mock.post(API + "/incident/details", json=DETAILS)

    result = get_remote_data_command(client, {"id": "CY0001", "lastUpdate": "2026-11-22T00:00:00Z"}, {"close_incident": "false"})

    assert result.entries == []


# ---------- mirroring out ----------


def details_with_status(status):
    return {"success": True, "data": {"incidentInfo": {**INFO, "status": status}}}


def test_update_remote_system_close(client, requests_mock):
    requests_mock.post(API + "/incident/details", json=details_with_status("IN_PROGRESS"))
    update = requests_mock.put(API + "/incident/status", json={"success": True, "data": {}})

    remote_id = update_remote_system_command(
        client,
        {
            "remoteId": "CY0001",
            "incidentChanged": True,
            "status": IncidentStatus.DONE,
            "delta": {"closeReason": "Resolved", "closeNotes": "Password reset"},
            "data": {},
        },
        {"close_out": "true"},
    )

    assert remote_id == "CY0001"
    assert update.last_request.json() == {
        "incidentId": "CY0001",
        "status": "CLOSED",
        "reason": "Password reset",
        "resolution": "REMEDIATION_DONE",
    }


def test_update_remote_system_close_false_positive(client, requests_mock):
    requests_mock.post(API + "/incident/details", json=details_with_status("PUBLISHED"))
    update = requests_mock.put(API + "/incident/status", json={"success": True, "data": {}})

    update_remote_system_command(
        client,
        {
            "remoteId": "CY0001",
            "incidentChanged": True,
            "status": IncidentStatus.DONE,
            "delta": {"closeReason": "False Positive"},
        },
        {"close_out": "true"},
    )

    assert update.last_request.json()["resolution"] == "REMEDIATION_NOT_REQUIRED"


def test_update_remote_system_skips_when_already_closed(client, requests_mock):
    """A close that came from Vision is not sent back."""
    requests_mock.post(API + "/incident/details", json=details_with_status("CLOSED"))
    update = requests_mock.put(API + "/incident/status", json={})

    update_remote_system_command(
        client,
        {"remoteId": "CY0001", "incidentChanged": True, "status": IncidentStatus.DONE, "delta": {}},
        {"close_out": "true"},
    )

    assert not update.called


def test_update_remote_system_status_from_mapper(client, requests_mock):
    requests_mock.post(API + "/incident/details", json=details_with_status("PUBLISHED"))
    update = requests_mock.put(API + "/incident/status", json={"success": True, "data": {}})

    update_remote_system_command(
        client,
        {"remoteId": "CY0001", "incidentChanged": True, "status": IncidentStatus.ACTIVE, "delta": {"status": "in_progress"}},
        {"close_out": "true"},
    )

    assert update.last_request.json() == {"incidentId": "CY0001", "status": "IN_PROGRESS"}


@pytest.mark.parametrize(
    "args, params",
    [
        ({"remoteId": "CY0001", "incidentChanged": False, "status": IncidentStatus.DONE, "delta": {}}, {"close_out": "true"}),
        ({"remoteId": "CY0001", "incidentChanged": True, "status": IncidentStatus.DONE, "delta": {}}, {"close_out": "false"}),
        ({"remoteId": "CY0001", "incidentChanged": True, "status": IncidentStatus.ACTIVE, "delta": {"owner": "x"}}, {}),
    ],
)
def test_update_remote_system_nothing_to_send(client, requests_mock, args, params):
    details = requests_mock.post(API + "/incident/details", json={})
    update = requests_mock.put(API + "/incident/status", json={})

    assert update_remote_system_command(client, args, params) == "CY0001"
    assert not details.called
    assert not update.called


def test_get_mapping_fields():
    fields = get_mapping_fields_command().extract_mapping()
    assert set(fields["Cyble Incident"]) == {"status", "resolution", "reason"}


@pytest.fixture
def integration_context(mocker):
    store: dict = {}
    mocker.patch("CybleIncidentManagement.get_integration_context", side_effect=lambda: store)
    mocker.patch("CybleIncidentManagement.set_integration_context", side_effect=lambda ctx: store.update(ctx))
    return store


def status_change_args(new_status, data_extra=None):
    return {
        "remoteId": "CY0001",
        "incidentChanged": True,
        "status": IncidentStatus.ACTIVE,
        "delta": {"status": new_status.lower(), "reason": "Needs another look"},
        "data": {"status": new_status, "reason": "Needs another look", **(data_extra or {})},
    }


@pytest.mark.parametrize(
    "current, new_status, sent",
    [
        ("DRAFT", "UNDER_REVIEW", ["UNDER_REVIEW"]),
        ("UNDER_REVIEW", "PUBLISHED", ["PUBLISHED"]),
        ("UNDER_REVIEW", "REJECTED", ["REJECTED"]),
        ("OPEN", "IN_PROGRESS", ["IN_PROGRESS"]),
        ("PUBLISHED", "IN_PROGRESS", ["IN_PROGRESS"]),
    ],
)
def test_update_remote_system_allowed_changes(client, requests_mock, integration_context, current, new_status, sent):
    requests_mock.post(API + "/incident/details", json={"success": True, "data": {"incidentInfo": {**INFO, "status": current}}})
    update = requests_mock.put(API + "/incident/status", json={"success": True, "data": {}})

    update_remote_system_command(client, status_change_args(new_status), {})

    assert [r.json()["status"] for r in update.request_history] == sent
    assert update.last_request.json()["reason"] == "Needs another look"
    assert integration_context == {}


@pytest.mark.parametrize(
    "current, new_status, message",
    [
        ("DRAFT", "IN_PROGRESS", "Vision does not allow DRAFT to IN_PROGRESS. From DRAFT it allows: UNDER_REVIEW."),
        ("IN_PROGRESS", "OPEN", "Vision does not allow IN_PROGRESS to OPEN. From IN_PROGRESS it allows: CLOSED."),
        ("CLOSED", "IN_PROGRESS", "Vision does not allow CLOSED to IN_PROGRESS. CLOSED cannot be changed."),
        ("IN_PROGRESS", "CLOSED", "Vision needs a resolution to close an incident."),
    ],
)
def test_update_remote_system_refused_before_sending(client, requests_mock, integration_context, current, new_status, message):
    """A change Vision does not allow is not sent; it is kept to be reported on the next sync."""
    requests_mock.post(API + "/incident/details", json={"success": True, "data": {"incidentInfo": {**INFO, "status": current}}})
    update = requests_mock.put(API + "/incident/status", json={})

    assert update_remote_system_command(client, status_change_args(new_status), {}) == "CY0001"

    assert not update.called
    assert integration_context["refused_changes"]["CY0001"]["status"] == new_status
    assert integration_context["refused_changes"]["CY0001"]["message"].startswith(message)


def test_update_remote_system_close_from_open_goes_through_in_progress(client, requests_mock, integration_context):
    requests_mock.post(API + "/incident/details", json={"success": True, "data": {"incidentInfo": {**INFO, "status": "OPEN"}}})
    update = requests_mock.put(API + "/incident/status", json={"success": True, "data": {}})

    update_remote_system_command(
        client,
        {
            "remoteId": "CY0001",
            "incidentChanged": True,
            "status": IncidentStatus.DONE,
            "delta": {"closeReason": "Resolved", "closeNotes": "Done"},
        },
        {"close_out": "true"},
    )

    assert [r.json() for r in update.request_history] == [
        {"incidentId": "CY0001", "status": "IN_PROGRESS", "reason": "Done"},
        {"incidentId": "CY0001", "status": "CLOSED", "reason": "Done", "resolution": "REMEDIATION_DONE"},
    ]


@pytest.mark.parametrize("status_code", [400, 403])
def test_update_remote_system_refused_by_vision_is_not_retried(client, requests_mock, integration_context, status_code):
    """Vision's refusal (400 rule, 403 role) is remembered instead of raised, so Cortex does not retry every minute."""
    requests_mock.post(API + "/incident/details", json={"success": True, "data": {"incidentInfo": {**INFO, "status": "OPEN"}}})
    requests_mock.put(
        API + "/incident/status",
        status_code=status_code,
        json={"error": {"statusCode": status_code, "message": "Forbidden", "details": {"message": "Not allowed for CTIA users"}}},
    )

    assert update_remote_system_command(client, status_change_args("IN_PROGRESS"), {}) == "CY0001"

    assert integration_context["refused_changes"]["CY0001"] == {"status": "IN_PROGRESS", "message": "Not allowed for CTIA users"}


def test_update_remote_system_server_error_is_retried(client, requests_mock, integration_context):
    requests_mock.post(API + "/incident/details", json={"success": True, "data": {"incidentInfo": {**INFO, "status": "OPEN"}}})
    requests_mock.put(API + "/incident/status", status_code=500, json={"error": {"statusCode": 500}})

    with pytest.raises(Exception):
        update_remote_system_command(client, status_change_args("IN_PROGRESS"), {})
    assert integration_context == {}


def test_refused_change_is_reported_on_next_sync(client, requests_mock, integration_context):
    integration_context["refused_changes"] = {
        "CY0001": {"status": "IN_PROGRESS", "message": "Status cannot be updated from DRAFT to IN_PROGRESS"}
    }
    requests_mock.post(INCIDENTS_URL, json=list_response())
    requests_mock.post(API + "/incident/details", json={"success": True, "data": {"incidentInfo": {**INFO, "status": "DRAFT"}}})

    modified = get_modified_remote_data_command(client, {"lastUpdate": "2026-11-20T00:00:00Z"})
    result = get_remote_data_command(client, {"id": "CY0001", "lastUpdate": "2026-11-20T00:00:00Z"}, {})

    assert modified.modified_incident_ids == ["CY0001"]
    assert result.mirrored_object["status"] == "DRAFT"  # Cyble IM Status shows Vision's status again
    assert "did not accept the change to IN_PROGRESS" in result.entries[-1]["Contents"]
    assert "Status cannot be updated from DRAFT to IN_PROGRESS" in result.entries[-1]["Contents"]
    assert integration_context["refused_changes"] == {}


def test_update_remote_system_reason_alone_is_not_sent(client, requests_mock):
    """Vision takes a reason only with a status change."""
    details = requests_mock.post(API + "/incident/details", json={})

    update_remote_system_command(
        client,
        {
            "remoteId": "CY0001",
            "incidentChanged": True,
            "status": IncidentStatus.ACTIVE,
            "delta": {"reason": "x"},
            "data": {"status": "OPEN"},
        },
        {},
    )

    assert not details.called


def test_get_mapping_fields_lists_all_statuses():
    fields = get_mapping_fields_command().extract_mapping()["Cyble Incident"]
    assert "UNDER_REVIEW" in fields["status"]
    assert "reason" in fields
