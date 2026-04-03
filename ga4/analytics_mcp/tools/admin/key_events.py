# Copyright 2025 Google LLC All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tools for managing GA4 Key Events (conversions)."""

from typing import Any, Dict, List, Optional

from analytics_mcp.coordinator import mcp
from analytics_mcp.tools.utils import (
    construct_property_rn,
    create_admin_api_client,
    proto_to_dict,
)
from google.analytics import admin_v1beta
from google.protobuf import field_mask_pb2


@mcp.tool(title="List key events (conversions)")
async def list_key_events(
    property_id: int | str,
) -> List[Dict[str, Any]]:
    """Lists all key events (conversions) for a GA4 property.

    Key events are the GA4 equivalent of "conversions" — they mark
    which events are important for measuring business outcomes.

    Args:
        property_id: The GA4 property ID (number or "properties/X").
    """
    request = admin_v1beta.ListKeyEventsRequest(
        parent=construct_property_rn(property_id)
    )
    pager = await create_admin_api_client().list_key_events(
        request=request
    )
    return [proto_to_dict(item) async for item in pager]


@mcp.tool(title="Create key event (mark event as conversion)")
async def create_key_event(
    property_id: int | str,
    event_name: str,
    counting_method: str = "ONCE_PER_EVENT",
    default_value: float | None = None,
    default_currency_code: str | None = None,
) -> Dict[str, Any]:
    """Creates a key event (marks an event as a conversion).

    This is the core operation for setting up conversion tracking
    in GA4. Once created, the event will be counted as a conversion
    and can be imported into Google Ads.

    Args:
        property_id: The GA4 property ID (number or "properties/X").
        event_name: The event name to mark as a key event
            (e.g. "purchase", "sign_up", "generate_lead",
            "form_submit", "contact_click").
        counting_method: How to count conversions.
            ONCE_PER_EVENT = count every event (purchases).
            ONCE_PER_SESSION = count once per session (leads).
            Default: ONCE_PER_EVENT.
        default_value: Optional default monetary value per
            conversion (e.g. 25.0 for $25).
        default_currency_code: Currency code for default_value
            (e.g. "USD", "EUR"). Required if default_value is set.
    """
    key_event = admin_v1beta.KeyEvent(
        event_name=event_name,
        counting_method=getattr(
            admin_v1beta.KeyEvent.CountingMethod,
            counting_method,
        ),
    )

    if default_value is not None:
        key_event.default_value = admin_v1beta.KeyEvent.DefaultValue(
            numeric_value=default_value,
            currency_code=default_currency_code or "USD",
        )

    request = admin_v1beta.CreateKeyEventRequest(
        parent=construct_property_rn(property_id),
        key_event=key_event,
    )
    response = await create_admin_api_client().create_key_event(
        request=request
    )
    return proto_to_dict(response)


@mcp.tool(title="Update key event")
async def update_key_event(
    key_event_name: str,
    counting_method: str | None = None,
    default_value: float | None = None,
    default_currency_code: str | None = None,
) -> Dict[str, Any]:
    """Updates a key event's settings.

    Args:
        key_event_name: Full resource name of the key event
            (e.g. "properties/123/keyEvents/456").
            Get this from list_key_events.
        counting_method: ONCE_PER_EVENT or ONCE_PER_SESSION.
        default_value: Default monetary value per conversion.
        default_currency_code: Currency code (e.g. "USD").
    """
    key_event = admin_v1beta.KeyEvent(name=key_event_name)
    update_paths = []

    if counting_method is not None:
        key_event.counting_method = getattr(
            admin_v1beta.KeyEvent.CountingMethod,
            counting_method,
        )
        update_paths.append("counting_method")

    if default_value is not None:
        key_event.default_value = admin_v1beta.KeyEvent.DefaultValue(
            numeric_value=default_value,
            currency_code=default_currency_code or "USD",
        )
        update_paths.append("default_value")

    if not update_paths:
        raise ValueError("At least one field must be provided.")

    request = admin_v1beta.UpdateKeyEventRequest(
        key_event=key_event,
        update_mask=field_mask_pb2.FieldMask(paths=update_paths),
    )
    response = await create_admin_api_client().update_key_event(
        request=request
    )
    return proto_to_dict(response)


@mcp.tool(title="Delete key event (unmark as conversion)")
async def delete_key_event(
    key_event_name: str,
) -> Dict[str, str]:
    """Deletes a key event (unmarks an event as a conversion).

    The underlying event data is NOT deleted — only the conversion
    marking is removed.

    Args:
        key_event_name: Full resource name of the key event
            (e.g. "properties/123/keyEvents/456").
    """
    request = admin_v1beta.DeleteKeyEventRequest(
        name=key_event_name,
    )
    await create_admin_api_client().delete_key_event(request=request)
    return {"deleted": key_event_name}


@mcp.tool(title="Get key event details")
async def get_key_event(
    key_event_name: str,
) -> Dict[str, Any]:
    """Gets details of a specific key event.

    Args:
        key_event_name: Full resource name of the key event
            (e.g. "properties/123/keyEvents/456").
    """
    request = admin_v1beta.GetKeyEventRequest(
        name=key_event_name,
    )
    response = await create_admin_api_client().get_key_event(
        request=request
    )
    return proto_to_dict(response)
