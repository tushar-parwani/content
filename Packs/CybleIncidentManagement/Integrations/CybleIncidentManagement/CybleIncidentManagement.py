import demistomock as demisto  # noqa: F401
from CommonServerPython import *  # noqa: F401

""" CONSTANTS """

API_PREFIX = "/ar-apollo-v2/api/v2/y/incident_mgmt"
OUTPUT_PREFIX = "CybleIncidentManagement"

# Fields asked for when only checking that the API answers.
TEST_SELECT = {"incidentInfo": {"id": True}}

# Every incident field the commands return.
INCIDENT_SELECT = {
    "incidentInfo": {
        field: True
        for field in (
            "id",
            "title",
            "status",
            "severity",
            "reason",
            "resolution",
            "alert_ids",
            "created_at",
            "updated_at",
            "created_by",
            "closed_at",
            "closed_by",
            "reviewed_by",
            "reviewed_at",
            "is_published",
        )
    },
    "incidentAlertsInfo": {"alertsTypesDistribution": True, "alertsServicesDistribution": True},
}

SEVERITIES = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
# Customer flow: OPEN -> IN_PROGRESS -> CLOSED. Cyble review flow: DRAFT / UNDER_REVIEW -> PUBLISHED or REJECTED.
STATUSES = ["OPEN", "IN_PROGRESS", "CLOSED", "UNDER_REVIEW", "REJECTED", "PUBLISHED", "DRAFT"]
RESOLUTIONS = ["REMEDIATION_DONE", "REMEDIATION_NOT_REQUIRED"]

MAX_PAGE_SIZE = 1000
INCIDENT_HEADERS = [
    "id",
    "title",
    "severity",
    "status",
    "resolution",
    "services",
    "alert_types",
    "alerts",
    "reason",
    "created_at",
    "updated_at",
    "reviewed_at",
]


""" CLIENT """


class Client(BaseClient):
    """Calls the Cyble Vision Incident Management API with the customer's API key."""

    def __init__(self, base_url: str, api_key: str, verify: bool, proxy: bool):
        super().__init__(
            base_url=base_url.rstrip("/") + API_PREFIX,
            verify=verify,
            proxy=proxy,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        )

    def list_incidents(self, where: dict, select: dict, skip: int = 0, take: int = 10) -> dict:
        """POST /incidents: the company's incidents matching `where`, with the fields in `select`."""
        body = {"where": where, "select": select, "skip": skip, "take": take}
        return self._http_request("POST", "/incidents", json_data=body)

    def get_incident(self, incident_id: str, select: dict) -> dict:
        """POST /incident/details: one incident with its comments and attachments."""
        return self._http_request("POST", "/incident/details", json_data={"incidentId": incident_id, "select": select})

    def list_incident_alerts(self, incident_id: str, skip: int = 0, take: int = 10) -> dict:
        """POST /incident/alerts: the Vision alerts linked to an incident."""
        body = {"incidentId": incident_id, "skip": skip, "take": take, "countOnly": False, "alert_ids": []}
        return self._http_request("POST", "/incident/alerts", json_data=body)

    def update_incident_status(
        self, incident_id: str, status: str, reason: str | None = None, resolution: str | None = None
    ) -> dict:
        """PUT /incident/status: change an incident's status (and resolution when closing)."""
        body = assign_params(incidentId=incident_id, status=status, reason=reason, resolution=resolution)
        return self._http_request("PUT", "/incident/status", json_data=body)


""" HELPERS """


def to_api_time(value: datetime) -> str:
    """UTC ISO time with milliseconds, as the API stores it (2026-11-25T11:24:00.980Z)."""
    value = value.astimezone(timezone.utc)
    return value.strftime("%Y-%m-%dT%H:%M:%S.") + f"{value.microsecond // 1000:03d}Z"


def parse_date_arg(value: Any, name: str) -> datetime | None:
    """A date argument ("3 days", "2026-11-01T00:00:00Z", ...) as an aware UTC datetime."""
    return arg_to_datetime(value, arg_name=name, settings={"TIMEZONE": "UTC", "RETURN_AS_TIMEZONE_AWARE": True})


