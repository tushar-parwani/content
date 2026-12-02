Pull Cyble Vision incidents into Cortex and keep their status in sync with Vision.
This integration was integrated and tested with version xx of CybleIncidentManagement.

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
| Incident Mirroring Direction | Incoming brings Vision status, severity and comment changes into Cortex. Outgoing sends Cortex closes and status changes to Vision. | False |
| Close the Cortex incident when it is closed in Cyble Vision |  | False |
| Close the Cyble Vision incident when it is closed in Cortex |  | False |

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

### cyble-im-incident-status-update

***
Change the status of a Cyble Vision incident.

#### Base Command

`cyble-im-incident-status-update`

#### Input

| **Argument Name** | **Description** | **Required** |
| --- | --- | --- |
| incident_id | Incident ID. | Required | 
| status | New status. Possible values are: IN_PROGRESS, CLOSED. | Required | 
| resolution | Resolution, used when closing. Possible values are: REMEDIATION_DONE, REMEDIATION_NOT_REQUIRED. | Optional | 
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
## Incident Mirroring

You can enable incident mirroring between Cortex XSOAR incidents and Cyble Incident Management corresponding events (available from Cortex XSOAR version 6.0.0).
To set up the mirroring:
1. Enable *Fetching incidents* in your instance configuration.
2. In the *Mirroring Direction* integration parameter, select in which direction the incidents should be mirrored:

    | **Option** | **Description** |
    | --- | --- |
    | None | Turns off incident mirroring. |
    | Incoming | Any changes in Cyble Incident Management events (mirroring incoming fields) will be reflected in Cortex XSOAR incidents. |
    | Outgoing | Any changes in Cortex XSOAR incidents will be reflected in Cyble Incident Management events (outgoing mirrored fields). |
    | Incoming And Outgoing | Changes in Cortex XSOAR incidents and Cyble Incident Management events will be reflected in both directions. |

3. Optional: Check the *Close Mirrored XSOAR Incident* integration parameter to close the Cortex XSOAR incident when the corresponding event is closed in Cyble Incident Management.
4. Optional: Check the *Close Mirrored Cyble Incident Management event* integration parameter to close them when the corresponding Cortex XSOAR incident is closed.

Newly fetched incidents will be mirrored in the chosen direction. However, this selection does not affect existing incidents.
**Important Note:** To ensure the mirroring works as expected, mappers are required, both for incoming and outgoing, to map the expected fields in Cortex XSOAR and Cyble Incident Management.
