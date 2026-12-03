Pull Cyble Vision incidents into Cortex and keep their status in sync with Vision.

Cyble Vision groups related alerts (leaked credentials, phishing domains, dark web mentions and so on) into incidents. This integration fetches those incidents into Cortex XSOAR and Cortex XSIAM on an interval and keeps them in sync with Vision both ways.

The API key needs access to the Cyble Vision Incident Management service.

## Configure Cyble Incident Management in Cortex


| **Parameter** | **Description** | **Required** |
| --- | --- | --- |
| Server URL |  | True |
| API Key |  | True |
| Trust any certificate (not secure) |  | False |
| Use system proxy settings |  | False |
| Fetch incidents |  | False |
| Incident type |  | False |
| Incidents Fetch Interval |  | False |
| First fetch time | How far back the first fetch goes, for example "3 days" or "2026-11-01T00:00:00Z". Incidents published before this are not fetched. | False |
| Maximum incidents per fetch | 1 to 200. | False |
| Statuses to fetch | Leave empty to fetch all statuses. Checked when the incident first appears in Vision. | False |
| Severities to fetch | Leave empty to fetch all severities. | False |
| Services to fetch | Comma-separated Vision services, for example darkweb_data_breaches. Leave empty to fetch all. | False |
| Incident Mirroring Direction | Incoming brings Vision status, severity and comment changes into Cortex. Outgoing sends Cortex closes and status, resolution and reason changes to Vision. | False |
| Close the Cortex incident when it is closed in Cyble Vision |  | False |
| Close the Cyble Vision incident when it is closed in Cortex |  | False |

## Fetching incidents

Each fetch reads the Vision incidents updated since the previous fetch and creates a Cortex incident (an alert in Cortex XSIAM) of type **Cyble Incident** for each one that is new since then.

- All 7 Vision statuses can be fetched: `OPEN`, `IN_PROGRESS`, `CLOSED`, `UNDER_REVIEW`, `REJECTED`, `PUBLISHED` and `DRAFT`. Leaving **Statuses to fetch**, **Severities to fetch** or **Services to fetch** empty fetches all.
- When `DRAFT` or `UNDER_REVIEW` is fetched (or no status is picked), an incident is fetched when it is created and its incident time is the creation time. Otherwise it is fetched when Cyble publishes it and its incident time is the publish time.
- The filters are checked when the incident is first fetched. An incident that matches a filter only later (for example, raised from MEDIUM to HIGH) is not fetched.
- Vision severities map to Cortex severities: LOW 1, MEDIUM 2, HIGH 3, CRITICAL 4.

## Incident fields

The pack adds the **Cyble Incident** type, a layout and these fields, filled by the **Cyble Incident Management - Incoming Mapper**:

| **Field** | **From Vision** |
| --- | --- |
| Cyble IM Incident ID | Incident ID |
| Cyble IM Status | Status |
| Cyble IM Resolution | Resolution when closed |
| Cyble IM Reason | Why the incident was raised |
| Cyble IM Alert IDs | IDs of the alerts in the incident |
| Cyble IM Services | Services of the alerts |
| Cyble IM Alert Types | Types of the alerts |
| Cyble IM Published At | When the incident was published |
| Cyble IM Reviewed By | Cyble reviewer |
| Cyble IM Closed At | When the incident was closed |

**Cyble IM Status Change Reason** is filled in by the analyst, not by Vision: it is sent to Vision as the reason for a status or resolution change made in the same edit.

## Mirroring

Set **Incident Mirroring Direction** on the instance. Mirroring applies to incidents fetched after it is set.

- **Incoming (Vision to Cortex):** status, severity and the other incident fields, plus new Vision comments as war room notes. When Vision closes the incident, the Cortex incident is closed too (if **Close the Cortex incident when it is closed in Cyble Vision** is selected): `REMEDIATION_DONE` becomes the close reason *Resolved*, `REMEDIATION_NOT_REQUIRED` becomes *Other*.
- **Outgoing (Cortex to Vision)**, through the **Cyble Incident Management - Outgoing Mapper**:
  - Changing **Cyble IM Status** sends that status. Vision decides which status changes are allowed (for example, a `DRAFT` incident cannot go straight to `IN_PROGRESS`) and refuses a change to the status the incident already has.
  - **Cyble IM Resolution** and **Cyble IM Status Change Reason**, filled in the same edit as the status change, are sent with it. Vision takes a resolution and a reason only as part of a status change, so changing them alone sends nothing; a resolution is normally set when the status changes to `CLOSED`.
  - Closing the incident in Cortex closes it in Vision (if **Close the Cyble Vision incident when it is closed in Cortex** is selected). The close reason *Resolved* becomes `REMEDIATION_DONE` and any other reason `REMEDIATION_NOT_REQUIRED`; the close notes are sent as the reason.
  - Severity, title and other fields cannot be changed through the Vision API and stay in Cortex.
