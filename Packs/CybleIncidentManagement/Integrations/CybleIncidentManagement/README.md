Pull Cyble Vision incidents into Cortex and keep their status in sync with Vision.

## Configure Cyble Incident Management in Cortex

| **Parameter** | **Required** |
| --- | --- |
| Server URL | True |
| API Key | True |
| Trust any certificate (not secure) | False |
| Use system proxy settings | False |

## Commands

| **Command** | **What it does** |
| --- | --- |
| cyble-im-incident-list | List incidents, filtered by status, severity, service, module and creation time. |
| cyble-im-incident-get | Get one incident with its comments and attachments. |
| cyble-im-incident-alerts-list | List the Vision alerts linked to an incident. |
| cyble-im-incident-create | Create an incident from Vision alerts. |
| cyble-im-incident-status-update | Change an incident's status, with a resolution when closing. |

Full command reference with examples follows in a later version of this pack.
