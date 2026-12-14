import asyncio

import httpx
import streamlit as st
from pydantic import AnyHttpUrl, Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class FrontendSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TELECOM_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    api_base_url: AnyHttpUrl = "http://127.0.0.1:8000"
    api_timeout_seconds: float = Field(default=5.0, gt=0, le=30)


async def send_message(message: str, settings: FrontendSettings) -> str:
    base_url = str(settings.api_base_url).rstrip("/")
    async with httpx.AsyncClient(timeout=settings.api_timeout_seconds) as client:
        response = await client.post(f"{base_url}/chat", json={"message": message})
        response.raise_for_status()
        payload = response.json()

    if (
        not isinstance(payload, dict)
        or payload.get("status") != "received"
        or not isinstance(payload.get("received_message"), str)
    ):
        raise ValueError("Invalid chat response")

    return payload["received_message"]


st.title("Telecom Support")
st.caption("Send a test message to verify the backend connection.")

try:
    settings = FrontendSettings()
except ValidationError:
    st.error("Check TELECOM_API_BASE_URL and TELECOM_API_TIMEOUT_SECONDS in .env.")
    st.stop()

message = st.chat_input("Enter a test message", max_chars=2000)

if message:
    with st.chat_message("user"):
        st.text(message)

    with st.chat_message("assistant"):
        try:
            received_message = asyncio.run(send_message(message, settings))
        except httpx.HTTPStatusError as error:
            if error.response.status_code == 422:
                st.error("Enter a message containing at least one non-space character.")
            else:
                st.error("The support API returned an error. Try again.")
        except httpx.TimeoutException:
            st.error("The support API took too long to respond. Try again.")
        except httpx.RequestError:
            st.error("Could not reach the support API. Check that FastAPI is running.")
        except ValueError:
            st.error("The support API returned an unexpected response.")
        else:
            st.text(f"Backend received: {received_message}")