- Comments added in Cortex are not sent to Vision.

## Commands

You can execute these commands from the CLI, as part of an automation, or in a playbook.
After you successfully execute a command, a DBot message appears in the War Room with the command details.

### cyble-im-incident-list

***
List Cyble Vision incidents, newest first.

#### Base Command

`cyble-im-incident-list`

#### Input

| **Argument Name** | **Description** | **Required** |
| --- | --- | --- |
| status | Comma-separated statuses to include. Possible values are: OPEN, IN_PROGRESS, CLOSED, UNDER_REVIEW, REJECTED, PUBLISHED, DRAFT. | Optional | 
| severity | Comma-separated severities to include. Possible values are: LOW, MEDIUM, HIGH, CRITICAL. | Optional | 
| service | Comma-separated Vision services to include, for example darkweb_data_breaches. | Optional | 
| module | Comma-separated Vision modules to include, for example darkweb_intelligence. | Optional | 
| created_from | Only incidents created at or after this time, for example "7 days" or 2026-11-01T00:00:00Z. | Optional | 
| created_to | Only incidents created at or before this time. Defaults to now when created_from is set. | Optional | 
| page | Page number, starting at 1. Default is 1. | Optional | 
| page_size | Results per page (1-1000). Default is 50. | Optional | 

#### Context Output

| **Path** | **Type** | **Description** |
| --- | --- | --- |
| CybleIncidentManagement.Incident.id | String | Incident ID, for example CY00021793342818458. | 
| CybleIncidentManagement.Incident.title | String | Incident title. | 
| CybleIncidentManagement.Incident.status | String | Incident status \(OPEN, IN_PROGRESS, CLOSED, UNDER_REVIEW, REJECTED, PUBLISHED, DRAFT\). | 
| CybleIncidentManagement.Incident.severity | String | Incident severity \(LOW, MEDIUM, HIGH, CRITICAL\). | 
| CybleIncidentManagement.Incident.reason | String | Why the incident was raised. | 
| CybleIncidentManagement.Incident.resolution | String | Resolution when closed \(REMEDIATION_DONE, REMEDIATION_NOT_REQUIRED\). | 
| CybleIncidentManagement.Incident.alert_ids | Unknown | IDs of the Vision alerts in the incident. | 
| CybleIncidentManagement.Incident.created_at | Date | When the incident was created. | 
| CybleIncidentManagement.Incident.updated_at | Date | When the incident was last updated. | 
| CybleIncidentManagement.Incident.reviewed_at | Date | When Cyble reviewed \(published\) the incident. | 
| CybleIncidentManagement.Incident.closed_at | Date | When the incident was closed. | 
| CybleIncidentManagement.Incident.created_by | String | ID of the user who created the incident. | 
| CybleIncidentManagement.Incident.closed_by | String | ID of the user who closed the incident. | 
| CybleIncidentManagement.Incident.reviewed_by | String | ID of the user who reviewed the incident. | 
| CybleIncidentManagement.Incident.is_published | Boolean | Whether the incident is published to the customer. | 
| CybleIncidentManagement.Incident.services | Unknown | Number of linked alerts per Vision service. | 
| CybleIncidentManagement.Incident.alert_types | Unknown | Number of linked alerts per alert type. | 

