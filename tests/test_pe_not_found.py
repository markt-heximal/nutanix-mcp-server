"""Prism Element v2 reports an unknown id as HTTP 500 "… is not found".

The client turns that one message into a NotFoundError carrying 404, so the
management API answers 404 and callers stop retrying. Every other 500 stays a
generic NutanixAPIError.
"""

import httpx
import pytest

from nutanix_mcp.client import NotFoundError, NutanixAPIError, NutanixClient

UNKNOWN_TASK = "00000000-0000-4000-8000-000000000bad"


def _response(status: int, body: dict | None = None, text: str | None = None) -> httpx.Response:
    request = httpx.Request("GET", f"https://pe.example.invalid:9440/api/tasks/{UNKNOWN_TASK}")
    if body is not None:
        return httpx.Response(status, json=body, request=request)
    return httpx.Response(status, text=text or "", request=request)


def _raise(response: httpx.Response) -> None:
    # _handle_error reads only the response; no client state is needed.
    NutanixClient._handle_error(object(), response)  # type: ignore[arg-type]


def test_prism_500_task_not_found_becomes_404():
    body = {
        "message": f"Task with id {UNKNOWN_TASK} is not found",
        "detailed_message": f"Task with id {UNKNOWN_TASK} is not found",
        "error_code": {"code": 1202, "help_url": "http://my.nutanix.com"},
    }
    with pytest.raises(NotFoundError) as exc:
        _raise(_response(500, body))
    assert exc.value.status_code == 404


def test_real_404_still_404():
    with pytest.raises(NotFoundError) as exc:
        _raise(_response(404, {"message": "Not Found"}))
    assert exc.value.status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        {"message": "Error occurred while getting tasks list"},
        {"message": "Internal server error"},
        {"message": "Entity not foundational"},  # word boundary: not a match
        {},
    ],
)
def test_other_500s_stay_errors(body):
    with pytest.raises(NutanixAPIError) as exc:
        _raise(_response(500, body))
    assert not isinstance(exc.value, NotFoundError)
    assert exc.value.status_code == 500


def test_500_with_non_json_body_stays_error():
    with pytest.raises(NutanixAPIError) as exc:
        _raise(_response(500, text="<html>is not found</html>"))
    assert not isinstance(exc.value, NotFoundError)
    assert exc.value.status_code == 500
