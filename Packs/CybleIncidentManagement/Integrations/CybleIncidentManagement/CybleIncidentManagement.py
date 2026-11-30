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
STATUSES = ["UNDER_REVIEW", "PUBLISHED", "IN_PROGRESS", "CLOSED"]
UPDATABLE_STATUSES = ["IN_PROGRESS", "CLOSED"]
RESOLUTIONS = ["REMEDIATION_DONE", "REMEDIATION_NOT_REQUIRED"]

MAX_PAGE_SIZE = 1000
INCIDENT_HEADERS = ["id", "title", "severity", "status", "resolution", "alerts", "created_at", "updated_at", "reviewed_at"]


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

    def create_incident(self, title: str, reason: str, severity: str, alert_ids: list, service: str) -> dict:
        """POST /incident: a new incident grouping the given Vision alerts."""
        body = {"title": title, "reason": reason, "severity": severity, "alert_ids": alert_ids, "service": service}
        return self._http_request("POST", "/incident", json_data=body)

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
    """An incident for a readable table: alert ids shown as a count."""
    return {**incident, "alerts": len(incident.get("alert_ids") or [])}


""" COMMANDS """


def test_module(client: Client) -> str:
    """Lists one incident to check the URL, the API key and the Incident Management subscription."""
    try:
        client.list_incidents(where={"AND": []}, select=TEST_SELECT, take=1)
    except DemistoException as e:
        status = e.res.status_code if e.res is not None else None
        if status == 401:
            return "Authorization error: check the API key."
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
        headers=INCIDENT_HEADERS + ["reason", "services", "alert_types"],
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
        headers=["id", "title", "service", "keyword_name", "severity", "status", "created_at"],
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


def create_incident_command(client: Client, args: dict) -> CommandResults:
    alert_ids = argToList(args.get("alert_ids"))
    if not alert_ids:
        raise DemistoException("alert_ids must contain at least one Vision alert id.")
    severity = choice_list(args.get("severity"), SEVERITIES, "severity")
    if len(severity) != 1:
        raise DemistoException(f"severity must be one of: {', '.join(SEVERITIES)}.")

    response = client.create_incident(
        title=args["title"],
        reason=args["reason"],
        severity=severity[0],
        alert_ids=alert_ids,
        service=args["service"],
    )
    incident = response.get("data") or {}

    return CommandResults(
        outputs_prefix=f"{OUTPUT_PREFIX}.Incident",
        outputs_key_field="id",
        outputs=incident,
        readable_output=tableToMarkdown(
            f"Created Cyble Vision incident {incident.get('id')}",
            incident_row(incident),
            headers=INCIDENT_HEADERS,
            headerTransform=string_to_table_header,
            removeNull=True,
        ),
        raw_response=response,
    )


def update_incident_status_command(client: Client, args: dict) -> CommandResults:
    incident_id = args["incident_id"]
    status = choice_list(args.get("status"), UPDATABLE_STATUSES, "status")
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
        "cyble-im-incident-create": create_incident_command,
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
            return_results(test_module(client))
        elif command in commands:
            return_results(commands[command](client, args))
        else:
            raise NotImplementedError(f"Command {command} is not implemented.")

    except Exception as e:
        return_error(f"Failed to execute {command} command.\nError:\n{e}")


if __name__ in ("__main__", "__builtin__", "builtins"):
    main()
