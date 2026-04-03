"""Tools for managing GA4 event create rules and event edit rules via the Admin API (alpha).

Event create rules fabricate new events from existing ones that match conditions.
Event edit rules modify event parameters in-flight before processing.
Both are scoped to a specific data stream.
"""

from typing import Any, Dict, List, Optional

from analytics_mcp.coordinator import mcp
from analytics_mcp.tools.utils import (
    construct_property_rn,
    create_admin_alpha_api_client,
    proto_to_dict,
)
from google.analytics import admin_v1alpha
from google.protobuf import field_mask_pb2


def _construct_data_stream_parent(property_id: int | str, data_stream_id: str) -> str:
    """Returns the parent resource name for event rules: properties/X/dataStreams/Y."""
    return f"{construct_property_rn(property_id)}/dataStreams/{data_stream_id}"


# ---------------------------------------------------------------------------
# Event Create Rules
# ---------------------------------------------------------------------------


def _event_create_rule_description() -> str:
    return """Creates a new event create rule for a data stream. Event create rules
fabricate new events from existing ones that match the specified conditions.

Args:
    property_id: The Google Analytics property ID (number or 'properties/123').
    data_stream_id: The data stream ID (e.g., '1234567').
    destination_event: Name of the new event to create (e.g., 'custom_purchase').
    event_conditions: List of conditions that must ALL be true to trigger the rule.
    source_copy_parameters: If true, copies all parameters from the source event
        to the new event. Defaults to false.
    parameter_mutations: Optional list of parameter mutations to apply to the new event.

event_conditions format:
    [
        {"field": "event_name", "comparison_type": "EQUALS", "value": "page_view"},
        {"field": "page_location", "comparison_type": "CONTAINS", "value": "/checkout"}
    ]

    Each condition has:
    - field: The event parameter to match (e.g., 'event_name', 'page_location')
    - comparison_type: EQUALS, CONTAINS, EQUALS_CASE_INSENSITIVE,
        CONTAINS_CASE_INSENSITIVE, REGEXP, REGEXP_CASE_INSENSITIVE
    - value: The value to match against
    - negated: Optional boolean, if true inverts the condition

parameter_mutations format:
    [
        {"parameter": "currency", "parameter_value": "USD"},
        {"parameter": "source", "parameter_value": "internal"}
    ]

    Each mutation has:
    - parameter: The parameter name to set
    - parameter_value: The value to set
"""


