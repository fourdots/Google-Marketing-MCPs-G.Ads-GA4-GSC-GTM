"""Tools for managing Google Analytics 4 audiences via the Admin API (alpha)."""

from typing import Any, Dict, List, Optional

from analytics_mcp.coordinator import mcp
from analytics_mcp.tools.utils import (
    construct_property_rn,
    create_admin_alpha_api_client,
    proto_to_dict,
)
from google.analytics import admin_v1alpha
from google.protobuf import field_mask_pb2


@mcp.tool(title="List audiences for a GA4 property")
async def list_audiences(property_id: int | str) -> List[Dict[str, Any]]:
    """Returns all audiences configured for a GA4 property.

    Args:
        property_id: The Google Analytics property ID. Accepted formats are:
          - A number
          - A string consisting of 'properties/' followed by a number
    """
    request = admin_v1alpha.ListAudiencesRequest(
        parent=construct_property_rn(property_id)
    )
    pager = await create_admin_alpha_api_client().list_audiences(request=request)
    return [proto_to_dict(item) async for item in pager]


def _create_audience_description() -> str:
    return """Creates a new audience for a GA4 property.

Args:
    property_id: The Google Analytics property ID (number or 'properties/123').
    display_name: Human-readable name for the audience.
    description: Description of the audience.
    membership_duration_days: How long a user remains in the audience (1-540 days).
    filter_clauses: List of filter clause dicts defining audience membership criteria.
        Each clause has 'clause_type' ("INCLUDE" or "EXCLUDE") and either
        'simple_filter' or 'sequence_filter'.
    event_trigger: Optional dict. When set, logs an event when users join/renew.
        Example: {"event_name": "audience_joined_vip", "log_condition": "AUDIENCE_JOINED"}
    ads_personalization_enabled: Whether to use this audience for ads personalization.
        Defaults to true.

filter_clauses format — IMPORTANT: The API requires strict nesting:
    top-level must be and_group → each item must be or_group → then the actual filter.

    Example — INCLUDE users who fired 'trial_started', EXCLUDE users who fired 'purchase':
    [
        {
            "clause_type": "INCLUDE",
            "simple_filter": {
                "scope": "AUDIENCE_FILTER_SCOPE_ACROSS_ALL_SESSIONS",
                "filter_expression": {
                    "and_group": {
                        "filter_expressions": [
                            {"or_group": {"filter_expressions": [
                                {"event_filter": {"event_name": "trial_started"}}
                            ]}}
                        ]
                    }
                }
            }
        },
        {
            "clause_type": "EXCLUDE",
            "simple_filter": {
                "scope": "AUDIENCE_FILTER_SCOPE_ACROSS_ALL_SESSIONS",
                "filter_expression": {
                    "and_group": {
                        "filter_expressions": [
                            {"or_group": {"filter_expressions": [
                                {"event_filter": {"event_name": "purchase"}}
                            ]}}
                        ]
                    }
                }
            }
        }
    ]

    Example — INCLUDE users from United States:
    [
        {
            "clause_type": "INCLUDE",
            "simple_filter": {
                "scope": "AUDIENCE_FILTER_SCOPE_ACROSS_ALL_SESSIONS",
                "filter_expression": {
                    "and_group": {
                        "filter_expressions": [
                            {"or_group": {"filter_expressions": [
                                {"dimension_or_metric_filter": {
                                    "field_name": "country",
                                    "string_filter": {"match_type": "EXACT", "value": "United States"}
                                }}
                            ]}}
                        ]
                    }
                }
            }
        }
    ]

    Filter types (innermost level, inside or_group):
    - event_filter: {"event_name": "...", "event_parameter_filter_expression": ...}
    - dimension_or_metric_filter: {"field_name": "...", "string_filter"/"numeric_filter"/"in_list_filter"/"between_filter": ...}
        string_filter: {match_type, value, case_sensitive}
            match_type: EXACT, BEGINS_WITH, ENDS_WITH, CONTAINS, FULL_REGEXP
        in_list_filter: {values, case_sensitive}
        numeric_filter: {operation, value}
        between_filter: {from_value, to_value}

    Scope values:
    - AUDIENCE_FILTER_SCOPE_WITHIN_SAME_EVENT
    - AUDIENCE_FILTER_SCOPE_WITHIN_SAME_SESSION
    - AUDIENCE_FILTER_SCOPE_ACROSS_ALL_SESSIONS

    Description max length: ~50 characters.
"""