def choice_list(value: Any, allowed: list[str], name: str) -> list[str]:
    """A comma-separated argument as upper-case values, each one checked against `allowed`."""
    values = [v.strip().upper() for v in argToList(value) if v.strip()]
    invalid = [v for v in values if v not in allowed]
    if invalid:
        raise DemistoException(f"Invalid {name}: {', '.join(invalid)}. Allowed: {', '.join(allowed)}.")
    return values


def paging(args: dict) -> tuple[int, int, int]:
    """(page, page_size, skip) from the page / page_size arguments."""
    page = arg_to_number(args.get("page"), arg_name="page") or 1
    page_size = arg_to_number(args.get("page_size"), arg_name="page_size") or 50
    if page < 1 or not 1 <= page_size <= MAX_PAGE_SIZE:
        raise DemistoException(f"page must be 1 or more and page_size between 1 and {MAX_PAGE_SIZE}.")
    return page, page_size, (page - 1) * page_size


def flatten_incident(entry: dict) -> dict:
    """{incidentInfo, incidentAlertsInfo} as one flat record."""
    incident = dict(entry.get("incidentInfo") or {})
    alerts_info = entry.get("incidentAlertsInfo") or {}
    incident["services"] = alerts_info.get("alertsServicesDistribution") or {}
    incident["alert_types"] = alerts_info.get("alertsTypesDistribution") or {}
    return incident


def parse_incident_list(response: dict) -> tuple[list[dict], int]:
    """The list response holds `incidents` as [{"<incident id>": {incidentInfo, incidentAlertsInfo}}]."""
    data = response.get("data") or {}
    incidents = [flatten_incident(entry) for item in data.get("incidents") or [] for entry in item.values()]
    total = (data.get("pagination") or {}).get("totalIncidentsCount", len(incidents))
    return incidents, total


def incident_row(incident: dict) -> dict:
    """An incident for a readable table: alert ids as a count, services and alert types as "name (count)"."""

    def counts(value: Any) -> str | None:
        return ", ".join(f"{name} ({count})" for name, count in value.items()) if isinstance(value, dict) and value else None

    return {
        **incident,
        "alerts": len(incident.get("alert_ids") or []),
        "services": counts(incident.get("services")),
        "alert_types": counts(incident.get("alert_types")),
    }


""" COMMANDS """


def test_module(client: Client) -> str:
    """Lists one incident to check the URL, the API key and the Incident Management subscription."""
    try:
        client.list_incidents(where={"AND": []}, select=TEST_SELECT, take=1)
    except DemistoException as e:
        status = e.res.status_code if e.res is not None else None
        if status == 401:
            return "Authorization error: check the API key."
        if status == 403 and "json" not in (e.res.headers.get("Content-Type") or ""):
            # An HTML 403 comes from the firewall in front of the API, not from the API.
            return "The request was blocked before reaching the Cyble API (HTTP 403). Ask Cyble to allow this server's IP."
        if status == 403:
            return "The API key does not have access to the Incident Management service."
        raise
    return "ok"


def list_incidents_command(client: Client, args: dict) -> CommandResults:
    page, page_size, skip = paging(args)

    conditions: list[dict] = []
    created_from = parse_date_arg(args.get("created_from"), "created_from")
    created_to = parse_date_arg(args.get("created_to"), "created_to")
    if created_from or created_to:
        # The API needs both ends of a created_at range.
        created_from = created_from or datetime(1970, 1, 1, tzinfo=timezone.utc)
        created_to = created_to or datetime.now(timezone.utc)
        if created_from > created_to:
            raise DemistoException("created_from must be before created_to.")
        conditions.append({"created_at": {"gte": to_api_time(created_from), "lte": to_api_time(created_to)}})

    for field, values in (
        ("status", choice_list(args.get("status"), STATUSES, "status")),
        ("severity", choice_list(args.get("severity"), SEVERITIES, "severity")),
        ("service", argToList(args.get("service"))),
        ("module", argToList(args.get("module"))),
    ):
        if values:
            conditions.append({field: {"in": values}})

    response = client.list_incidents(where={"AND": conditions}, select=INCIDENT_SELECT, skip=skip, take=page_size)
    incidents, total = parse_incident_list(response)

    readable = tableToMarkdown(
        f"Cyble Vision incidents (page {page}, {len(incidents)} of {total})",
        [incident_row(i) for i in incidents],
        headers=INCIDENT_HEADERS,
        headerTransform=string_to_table_header,
        removeNull=True,
    )
    return CommandResults(
        outputs_prefix=f"{OUTPUT_PREFIX}.Incident",
        outputs_key_field="id",
        outputs=incidents,
        readable_output=readable,
        raw_response=response,
    )