#### Command example
```!cyble-im-incident-list status=PUBLISHED,IN_PROGRESS severity=HIGH,CRITICAL created_from="400 days" page_size=3```
#### Context Example
```json
{
    "CybleIncidentManagement": {
        "Incident": [
            {
                "id": "CY00021793342818458",
                "title": "Leaked credentials for example.com",
                "status": "IN_PROGRESS",
                "severity": "HIGH",
                "reason": "Employee credentials found on a dark web forum",
                "resolution": null,
                "alert_ids": [
                    "0b6e5c1a-2f4d-5e8a-9c3b-7d1e2f3a4b5c",
                    "1c7f6d2b-3a5e-5f9b-8d4c-8e2f3a4b5c6d"
                ],
                "created_at": "2026-10-30T06:46:58.457Z",
                "updated_at": "2026-11-12T12:47:42.060Z",
                "reviewed_at": "2026-10-30T06:47:45.637Z",
                "is_published": true,
                "services": {
                    "darkweb_data_breaches": 2
                },
                "alert_types": {
                    "darkweb_intelligence": 2
                }
            },
            {
                "id": "CY00021792741620861",
                "title": "Phishing domain impersonating example.com",
                "status": "PUBLISHED",
                "severity": "CRITICAL",
                "reason": "Employee credentials found on a dark web forum",
                "resolution": null,
                "alert_ids": [
                    "0b6e5c1a-2f4d-5e8a-9c3b-7d1e2f3a4b5c"
                ],
                "created_at": "2026-10-23T07:47:00.860Z",
                "updated_at": "2026-11-13T04:43:14.711Z",
                "reviewed_at": "2026-10-23T07:48:50.157Z",
                "is_published": true,
                "services": {
                    "phishing": 1
                },
                "alert_types": {
                    "brand_intelligence": 1
                }
            }
        ]
    }
}
```

#### Human Readable Output

>### Cyble Vision incidents (page 1, 2 of 2)
>|Id|Title|Severity|Status|Alerts|Created At|Updated At|Reviewed At|
>|---|---|---|---|---|---|---|---|
>| CY00021793342818458 | Leaked credentials for example.com | HIGH | IN_PROGRESS | 2 | 2026-10-30T06:46:58.457Z | 2026-11-12T12:47:42.060Z | 2026-10-30T06:47:45.637Z |
>| CY00021792741620861 | Phishing domain impersonating example.com | CRITICAL | PUBLISHED | 1 | 2026-10-23T07:47:00.860Z | 2026-11-13T04:43:14.711Z | 2026-10-23T07:48:50.157Z |

### cyble-im-incident-get

***
Get a Cyble Vision incident with its comments and attachments.

#### Base Command

`cyble-im-incident-get`

#### Input

| **Argument Name** | **Description** | **Required** |
| --- | --- | --- |
| incident_id | Incident ID, for example CY00021793342818458. | Required | 

#### Context Output

| **Path** | **Type** | **Description** |
| --- | --- | --- |
| CybleIncidentManagement.Incident.id | String | Incident ID, for example CY00021793342818458. | 
| CybleIncidentManagement.Incident.title | String | Incident title. | 
| CybleIncidentManagement.Incident.status | String | Incident status \(OPEN, IN_PROGRESS, CLOSED, UNDER_REVIEW, REJECTED, PUBLISHED, DRAFT\). | 
| CybleIncidentManagement.Incident.severity | String | Incident severity \(LOW, MEDIUM, HIGH, CRITICAL\). | 
| CybleIncidentManagement.Incident.reason | String | Why the incident was raised. | 
| CybleIncidentManagement.Incident.resolution | String | Resolution when closed \(REMEDIATION_DONE, REMEDIATION_NOT_REQUIRED\). | 
| CybleIncidentManagement.Incident.alert_ids | Unknown | IDs of the Vision alerts in the incident. | 
| CybleIncidentManagement.Incident.created_at | Date | When the incident was created. | 
| CybleIncidentManagement.Incident.updated_at | Date | When the incident was last updated. | 
| CybleIncidentManagement.Incident.reviewed_at | Date | When Cyble reviewed \(published\) the incident. | 
| CybleIncidentManagement.Incident.closed_at | Date | When the incident was closed. | 
| CybleIncidentManagement.Incident.created_by | String | ID of the user who created the incident. | 
| CybleIncidentManagement.Incident.closed_by | String | ID of the user who closed the incident. | 
| CybleIncidentManagement.Incident.reviewed_by | String | ID of the user who reviewed the incident. | 
| CybleIncidentManagement.Incident.is_published | Boolean | Whether the incident is published to the customer. | 
| CybleIncidentManagement.Incident.services | Unknown | Number of linked alerts per Vision service. | 
| CybleIncidentManagement.Incident.alert_types | Unknown | Number of linked alerts per alert type. | 
| CybleIncidentManagement.Incident.comments.created_at | Date | When the comment was added. | 
| CybleIncidentManagement.Incident.comments.content | String | Comment text. | 
| CybleIncidentManagement.Incident.comments.firstname | String | Comment author's first name. | 
| CybleIncidentManagement.Incident.comments.lastname | String | Comment author's last name. | 
| CybleIncidentManagement.Incident.attachments.category | String | Attachment category. | 
| CybleIncidentManagement.Incident.attachments.signed_url | String | Temporary download link of the attachment. | 