async def create_audience(
    property_id: int | str,
    display_name: str,
    description: str,
    membership_duration_days: int,
    filter_clauses: List[Dict[str, Any]],
    event_trigger: Optional[Dict[str, Any]] = None,
    ads_personalization_enabled: bool = True,
) -> Dict[str, Any]:
    audience_dict: Dict[str, Any] = {
        "display_name": display_name,
        "description": description,
        "membership_duration_days": membership_duration_days,
        "ads_personalization_enabled": ads_personalization_enabled,
        "filter_clauses": filter_clauses,
    }
    if event_trigger is not None:
        audience_dict["event_trigger"] = event_trigger

    request = admin_v1alpha.CreateAudienceRequest(
        parent=construct_property_rn(property_id),
        audience=audience_dict,
    )
    response = await create_admin_alpha_api_client().create_audience(request=request)
    return proto_to_dict(response)


mcp.add_tool(
    create_audience,
    title="Create a new audience for a GA4 property",
    description=_create_audience_description(),
)


def _update_audience_description() -> str:
    return """Updates an existing audience.

Args:
    audience_resource_name: Full resource name (e.g., 'properties/123/audiences/456').
        Get this from list_audiences.
    display_name: New display name (optional).
    description: New description (optional).
    membership_duration_days: New membership duration in days (optional, 1-540).
    filter_clauses: New filter clauses (optional). Same format as create_audience.
    ads_personalization_enabled: Whether to use for ads personalization (optional).

Only provided fields are updated. Omitted fields remain unchanged.
"""


async def update_audience(
    audience_resource_name: str,
    display_name: Optional[str] = None,
    description: Optional[str] = None,
    membership_duration_days: Optional[int] = None,
    filter_clauses: Optional[List[Dict[str, Any]]] = None,
    ads_personalization_enabled: Optional[bool] = None,
) -> Dict[str, Any]:
    audience_dict: Dict[str, Any] = {"name": audience_resource_name}
    update_fields = []

    if display_name is not None:
        audience_dict["display_name"] = display_name
        update_fields.append("display_name")
    if description is not None:
        audience_dict["description"] = description
        update_fields.append("description")
    if membership_duration_days is not None:
        audience_dict["membership_duration_days"] = membership_duration_days
        update_fields.append("membership_duration_days")
    if filter_clauses is not None:
        audience_dict["filter_clauses"] = filter_clauses
        update_fields.append("filter_clauses")
    if ads_personalization_enabled is not None:
        audience_dict["ads_personalization_enabled"] = ads_personalization_enabled
        update_fields.append("ads_personalization_enabled")

    if not update_fields:
        raise ValueError("At least one field must be provided to update.")

    request = admin_v1alpha.UpdateAudienceRequest(
        audience=audience_dict,
        update_mask=field_mask_pb2.FieldMask(paths=update_fields),
    )
    response = await create_admin_alpha_api_client().update_audience(request=request)
    return proto_to_dict(response)


mcp.add_tool(
    update_audience,
    title="Update an existing GA4 audience",
    description=_update_audience_description(),
)


@mcp.tool(title="Archive (soft-delete) a GA4 audience")
async def archive_audience(audience_resource_name: str) -> str:
    """Archives an audience. Archived audiences can no longer accumulate new users.

    Args:
        audience_resource_name: Full resource name of the audience to archive.
            Example: 'properties/123/audiences/456'. Get this from list_audiences.
    """
    request = admin_v1alpha.ArchiveAudienceRequest(name=audience_resource_name)
    await create_admin_alpha_api_client().archive_audience(request=request)
    return f"Audience '{audience_resource_name}' archived successfully."