def get_incident_command(client: Client, args: dict) -> CommandResults:
    incident_id = args["incident_id"]
    response = client.get_incident(incident_id, INCIDENT_SELECT)
    data = response.get("data") or {}

    incident = flatten_incident(data)
    incident["comments"] = data.get("comments") or []
    incident["attachments"] = data.get("attachments") or []

    readable = tableToMarkdown(
        f"Cyble Vision incident {incident_id}",
        incident_row(incident),
        headers=INCIDENT_HEADERS,
        headerTransform=string_to_table_header,
        removeNull=True,
    )
    readable += tableToMarkdown(
        "Comments",
        [
            {
                "created_at": c.get("created_at"),
                "author": f"{c.get('firstname') or ''} {c.get('lastname') or ''}".strip(),
                "content": c.get("content"),
            }
            for c in incident["comments"]
        ],
        headers=["created_at", "author", "content"],
        headerTransform=string_to_table_header,
    )
    if incident["attachments"]:
        readable += tableToMarkdown(
            "Attachments", incident["attachments"], headers=["category", "signed_url"], headerTransform=string_to_table_header
        )

    return CommandResults(
        outputs_prefix=f"{OUTPUT_PREFIX}.Incident",
        outputs_key_field="id",
        outputs=incident,
        readable_output=readable,
        raw_response=response,
    )


# Alert columns, most useful first; any other field the API returns is added after these.
ALERT_HEADERS = [
    "id",
    "title",
    "service",
    "keyword_name",
    "severity",
    "user_severity",
    "risk_score",
    "status",
    "description",
    "tags",
    "guidance",
    "assignee_id",
    "assignment_date",
    "archive_date",
    "created_at",
    "updated_at",
    "deleted_at",
    "created_by",
    "updated_by_id",
    "incident_id",
    "data_id",
    "entity_id",
    "entity_type",
    "bucket_id",
    "bucket_name",
    "company_id",
]


def alert_headers(alerts: list[dict]) -> list[str]:
    """Every field of the alerts as a table column; columns with no value are left out by removeNull."""
    extra = sorted({key for alert in alerts for key in alert} - set(ALERT_HEADERS))
    return ALERT_HEADERS + extra


def list_incident_alerts_command(client: Client, args: dict) -> CommandResults:
    incident_id = args["incident_id"]
    page, page_size, skip = paging(args)

    response = client.list_incident_alerts(incident_id, skip=skip, take=page_size)
    data = response.get("data") or {}
    alerts = data.get("data") if isinstance(data, dict) else data
    alerts = [{**alert, "incident_id": incident_id} for alert in alerts or []]

    readable = tableToMarkdown(
        f"Alerts of Cyble Vision incident {incident_id} (page {page})",
        alerts,
        headers=alert_headers(alerts),
        headerTransform=string_to_table_header,
        removeNull=True,
    )
    return CommandResults(
        outputs_prefix=f"{OUTPUT_PREFIX}.IncidentAlert",
        outputs_key_field="id",
        outputs=alerts,
        readable_output=readable,
        raw_response=response,
    )


