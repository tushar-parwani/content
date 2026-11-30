import demistomock as demisto  # noqa: F401
from CommonServerPython import *  # noqa: F401

""" CONSTANTS """

API_PREFIX = "/ar-apollo-v2/api/v2/y/incident_mgmt"

# Fields asked for when only checking that the API answers.
TEST_SELECT = {"incidentInfo": {"id": True}}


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


""" MAIN """


def main() -> None:  # pragma: no cover
    params = demisto.params()
    command = demisto.command()
    demisto.debug(f"Command being called is {command}")

    try:
        client = Client(
            base_url=params.get("url", ""),
            api_key=params.get("credentials", {}).get("password", ""),
            verify=not params.get("insecure", False),
            proxy=params.get("proxy", False),
        )

        if command == "test-module":
            return_results(test_module(client))
        else:
            raise NotImplementedError(f"Command {command} is not implemented.")

    except Exception as e:
        return_error(f"Failed to execute {command} command.\nError:\n{e}")


if __name__ in ("__main__", "__builtin__", "builtins"):
    main()