#### Command example
```!cyble-im-incident-get incident_id=CY00021793342818458```
#### Context Example
```json
{
    "CybleIncidentManagement": {
        "Incident": {
            "id": "CY00021793342818458",
            "title": "Leaked credentials for example.com",
            "status": "IN_PROGRESS",
            "severity": "HIGH",
            "reason": "Employee credentials found on a dark web forum",
            "resolution": null,
            "alert_ids": [
                "0b6e5c1a-2f4d-5e8a-9c3b-7d1e2f3a4b5c",
                "1c7f6d2b-3a5e-5f9b-8d4c-8e2f3a4b5c6d"
            ],
            "created_at": "2026-10-30T06:46:58.457Z",
            "updated_at": "2026-11-12T12:47:42.060Z",
            "reviewed_at": "2026-10-30T06:47:45.637Z",
            "is_published": true,
            "services": {
                "darkweb_data_breaches": 2
            },
            "alert_types": {
                "darkweb_intelligence": 2
            },
            "comments": [
                {
                    "created_at": "2026-11-12T06:05:36.556Z",
                    "content": "Resetting the affected passwords.",
                    "firstname": "Jane",
                    "lastname": "Doe"
                }
            ],
            "attachments": []
        }
    }
}
```

#### Human Readable Output

>### Cyble Vision incident CY00021793342818458
>|Id|Title|Severity|Status|Alerts|Created At|Updated At|Reviewed At|Reason|Services|Alert Types|
>|---|---|---|---|---|---|---|---|---|---|---|
>| CY00021793342818458 | Leaked credentials for example.com | HIGH | IN_PROGRESS | 2 | 2026-10-30T06:46:58.457Z | 2026-11-12T12:47:42.060Z | 2026-10-30T06:47:45.637Z | Employee credentials found on a dark web forum | darkweb_data_breaches: 2 | darkweb_intelligence: 2 |
>### Comments
>|Created At|Author|Content|
>|---|---|---|
>| 2026-11-12T06:05:36.556Z | Jane Doe | Resetting the affected passwords. |

### cyble-im-incident-alerts-list

***
List the Vision alerts linked to a Cyble Vision incident.

#### Base Command

`cyble-im-incident-alerts-list`

#### Input

| **Argument Name** | **Description** | **Required** |
| --- | --- | --- |
| incident_id | Incident ID. | Required | 
| page | Page number, starting at 1. Default is 1. | Optional | 
| page_size | Results per page (1-1000). Default is 50. | Optional | 

#### Context Output