def update_incident_status_command(client: Client, args: dict) -> CommandResults:
    incident_id = args["incident_id"]
    status = choice_list(args.get("status"), STATUSES, "status")
    resolution = choice_list(args.get("resolution"), RESOLUTIONS, "resolution")
    if len(status) != 1 or len(resolution) > 1:
        raise DemistoException("Give exactly one status and at most one resolution.")

    response = client.update_incident_status(
        incident_id,
        status=status[0],
        reason=args.get("reason"),
        resolution=resolution[0] if resolution else None,
    )
    incident = response.get("data") or {}

    return CommandResults(
        outputs_prefix=f"{OUTPUT_PREFIX}.Incident",
        outputs_key_field="id",
        outputs=incident,
        readable_output=tableToMarkdown(
            f"Cyble Vision incident {incident_id} is now {incident.get('status', status[0])}",
            incident_row(incident),
            headers=INCIDENT_HEADERS,
            headerTransform=string_to_table_header,
            removeNull=True,
        ),
        raw_response=response,
    )


""" FETCH """

# Cortex severity for each Vision severity.
SEVERITY_TO_CORTEX = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
# Incidents in these statuses exist before Cyble publishes them. When they are fetched, an incident is
# new from its creation; otherwise it is new from its publishing.
PRE_PUBLISH_STATUSES = {"DRAFT", "UNDER_REVIEW"}
MAX_FETCH = 200
# Publishing sets updated_at a moment after reviewed_at, so an incident published right before the end of
# one window can show up in the next window. Incidents published this long before a window are still taken,
# and the ids remembered from earlier runs stop them being created twice.
BOUNDARY_SLACK = timedelta(minutes=5)

MIRROR_DIRECTIONS = {"None": None, "Incoming": "In", "Outgoing": "Out", "Incoming And Outgoing": "Both"}


