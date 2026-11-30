Pull Cyble Vision incidents into Cortex and keep their status in sync with Vision.

## Configure Cyble Incident Management in Cortex

| **Parameter** | **Required** |
| --- | --- |
| Server URL | True |
| API Key | True |
| Trust any certificate (not secure) | False |
| Use system proxy settings | False |
| Fetch incidents | False |
| Incident type | False |
| Incidents Fetch Interval | False |
| First fetch time | False |
| Maximum incidents per fetch | False |
| Statuses to fetch | False |
| Severities to fetch | False |
| Services to fetch | False |
| Incident Mirroring Direction | False |
| Close the Cortex incident when it is closed in Cyble Vision | False |
| Close the Cyble Vision incident when it is closed in Cortex | False |

## Fetching incidents

Each fetch reads the Vision incidents updated since the previous fetch and creates a Cortex incident for each one published since then. Incidents under review in Cyble are not fetched. The status, severity and service filters are checked when an incident is published.

## Mirroring

- **Incoming:** status, severity and other incident fields, plus new Vision comments as war room notes. When Vision closes the incident, the Cortex incident is closed (if enabled).
- **Outgoing:** closing the incident in Cortex closes it in Vision (if enabled). The close reason *Resolved* becomes `REMEDIATION_DONE`, any other reason `REMEDIATION_NOT_REQUIRED`, and the close notes are sent as the reason. A status of `IN_PROGRESS` or `CLOSED` set through the outgoing mapper is sent too.
- Comments added in Cortex are not sent to Vision: the API has no endpoint for adding comments.

## Commands

| **Command** | **What it does** |
| --- | --- |
| cyble-im-incident-list | List incidents, filtered by status, severity, service, module and creation time. |
| cyble-im-incident-get | Get one incident with its comments and attachments. |
| cyble-im-incident-alerts-list | List the Vision alerts linked to an incident. |
| cyble-im-incident-create | Create an incident from Vision alerts. |
| cyble-im-incident-status-update | Change an incident's status, with a resolution when closing. |

Full command reference with examples follows in a later version of this pack.