| **Path** | **Type** | **Description** |
| --- | --- | --- |
| CybleIncidentManagement.IncidentAlert.id | String | Alert ID. | 
| CybleIncidentManagement.IncidentAlert.incident_id | String | ID of the incident the alert belongs to. | 
| CybleIncidentManagement.IncidentAlert.title | String | Alert title. | 
| CybleIncidentManagement.IncidentAlert.service | String | Vision service of the alert. | 
| CybleIncidentManagement.IncidentAlert.keyword_name | String | Monitored keyword that matched. | 
| CybleIncidentManagement.IncidentAlert.severity | String | Alert severity set by Cyble. | 
| CybleIncidentManagement.IncidentAlert.user_severity | String | Alert severity set by the customer. | 
| CybleIncidentManagement.IncidentAlert.risk_score | Number | Risk score of the alert. | 
| CybleIncidentManagement.IncidentAlert.status | String | Alert status in Vision. | 
| CybleIncidentManagement.IncidentAlert.description | String | Alert description. | 
| CybleIncidentManagement.IncidentAlert.tags | Unknown | Alert tags. | 
| CybleIncidentManagement.IncidentAlert.guidance | Unknown | Impact and recommended remediation for the alert. | 
| CybleIncidentManagement.IncidentAlert.assignee_id | String | ID of the user the alert is assigned to. | 
| CybleIncidentManagement.IncidentAlert.assignment_date | Date | When the alert was assigned. | 
| CybleIncidentManagement.IncidentAlert.archive_date | Date | When the alert was archived. | 
| CybleIncidentManagement.IncidentAlert.created_at | Date | When the alert was created. | 
| CybleIncidentManagement.IncidentAlert.updated_at | Date | When the alert was last updated. | 
| CybleIncidentManagement.IncidentAlert.deleted_at | Date | When the alert was deleted. | 
| CybleIncidentManagement.IncidentAlert.created_by | String | ID of the user who created the alert. | 
| CybleIncidentManagement.IncidentAlert.updated_by_id | String | ID of the user who last updated the alert. | 
| CybleIncidentManagement.IncidentAlert.data_id | String | ID of the alert's data record. | 
| CybleIncidentManagement.IncidentAlert.entity_id | String | ID of the alert's entity. | 
| CybleIncidentManagement.IncidentAlert.entity_type | String | Type of the alert's entity. | 
| CybleIncidentManagement.IncidentAlert.bucket_id | String | ID of the bucket the alert belongs to. | 
| CybleIncidentManagement.IncidentAlert.bucket_name | String | Name of the bucket the alert belongs to. | 
| CybleIncidentManagement.IncidentAlert.company_id | String | ID of the customer company. | 

#### Command example
```!cyble-im-incident-alerts-list incident_id=CY00021793342818458 page_size=2```
#### Context Example
```json
{
    "CybleIncidentManagement": {
        "IncidentAlert": [
            {
                "id": "0b6e5c1a-2f4d-5e8a-9c3b-7d1e2f3a4b5c",
                "title": "Credentials of example.com on a dark web forum",
                "service": "darkweb_data_breaches",
                "keyword_name": "example.com",
                "severity": "HIGH",
                "status": "UNREVIEWED",
                "created_at": "2026-10-29T18:02:11.000Z",
                "incident_id": "CY00021793342818458"
            },
            {
                "id": "1c7f6d2b-3a5e-5f9b-8d4c-8e2f3a4b5c6d",
                "title": "Combolist with example.com accounts",
                "service": "darkweb_data_breaches",
                "keyword_name": "example.com",
                "severity": "HIGH",
                "status": "UNREVIEWED",
                "created_at": "2026-10-29T18:02:11.000Z",
                "incident_id": "CY00021793342818458"
            }
        ]
    }
}
```

#### Human Readable Output

>### Alerts of Cyble Vision incident CY00021793342818458 (page 1)
>|Id|Title|Service|Keyword Name|Severity|Status|Created At|
>|---|---|---|---|---|---|---|
>| 0b6e5c1a-2f4d-5e8a-9c3b-7d1e2f3a4b5c | Credentials of example.com on a dark web forum | darkweb_data_breaches | example.com | HIGH | UNREVIEWED | 2026-10-29T18:02:11.000Z |
>| 1c7f6d2b-3a5e-5f9b-8d4c-8e2f3a4b5c6d | Combolist with example.com accounts | darkweb_data_breaches | example.com | HIGH | UNREVIEWED | 2026-10-29T18:02:11.000Z |

### cyble-im-incident-create

***
Create a Cyble Vision incident from Vision alerts.

#### Base Command

`cyble-im-incident-create`

#### Input

| **Argument Name** | **Description** | **Required** |
| --- | --- | --- |
| title | Incident title. | Required | 
| reason | Why the incident is raised. | Required | 
| severity | Incident severity. Possible values are: LOW, MEDIUM, HIGH, CRITICAL. | Required | 
| alert_ids | Comma-separated Vision alert IDs to include in the incident. | Required | 
| service | Vision service of the alerts, for example darkweb_data_breaches. | Required | 

#### Context Output