def api_time(value: str) -> datetime:
    """An API time (2026-11-25T11:24:00.980Z) as an aware UTC datetime."""
    return datetime.strptime(value.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S.%f%z")


def parse_api_time(value: str | None) -> datetime | None:
    return api_time(value) if value else None


def required_date(value: Any, name: str) -> datetime:
    parsed = parse_date_arg(value, name)
    if not parsed:
        raise DemistoException(f"{name} is required.")
    return parsed


def fetch_statuses(params: dict) -> list[str]:
    """Statuses picked on the instance; empty means all."""
    return choice_list(params.get("fetch_status"), STATUSES, "fetch status")


def fetched_from_creation(params: dict) -> bool:
    """True only when DRAFT or UNDER_REVIEW is picked, which only a Cyble analyst's key can see.

    A customer's key sees an incident once Cyble publishes it, possibly days after it was created, so by
    default an incident is new from its publish time; judging by creation time would skip late-published ones.
    """
    return bool(PRE_PUBLISH_STATUSES & set(fetch_statuses(params)))


def first_seen_time(incident: dict, from_creation: bool) -> datetime | None:
    """When the incident first matched the fetch: created_at, or reviewed_at (set when Cyble publishes)."""
    if from_creation:
        return parse_api_time(incident.get("created_at"))
    return parse_api_time(incident.get("reviewed_at") or incident.get("created_at"))


def fetch_filters(params: dict) -> list[dict]:
    """The where conditions from the instance's fetch settings. Nothing picked means no filter."""
    conditions: list[dict] = []
    statuses = fetch_statuses(params)
    if statuses:
        conditions.append({"status": {"in": statuses}})
    severities = choice_list(params.get("fetch_severity"), SEVERITIES, "fetch severity")
    if severities:
        conditions.append({"severity": {"in": severities}})
    services = argToList(params.get("fetch_service"))
    if services:
        conditions.append({"service": {"in": services}})
    return conditions


def mirror_fields(params: dict) -> dict:
    """Fields Cortex reads from a fetched incident to set up mirroring with this instance."""
    return {
        "mirror_direction": MIRROR_DIRECTIONS.get(params.get("mirror_direction") or "None"),
        "mirror_instance": demisto.integrationInstance(),
    }


def with_mapper_fields(incident: dict) -> dict:
    """The incident plus values the incoming mapper reads as they are: Cortex severity, publish time, name lists."""
    fields = {
        **incident,
        "published_at": incident.get("reviewed_at") if incident.get("is_published") else None,
        "service_names": sorted(incident.get("services") or {}),
        "alert_type_names": sorted(incident.get("alert_types") or {}),
    }
    if incident.get("severity") in SEVERITY_TO_CORTEX:
        fields["severity_score"] = SEVERITY_TO_CORTEX[incident["severity"]]
    return fields


def to_cortex_incident(incident: dict, params: dict, occurred: datetime) -> dict:
    raw = {**with_mapper_fields(incident), "occurred_at": to_api_time(occurred)}
    return {
        "name": incident.get("title") or incident.get("id"),
        "occurred": raw["occurred_at"],
        "severity": raw.get("severity_score", 0),
        "dbotMirrorId": incident.get("id"),
        "rawJSON": json.dumps({**raw, **mirror_fields(params)}),
    }


def fetch_incidents(client: Client, params: dict, last_run: dict) -> tuple[dict, list[dict]]:
    """Incidents updated since the last run that first matched the fetch since then.

    Each run reads one page of a time window [window_from, window_to] on updated_at. When a page is full,
    the next run reads the next page of the same window; when it is not, the next window starts at window_to.
    An incident is new when it was created (or, when pre-publish statuses are not fetched, published) inside
    the window. Older ones that were only updated
    (status, comments) are already in Cortex and are kept in sync by mirroring.
    """
    max_fetch = arg_to_number(params.get("max_fetch"), arg_name="max_fetch") or 50
    if not 1 <= max_fetch <= MAX_FETCH:
        raise DemistoException(f"Maximum incidents per fetch must be between 1 and {MAX_FETCH}.")

    window_from = last_run.get("window_from")
    if not window_from:
        window_from = to_api_time(required_date(params.get("first_fetch") or "3 days", "first_fetch"))
    window_to = last_run.get("window_to") or to_api_time(datetime.now(timezone.utc))
    skip = last_run.get("skip", 0)
    seen: dict = last_run.get("seen_ids", {})

    where = {"AND": [{"updated_at": {"gte": window_from, "lte": window_to}}, *fetch_filters(params)]}
    response = client.list_incidents(where=where, select=INCIDENT_SELECT, skip=skip, take=max_fetch)
    page, _ = parse_incident_list(response)

    from_creation = fetched_from_creation(params)
    oldest_new = api_time(window_from) - BOUNDARY_SLACK
    incidents = []
    for incident in page:
        first_seen = first_seen_time(incident, from_creation)
        if incident.get("id") in seen or not first_seen or first_seen < oldest_new:
            continue
        seen[incident["id"]] = to_api_time(first_seen)
        incidents.append(to_cortex_incident(incident, params, first_seen))

    if len(page) == max_fetch:
        next_run = {"window_from": window_from, "window_to": window_to, "skip": skip + max_fetch}
    else:
        next_run = {"window_from": window_to}
    # Only ids first seen near the next window's start can come back as duplicates.
    keep_after = api_time(next_run["window_from"]) - 2 * BOUNDARY_SLACK
    next_run["seen_ids"] = {i: t for i, t in seen.items() if api_time(t) >= keep_after}

    demisto.debug(f"Fetched {len(incidents)} new of {len(page)} updated incidents; next run {next_run}")
    return next_run, incidents


""" MIRRORING """

# Cortex close reason for each Vision resolution, and back.
RESOLUTION_TO_CLOSE_REASON = {"REMEDIATION_DONE": "Resolved", "REMEDIATION_NOT_REQUIRED": "Other"}
MAX_MODIFIED_PAGES = 5


def get_modified_remote_data_command(client: Client, args: dict) -> GetModifiedRemoteDataResponse:
    """IDs of incidents updated in Vision since Cortex last asked."""
    last_update = required_date(GetModifiedRemoteDataArgs(args).last_update, "lastUpdate")
    where = {"AND": [{"updated_at": {"gte": to_api_time(last_update), "lte": to_api_time(datetime.now(timezone.utc))}}]}
    select = {"incidentInfo": {"id": True, "updated_at": True}}
    ids: list[str] = []
    listed = 0
    for page in range(MAX_MODIFIED_PAGES):
        response = client.list_incidents(where=where, select=select, skip=page * MAX_PAGE_SIZE, take=MAX_PAGE_SIZE)
        incidents, _ = parse_incident_list(response)
        listed += len(incidents)
        # Checked here too: where the API ignores the updated_at filter, every incident would be re-read every
        # minute, which uses up the rate limit. An incident returned without updated_at is skipped.
        for incident in incidents:
            updated = parse_api_time(incident.get("updated_at"))
            if incident.get("id") and updated and updated >= last_update:
                ids.append(incident["id"])
        if len(incidents) < MAX_PAGE_SIZE:
            break
    # Incidents with a refused change are synced once more, to report it and show Vision's status again.
    ids.extend(i for i in refused_changes() if i not in ids)
    demisto.debug(f"{len(ids)} of {listed} listed incidents modified in Vision since {last_update}: {ids}")
    return GetModifiedRemoteDataResponse(ids)


def comment_entries(comments: list[dict], since: datetime | None) -> list[dict]:
    """Vision comments added after `since`, as war room notes. Comments have no id, so time is what tells new ones."""
    entries = []
    for comment in sorted(comments, key=lambda c: c.get("created_at") or ""):
        created = parse_api_time(comment.get("created_at"))
        if since and created and created <= since:
            continue
        author = f"{comment.get('firstname') or ''} {comment.get('lastname') or ''}".strip() or "Cyble Vision"
        entries.append(
            {
                "Type": EntryType.NOTE,
                "ContentsFormat": EntryFormat.MARKDOWN,
                "Contents": f"**{author}** commented in Cyble Vision ({comment.get('created_at')}):\n\n{comment.get('content')}",
                "Note": True,
            }
        )
    return entries


def close_entry(incident: dict) -> dict:
    resolution = incident.get("resolution") or ""
    return {
        "Type": EntryType.NOTE,
        "ContentsFormat": EntryFormat.JSON,
        "Contents": {
            "dbotIncidentClose": True,
            "closeReason": RESOLUTION_TO_CLOSE_REASON.get(resolution, "Other"),
            "closeNotes": f"Closed in Cyble Vision. Resolution: {resolution or 'none'}.",
        },
    }


def get_remote_data_command(client: Client, args: dict, params: dict) -> GetRemoteDataResponse:
    """The latest copy of one Vision incident, its new comments, and a close entry when Vision closed it."""
    remote_args = GetRemoteDataArgs(args)
    incident_id = remote_args.remote_incident_id
    since = parse_date_arg(remote_args.last_update, "lastUpdate")

    data = client.get_incident(incident_id, INCIDENT_SELECT).get("data") or {}
    incident = flatten_incident(data)
    incident["attachments"] = data.get("attachments") or []

    entries = comment_entries(data.get("comments") or [], since)
    refused = pop_refused_change(incident_id)
    if refused:
        entries.append(refused_change_entry(refused, incident.get("status")))
    if incident.get("status") == "CLOSED" and argToBoolean(params.get("close_incident", False)):
        entries.append(close_entry(incident))

    demisto.debug(f"Mirroring in incident {incident_id}: status {incident.get('status')}, {len(entries)} entries")
    # The API sometimes leaves out fields such as title, status and severity. Leaving them out here too keeps
    # the values Cortex already has instead of clearing them. The mirror settings go along so the mapper keeps them.
    mirrored = {key: value for key, value in with_mapper_fields(incident).items() if value is not None}
    mirrored.update(mirror_fields(params))
    return GetRemoteDataResponse(mirrored_object=mirrored, entries=entries)


def close_resolution(delta: dict, data: dict) -> str:
    """Vision resolution for a Cortex close reason: Resolved means remediation was done."""
    close_reason = delta.get("closeReason") or data.get("closeReason") or ""
    return "REMEDIATION_DONE" if close_reason == "Resolved" else "REMEDIATION_NOT_REQUIRED"


# Status changes Vision allows (from -> to). DRAFT -> UNDER_REVIEW -> PUBLISHED / REJECTED is Cyble's review
# (Cyble analysts only); OPEN -> IN_PROGRESS -> CLOSED is the customer's flow, and CLOSED needs a resolution.
ALLOWED_STATUS_CHANGES = {
    "DRAFT": {"UNDER_REVIEW"},
    "UNDER_REVIEW": {"PUBLISHED", "REJECTED"},
    "OPEN": {"IN_PROGRESS"},
    "IN_PROGRESS": {"CLOSED"},
}
# A published incident is OPEN for the customer (filtering on PUBLISHED returns incidents shown as OPEN).
CUSTOMER_OPEN_STATUSES = {"OPEN", "PUBLISHED"}


def status_change_steps(current: str | None, target: str, resolution: str | None) -> list[str] | str:
    """The status updates that take an incident from `current` to `target`, or why Vision would refuse it."""
    if target == "CLOSED" and not resolution:
        return "Vision needs a resolution to close an incident. Set Cyble IM Resolution, then Cyble IM Status."
    if not current:
        return [target]  # the API left the status out; Vision decides
    if target in ALLOWED_STATUS_CHANGES.get("OPEN" if current in CUSTOMER_OPEN_STATUSES else current, set()):
        return [target]
    if target == "CLOSED" and current in CUSTOMER_OPEN_STATUSES:
        return ["IN_PROGRESS", "CLOSED"]  # Vision closes only from IN_PROGRESS
    allowed = ALLOWED_STATUS_CHANGES.get("OPEN" if current in CUSTOMER_OPEN_STATUSES else current)
    return f"Vision does not allow {current} to {target}. " + (
        f"From {current} it allows: {', '.join(sorted(allowed))}." if allowed else f"{current} cannot be changed."
    )


def api_error_message(error: DemistoException) -> str:
    """The message of a refused API call, such as 'Status cannot be updated from DRAFT to IN_PROGRESS'."""
    try:
        details = error.res.json().get("error") or {}
        message = (details.get("details") or {}).get("message") or details.get("message")
        return "; ".join(message) if isinstance(message, list) else str(message)
    except Exception:
        return f"HTTP {error.res.status_code}"


def refused_changes() -> dict:
    return get_integration_context().get("refused_changes") or {}


def remember_refused_change(incident_id: str, status: str, message: str) -> None:
    demisto.debug(f"Change of {incident_id} to {status} refused: {message}")
    context = get_integration_context()
    context.setdefault("refused_changes", {})[incident_id] = {"status": status, "message": message}
    set_integration_context(context)


def pop_refused_change(incident_id: str) -> dict | None:
    context = get_integration_context()
    refused = (context.get("refused_changes") or {}).pop(incident_id, None)
    if refused:
        set_integration_context(context)
    return refused


def refused_change_entry(refused: dict, vision_status: str | None) -> dict:
    now = f"Cyble IM Status shows the status in Vision again: {vision_status}." if vision_status else ""
    return {
        "Type": EntryType.NOTE,
        "ContentsFormat": EntryFormat.MARKDOWN,
        "Contents": f"**Cyble Vision did not accept the change to {refused['status']}.** {refused['message']} {now}".strip(),
        "Note": True,
    }


def update_remote_system_command(client: Client, args: dict, params: dict) -> str:
    """Sends a Cortex close, or a status or resolution set through the outgoing mapper, to Vision.

    Comments typed in Cortex are not sent: the API has no endpoint to add a comment.
    """
    parsed = UpdateRemoteSystemArgs(args)
    incident_id = parsed.remote_incident_id
    delta = parsed.delta or {}
    data = parsed.data or {}
    demisto.debug(
        f"update-remote-system for {incident_id}: changed={parsed.incident_changed}, Cortex status={parsed.inc_status}, "
        f"delta={delta}, mapped status={data.get('status')}, mapped resolution={data.get('resolution')}"
    )
    if not parsed.incident_changed:
        return incident_id

    status, resolution, reason = None, None, None
    mapped_status = str(delta.get("status") or "").upper()
    mapped_resolution = str(delta.get("resolution") or data.get("resolution") or "").upper()
    if parsed.inc_status == IncidentStatus.DONE and argToBoolean(params.get("close_out", False)):
        status = "CLOSED"
        resolution = close_resolution(delta, data)
        reason = delta.get("closeNotes") or data.get("closeNotes") or "Closed in Cortex."
    elif mapped_status in STATUSES:
        # A status set in Cortex (Cyble IM Status), with the resolution (Cyble IM Resolution) and the
        # reason typed alongside it (Cyble IM Status Change Reason). Vision takes a resolution only as part
        # of a status change: the status is required, and setting the status the incident already has is refused.
        status = mapped_status
        if "resolution" in delta or status == "CLOSED":
            resolution = mapped_resolution if mapped_resolution in RESOLUTIONS else None
        reason = delta.get("reason") or data.get("reason") or None
    if status not in STATUSES:
        demisto.debug(
            f"Nothing sent for {incident_id}: Vision only takes a status change (with an optional resolution and reason) "
            f"or a Cortex close. Changed fields: {list(delta)}."
        )
        return incident_id

    # Skip when Vision already has this, so a change mirrored in from Vision (such as a close) is not sent back.
    current = flatten_incident(client.get_incident(incident_id, INCIDENT_SELECT).get("data") or {}).get("status")
    if current == status:
        demisto.debug(f"Incident {incident_id} is already {status} in Vision; Vision refuses a change to the same status")
        return incident_id

    # A refused change is reported in the war room on the next sync instead of being retried every minute.
    steps = status_change_steps(current, status, resolution)
    if isinstance(steps, str):
        remember_refused_change(incident_id, status, steps)
        return incident_id
    try:
        for step in steps:
            client.update_incident_status(
                incident_id, status=step, reason=reason, resolution=resolution if step == "CLOSED" else None
            )
            demisto.debug(f"Set incident {incident_id} to {step} {resolution if step == 'CLOSED' else ''} in Vision")
    except DemistoException as e:
        if e.res is None or e.res.status_code not in (400, 403, 404, 409, 422):
            raise  # network or server errors are retried by Cortex
        remember_refused_change(incident_id, status, api_error_message(e))
    return incident_id


def get_mapping_fields_command() -> GetMappingFieldsResponse:
    """Vision fields the outgoing mapper can write."""
    scheme = SchemeTypeMapping(type_name="Cyble Incident")
    scheme.add_field("status", f"New status: {', '.join(STATUSES)}.")
    scheme.add_field("resolution", f"Resolution: {', '.join(RESOLUTIONS)}.")
    scheme.add_field("reason", "Reason for the status or resolution change.")
    return GetMappingFieldsResponse([scheme])


""" MAIN """


def main() -> None:  # pragma: no cover
    params = demisto.params()
    args = demisto.args()
    command = demisto.command()
    demisto.debug(f"Command being called is {command}")

    commands = {
        "cyble-im-incident-list": list_incidents_command,
        "cyble-im-incident-get": get_incident_command,
        "cyble-im-incident-alerts-list": list_incident_alerts_command,
        "cyble-im-incident-status-update": update_incident_status_command,
    }

    try:
        client = Client(
            base_url=params.get("url", ""),
            api_key=params.get("credentials", {}).get("password", ""),
            verify=not params.get("insecure", False),
            proxy=params.get("proxy", False),
        )

        if command == "test-module":
            result = test_module(client)
            if result == "ok" and params.get("isFetch"):
                fetch_incidents(client, params, {})  # checks the fetch settings too
            return_results(result)
        elif command == "fetch-incidents":
            next_run, incidents = fetch_incidents(client, params, demisto.getLastRun())
            demisto.setLastRun(next_run)
            demisto.incidents(incidents)
        elif command == "get-modified-remote-data":
            return_results(get_modified_remote_data_command(client, args))
        elif command == "get-remote-data":
            return_results(get_remote_data_command(client, args, params))
        elif command == "update-remote-system":
            return_results(update_remote_system_command(client, args, params))
        elif command == "get-mapping-fields":
            return_results(get_mapping_fields_command())
        elif command in commands:
            return_results(commands[command](client, args))
        else:
            raise NotImplementedError(f"Command {command} is not implemented.")

    except Exception as e:
        return_error(f"Failed to execute {command} command.\nError:\n{e}")


if __name__ in ("__main__", "__builtin__", "builtins"):
    main()
