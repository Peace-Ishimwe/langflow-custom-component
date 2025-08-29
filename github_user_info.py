from langflow.custom.custom_component.component import Component
from langflow.inputs.inputs import MessageTextInput, BoolInput
from langflow.schema.data import Data
from langflow.template.field.base import Output
import httpx

class GitHubUser(Component):
    display_name = "GitHub User Info"
    description = "Fetch info about a GitHub user using GitHub API"
    name = "GitHubUser"

    # Define the inputs
    inputs = [
        MessageTextInput(
            name="username",
            display_name="GitHub Username",
            info="The username to fetch information for.",
            required=True,
            advanced=False,
        ),
        BoolInput(
            name="include_httpx_metadata",
            display_name="Include Request Headers",
            value=False,
            info="Include request headers in the output metadata.",
            advanced=True,
        ),
    ]

    # Define the output port
    outputs = [
        Output(
            display_name="GitHub API Response",
            name="data",
            method="make_api_request",  # This method will be called to generate the output
        )
    ]

    def update_build_config(self, build_config, field_value, field_name=None):
        """No dynamic fields to update for this component."""
        return build_config

    async def make_api_request(self) -> Data:
        """Fetch GitHub user info and return it in the same structured Data format as APIRequestComponent."""
        url = f"https://api.github.com/users/{self.username}"
        headers = {"User-Agent": "LangFlowComponent"}
        include_httpx_metadata = getattr(self, "include_httpx_metadata", False)

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers)
                response_headers = {k.lower(): v for k, v in response.headers.items()}
                redirection_history = [
                    {"url": r.url, "status_code": r.status_code} for r in response.history
                ] if response.history else []

                try:
                    result = response.json()
                except Exception:
                    result = response.text

                metadata = {
                    "source": url,
                    "status_code": response.status_code,
                    "response_headers": response_headers,
                    "redirection_history": redirection_history if redirection_history else None,
                    "result": result,
                }

                if include_httpx_metadata:
                    metadata["headers"] = headers

                self.status = metadata  # optional, sets component status in LangFlow UI
                return Data(data=metadata)

        except httpx.RequestError as exc:
            error_data = {
                "source": url,
                "status_code": 500,
                "error": str(exc),
            }
            if include_httpx_metadata:
                error_data["headers"] = headers
            self.status = error_data
            return Data(data=error_data)