| **Path** | **Type** | **Description** |
| --- | --- | --- |
| CybleIncidentManagement.Incident.id | String | Incident ID, for example CY00021793342818458. | 
| CybleIncidentManagement.Incident.title | String | Incident title. | 
| CybleIncidentManagement.Incident.status | String | Incident status \(OPEN, IN_PROGRESS, CLOSED, UNDER_REVIEW, REJECTED, PUBLISHED, DRAFT\). | 
| CybleIncidentManagement.Incident.severity | String | Incident severity \(LOW, MEDIUM, HIGH, CRITICAL\). | 
| CybleIncidentManagement.Incident.reason | String | Why the incident was raised. | 
| CybleIncidentManagement.Incident.resolution | String | Resolution when closed \(REMEDIATION_DONE, REMEDIATION_NOT_REQUIRED\). | 
| CybleIncidentManagement.Incident.alert_ids | Unknown | IDs of the Vision alerts in the incident. | 
| CybleIncidentManagement.Incident.created_at | Date | When the incident was created. | 
| CybleIncidentManagement.Incident.updated_at | Date | When the incident was last updated. | 
| CybleIncidentManagement.Incident.reviewed_at | Date | When Cyble reviewed \(published\) the incident. | 
| CybleIncidentManagement.Incident.closed_at | Date | When the incident was closed. | 
| CybleIncidentManagement.Incident.created_by | String | ID of the user who created the incident. | 
| CybleIncidentManagement.Incident.closed_by | String | ID of the user who closed the incident. | 
| CybleIncidentManagement.Incident.reviewed_by | String | ID of the user who reviewed the incident. | 
| CybleIncidentManagement.Incident.is_published | Boolean | Whether the incident is published to the customer. | 
| CybleIncidentManagement.Incident.services | Unknown | Number of linked alerts per Vision service. | 
| CybleIncidentManagement.Incident.alert_types | Unknown | Number of linked alerts per alert type. | 

#### Command example
```!cyble-im-incident-create title="Leaked credentials for example.com" reason="Credentials found on a dark web forum" severity=HIGH alert_ids=0b6e5c1a-2f4d-5e8a-9c3b-7d1e2f3a4b5c,1c7f6d2b-3a5e-5f9b-8d4c-8e2f3a4b5c6d service=darkweb_data_breaches```
#### Context Example
```json
{
    "CybleIncidentManagement": {
        "Incident": {
            "id": "CY00021794550000001",
            "title": "Leaked credentials for example.com",
            "status": "OPEN",
            "severity": "HIGH",
            "reason": "Employee credentials found on a dark web forum",
            "resolution": null,
            "alert_ids": [
                "0b6e5c1a-2f4d-5e8a-9c3b-7d1e2f3a4b5c",
                "1c7f6d2b-3a5e-5f9b-8d4c-8e2f3a4b5c6d"
            ],
            "created_at": "2026-11-30T08:00:00.000Z",
            "updated_at": "2026-11-30T08:00:00.000Z",
            "reviewed_at": null,
            "is_published": null
        }
    }
}
```

#### Human Readable Output

>### Created Cyble Vision incident CY00021794550000001
>|Id|Title|Severity|Status|Alerts|Created At|Updated At|
>|---|---|---|---|---|---|---|
>| CY00021794550000001 | Leaked credentials for example.com | HIGH | OPEN | 2 | 2026-11-30T08:00:00.000Z | 2026-11-30T08:00:00.000Z |

### cyble-im-incident-status-update

***
Change the status of a Cyble Vision incident.

#### Base Command

`cyble-im-incident-status-update`

#### Input

| **Argument Name** | **Description** | **Required** |
| --- | --- | --- |
| incident_id | Incident ID. | Required | 
| status | New status. Possible values are: OPEN, IN_PROGRESS, CLOSED, UNDER_REVIEW, REJECTED, PUBLISHED, DRAFT. | Required | 
| resolution | Resolution, usually set when closing. Possible values are: REMEDIATION_DONE, REMEDIATION_NOT_REQUIRED. | Optional | 
| reason | Note explaining the change. | Optional | 

#### Context Output