async def create_event_create_rule(
    property_id: int | str,
    data_stream_id: str,
    destination_event: str,
    event_conditions: List[Dict[str, Any]],
    source_copy_parameters: bool = False,
    parameter_mutations: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    rule_dict: Dict[str, Any] = {
        "destination_event": destination_event,
        "event_conditions": event_conditions,
        "source_copy_parameters": source_copy_parameters,
    }
    if parameter_mutations is not None:
        rule_dict["parameter_mutations"] = parameter_mutations

    parent = _construct_data_stream_parent(property_id, data_stream_id)
    request = admin_v1alpha.CreateEventCreateRuleRequest(
        parent=parent,
        event_create_rule=rule_dict,
    )
    response = await create_admin_alpha_api_client().create_event_create_rule(
        request=request
    )
    return proto_to_dict(response)


mcp.add_tool(
    create_event_create_rule,
    title="Create an event create rule for a GA4 data stream",
    description=_event_create_rule_description(),
)


@mcp.tool(title="List event create rules for a GA4 data stream")
async def list_event_create_rules(
    property_id: int | str,
    data_stream_id: str,
) -> List[Dict[str, Any]]:
    """Returns all event create rules for a data stream.

    Args:
        property_id: The Google Analytics property ID (number or 'properties/123').
        data_stream_id: The data stream ID (e.g., '1234567').
    """
    parent = _construct_data_stream_parent(property_id, data_stream_id)
    request = admin_v1alpha.ListEventCreateRulesRequest(parent=parent)
    pager = await create_admin_alpha_api_client().list_event_create_rules(
        request=request
    )
    return [proto_to_dict(item) async for item in pager]


@mcp.tool(title="Update an event create rule")
async def update_event_create_rule(
    rule_name: str,
    destination_event: Optional[str] = None,
    event_conditions: Optional[List[Dict[str, Any]]] = None,
    source_copy_parameters: Optional[bool] = None,
    parameter_mutations: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Updates an existing event create rule.

    Args:
        rule_name: Full resource name of the rule.
            Example: 'properties/123/dataStreams/456/eventCreateRules/789'.
            Get this from list_event_create_rules.
        destination_event: New destination event name (optional).
        event_conditions: New conditions list (optional). Same format as create.
        source_copy_parameters: Whether to copy source params (optional).
        parameter_mutations: New parameter mutations (optional). Same format as create.
    """
    rule_dict: Dict[str, Any] = {"name": rule_name}
    update_fields = []

    if destination_event is not None:
        rule_dict["destination_event"] = destination_event
        update_fields.append("destination_event")
    if event_conditions is not None:
        rule_dict["event_conditions"] = event_conditions
        update_fields.append("event_conditions")
    if source_copy_parameters is not None:
        rule_dict["source_copy_parameters"] = source_copy_parameters
        update_fields.append("source_copy_parameters")
    if parameter_mutations is not None:
        rule_dict["parameter_mutations"] = parameter_mutations
        update_fields.append("parameter_mutations")

    if not update_fields:
        raise ValueError("At least one field must be provided to update.")

    request = admin_v1alpha.UpdateEventCreateRuleRequest(
        event_create_rule=rule_dict,
        update_mask=field_mask_pb2.FieldMask(paths=update_fields),
    )
    response = await create_admin_alpha_api_client().update_event_create_rule(
        request=request
    )
    return proto_to_dict(response)


@mcp.tool(title="Delete an event create rule")
async def delete_event_create_rule(rule_name: str) -> str:
    """Permanently deletes an event create rule.

    Args:
        rule_name: Full resource name of the rule to delete.
            Example: 'properties/123/dataStreams/456/eventCreateRules/789'.
            Get this from list_event_create_rules.
    """
    request = admin_v1alpha.DeleteEventCreateRuleRequest(name=rule_name)
    await create_admin_alpha_api_client().delete_event_create_rule(request=request)
    return f"Event create rule '{rule_name}' deleted successfully."


# ---------------------------------------------------------------------------
# Event Edit Rules
# ---------------------------------------------------------------------------


def _event_edit_rule_description() -> str:
    return """Creates a new event edit rule for a data stream. Event edit rules
modify event parameters in-flight before GA4 processes them.

Args:
    property_id: The Google Analytics property ID (number or 'properties/123').
    data_stream_id: The data stream ID (e.g., '1234567').
    display_name: Human-readable name for the rule.
    event_conditions: List of conditions that must ALL be true to trigger the rule.
    parameter_mutations: List of parameter mutations to apply when conditions match.

event_conditions format:
    [
        {"field": "event_name", "comparison_type": "EQUALS", "value": "page_view"},
        {"field": "page_location", "comparison_type": "CONTAINS", "value": "/pricing"}
    ]

    comparison_type values: EQUALS, CONTAINS, EQUALS_CASE_INSENSITIVE,
        CONTAINS_CASE_INSENSITIVE, REGEXP, REGEXP_CASE_INSENSITIVE

parameter_mutations format:
    [
        {"parameter": "page_type", "parameter_value": "pricing"},
        {"parameter": "content_group", "parameter_value": "commercial"}
    ]
"""


async def create_event_edit_rule(
    property_id: int | str,
    data_stream_id: str,
    display_name: str,
    event_conditions: List[Dict[str, Any]],
    parameter_mutations: List[Dict[str, Any]],
) -> Dict[str, Any]:
    rule_dict: Dict[str, Any] = {
        "display_name": display_name,
        "event_conditions": event_conditions,
        "parameter_mutations": parameter_mutations,
    }

    parent = _construct_data_stream_parent(property_id, data_stream_id)
    request = admin_v1alpha.CreateEventEditRuleRequest(
        parent=parent,
        event_edit_rule=rule_dict,
    )
    response = await create_admin_alpha_api_client().create_event_edit_rule(
        request=request
    )
    return proto_to_dict(response)


mcp.add_tool(
    create_event_edit_rule,
    title="Create an event edit rule for a GA4 data stream",
    description=_event_edit_rule_description(),
)


@mcp.tool(title="List event edit rules for a GA4 data stream")
async def list_event_edit_rules(
    property_id: int | str,
    data_stream_id: str,
) -> List[Dict[str, Any]]:
    """Returns all event edit rules for a data stream.

    Args:
        property_id: The Google Analytics property ID (number or 'properties/123').
        data_stream_id: The data stream ID (e.g., '1234567').
    """
    parent = _construct_data_stream_parent(property_id, data_stream_id)
    request = admin_v1alpha.ListEventEditRulesRequest(parent=parent)
    pager = await create_admin_alpha_api_client().list_event_edit_rules(
        request=request
    )
    return [proto_to_dict(item) async for item in pager]


@mcp.tool(title="Update an event edit rule")
async def update_event_edit_rule(
    rule_name: str,
    display_name: Optional[str] = None,
    event_conditions: Optional[List[Dict[str, Any]]] = None,
    parameter_mutations: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Updates an existing event edit rule.

    Args:
        rule_name: Full resource name of the rule.
            Example: 'properties/123/dataStreams/456/eventEditRules/789'.
            Get this from list_event_edit_rules.
        display_name: New display name (optional).
        event_conditions: New conditions list (optional). Same format as create.
        parameter_mutations: New mutations list (optional). Same format as create.
    """
    rule_dict: Dict[str, Any] = {"name": rule_name}
    update_fields = []

    if display_name is not None:
        rule_dict["display_name"] = display_name
        update_fields.append("display_name")
    if event_conditions is not None:
        rule_dict["event_conditions"] = event_conditions
        update_fields.append("event_conditions")
    if parameter_mutations is not None:
        rule_dict["parameter_mutations"] = parameter_mutations
        update_fields.append("parameter_mutations")

    if not update_fields:
        raise ValueError("At least one field must be provided to update.")

    request = admin_v1alpha.UpdateEventEditRuleRequest(
        event_edit_rule=rule_dict,
        update_mask=field_mask_pb2.FieldMask(paths=update_fields),
    )
    response = await create_admin_alpha_api_client().update_event_edit_rule(
        request=request
    )
    return proto_to_dict(response)


@mcp.tool(title="Delete an event edit rule")
async def delete_event_edit_rule(rule_name: str) -> str:
    """Permanently deletes an event edit rule.

    Args:
        rule_name: Full resource name of the rule to delete.
            Example: 'properties/123/dataStreams/456/eventEditRules/789'.
            Get this from list_event_edit_rules.
    """
    request = admin_v1alpha.DeleteEventEditRuleRequest(name=rule_name)
    await create_admin_alpha_api_client().delete_event_edit_rule(request=request)
    return f"Event edit rule '{rule_name}' deleted successfully."