| **Path** | **Type** | **Description** |
| --- | --- | --- |
| CybleIncidentManagement.Incident.id | String | Incident ID, for example CY00021793342818458. | 
| CybleIncidentManagement.Incident.title | String | Incident title. | 
| CybleIncidentManagement.Incident.status | String | Incident status \(OPEN, IN_PROGRESS, CLOSED, UNDER_REVIEW, REJECTED, PUBLISHED, DRAFT\). | 
| CybleIncidentManagement.Incident.severity | String | Incident severity \(LOW, MEDIUM, HIGH, CRITICAL\). | 
| CybleIncidentManagement.Incident.reason | String | Why the incident was raised. | 
| CybleIncidentManagement.Incident.resolution | String | Resolution when closed \(REMEDIATION_DONE, REMEDIATION_NOT_REQUIRED\). | 
| CybleIncidentManagement.Incident.alert_ids | Unknown | IDs of the Vision alerts in the incident. | 
| CybleIncidentManagement.Incident.created_at | Date | When the incident was created. | 
| CybleIncidentManagement.Incident.updated_at | Date | When the incident was last updated. | 
| CybleIncidentManagement.Incident.reviewed_at | Date | When Cyble reviewed \(published\) the incident. | 
| CybleIncidentManagement.Incident.closed_at | Date | When the incident was closed. | 
| CybleIncidentManagement.Incident.created_by | String | ID of the user who created the incident. | 
| CybleIncidentManagement.Incident.closed_by | String | ID of the user who closed the incident. | 
| CybleIncidentManagement.Incident.reviewed_by | String | ID of the user who reviewed the incident. | 
| CybleIncidentManagement.Incident.is_published | Boolean | Whether the incident is published to the customer. | 
| CybleIncidentManagement.Incident.services | Unknown | Number of linked alerts per Vision service. | 
| CybleIncidentManagement.Incident.alert_types | Unknown | Number of linked alerts per alert type. | 

#### Command example
```!cyble-im-incident-status-update incident_id=CY00021793342818458 status=CLOSED resolution=REMEDIATION_DONE reason="Passwords reset"```
#### Context Example
```json
{
    "CybleIncidentManagement": {
        "Incident": {
            "id": "CY00021793342818458",
            "title": "Leaked credentials for example.com",
            "status": "CLOSED",
            "severity": "HIGH",
            "reason": "Employee credentials found on a dark web forum",
            "resolution": "REMEDIATION_DONE",
            "alert_ids": [
                "0b6e5c1a-2f4d-5e8a-9c3b-7d1e2f3a4b5c",
                "1c7f6d2b-3a5e-5f9b-8d4c-8e2f3a4b5c6d"
            ],
            "created_at": "2026-10-30T06:46:58.457Z",
            "updated_at": "2026-11-12T12:47:42.060Z",
            "reviewed_at": "2026-10-30T06:47:45.637Z",
            "is_published": true,
            "closed_at": "2026-11-30T09:00:00.000Z"
        }
    }
}
```

#### Human Readable Output

>### Cyble Vision incident CY00021793342818458 is now CLOSED
>|Id|Title|Severity|Status|Resolution|Alerts|Created At|Updated At|Reviewed At|
>|---|---|---|---|---|---|---|---|---|
>| CY00021793342818458 | Leaked credentials for example.com | HIGH | CLOSED | REMEDIATION_DONE | 2 | 2026-10-30T06:46:58.457Z | 2026-11-12T12:47:42.060Z | 2026-10-30T06:47:45.637Z |

### get-remote-data

***
Gets the latest data of a Cyble Vision incident, for incoming mirroring. Used by Cortex, not run by analysts.

#### Base Command

`get-remote-data`

#### Input

| **Argument Name** | **Description** | **Required** |
| --- | --- | --- |
| id | The Vision incident ID. | Required | 
| lastUpdate | Time of the last update. Only comments added after it are returned. Default is 0. | Required | 

#### Context Output

There is no context output for this command.
### get-modified-remote-data

***
Gets the IDs of incidents updated in Cyble Vision since the last update, for incoming mirroring. Used by Cortex, not run by analysts.

#### Base Command

`get-modified-remote-data`

#### Input

| **Argument Name** | **Description** | **Required** |
| --- | --- | --- |
| lastUpdate | Only incidents updated after this time are returned. | Required | 

#### Context Output

There is no context output for this command.
### update-remote-system

***
Sends a close or status change made in Cortex to Cyble Vision, for outgoing mirroring. Used by Cortex, not run by analysts.

#### Base Command

`update-remote-system`

#### Input

| **Argument Name** | **Description** | **Required** |
| --- | --- | --- |

#### Context Output

There is no context output for this command.
### get-mapping-fields

***
Returns the Cyble Vision fields the outgoing mapper can set.

#### Base Command

`get-mapping-fields`

#### Input

| **Argument Name** | **Description** | **Required** |
| --- | --- | --- |

#### Context Output

There is no context output for this command.
