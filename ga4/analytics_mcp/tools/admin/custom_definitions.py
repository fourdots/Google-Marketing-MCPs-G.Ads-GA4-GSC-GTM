"""Tools for managing GA4 custom dimensions and custom metrics via the Admin API (beta)."""

from typing import Any, Dict, List, Optional

from analytics_mcp.coordinator import mcp
from analytics_mcp.tools.utils import (
    construct_property_rn,
    create_admin_api_client,
    proto_to_dict,
)
from google.analytics import admin_v1beta
from google.protobuf import field_mask_pb2


# ---------------------------------------------------------------------------
# Custom Dimensions
# ---------------------------------------------------------------------------


@mcp.tool(title="List custom dimensions for a GA4 property")
async def list_custom_dimensions(
    property_id: int | str,
) -> List[Dict[str, Any]]:
    """Returns all custom dimensions configured for a GA4 property.

    Args:
        property_id: The Google Analytics property ID. Accepted formats are:
          - A number
          - A string consisting of 'properties/' followed by a number
    """
    request = admin_v1beta.ListCustomDimensionsRequest(
        parent=construct_property_rn(property_id)
    )
    pager = await create_admin_api_client().list_custom_dimensions(request=request)
    return [proto_to_dict(item) async for item in pager]


@mcp.tool(title="Create a custom dimension for a GA4 property")
async def create_custom_dimension(
    property_id: int | str,
    parameter_name: str,
    display_name: str,
    scope: str,
    description: str = "",
    disallow_ads_personalization: bool = False,
) -> Dict[str, Any]:
    """Creates a new custom dimension.

    Args:
        property_id: The Google Analytics property ID (number or 'properties/123').
        parameter_name: The event parameter or user property name to register as a
            custom dimension. Must match the parameter name sent via gtag/Firebase.
            Examples: 'page_type', 'content_category', 'user_tier'.
            Cannot be changed after creation.
        display_name: Human-readable name shown in the GA4 UI.
        scope: The scope of the dimension. Cannot be changed after creation.
            Values: 'EVENT' (event-scoped) or 'USER' (user-scoped).
        description: Optional description of the dimension.
        disallow_ads_personalization: If true, this dimension is excluded from
            ads personalization. Defaults to false.
    """
    custom_dimension = admin_v1beta.CustomDimension(
        parameter_name=parameter_name,
        display_name=display_name,
        scope=admin_v1beta.CustomDimension.DimensionScope[scope],
        description=description,
        disallow_ads_personalization=disallow_ads_personalization,
    )
    request = admin_v1beta.CreateCustomDimensionRequest(
        parent=construct_property_rn(property_id),
        custom_dimension=custom_dimension,
    )
    response = await create_admin_api_client().create_custom_dimension(request=request)
    return proto_to_dict(response)


@mcp.tool(title="Update a custom dimension")
async def update_custom_dimension(
    custom_dimension_name: str,
    display_name: Optional[str] = None,
    description: Optional[str] = None,
    disallow_ads_personalization: Optional[bool] = None,
) -> Dict[str, Any]:
    """Updates an existing custom dimension. Only display_name, description, and
    disallow_ads_personalization can be changed. parameter_name and scope are
    immutable after creation.

    Args:
        custom_dimension_name: Full resource name of the custom dimension.
            Example: 'properties/123/customDimensions/456'.
            Get this from list_custom_dimensions.
        display_name: New display name (optional).
        description: New description (optional).
        disallow_ads_personalization: New ads personalization setting (optional).
    """
    dimension_dict: Dict[str, Any] = {"name": custom_dimension_name}
    update_fields = []

    if display_name is not None:
        dimension_dict["display_name"] = display_name
        update_fields.append("display_name")
    if description is not None:
        dimension_dict["description"] = description
        update_fields.append("description")
    if disallow_ads_personalization is not None:
        dimension_dict["disallow_ads_personalization"] = disallow_ads_personalization
        update_fields.append("disallow_ads_personalization")

    if not update_fields:
        raise ValueError("At least one field must be provided to update.")

    request = admin_v1beta.UpdateCustomDimensionRequest(
        custom_dimension=dimension_dict,
        update_mask=field_mask_pb2.FieldMask(paths=update_fields),
    )
    response = await create_admin_api_client().update_custom_dimension(request=request)
    return proto_to_dict(response)


@mcp.tool(title="Archive (soft-delete) a custom dimension")
async def archive_custom_dimension(custom_dimension_name: str) -> str:
    """Archives a custom dimension. Archived dimensions no longer collect data
    but historical data is preserved.

    Args:
        custom_dimension_name: Full resource name of the custom dimension.
            Example: 'properties/123/customDimensions/456'.
            Get this from list_custom_dimensions.
    """
    request = admin_v1beta.ArchiveCustomDimensionRequest(name=custom_dimension_name)
    await create_admin_api_client().archive_custom_dimension(request=request)
    return f"Custom dimension '{custom_dimension_name}' archived successfully."


# ---------------------------------------------------------------------------
# Custom Metrics
# ---------------------------------------------------------------------------


@mcp.tool(title="List custom metrics for a GA4 property")
async def list_custom_metrics(
    property_id: int | str,
) -> List[Dict[str, Any]]:
    """Returns all custom metrics configured for a GA4 property.

    Args:
        property_id: The Google Analytics property ID. Accepted formats are:
          - A number
          - A string consisting of 'properties/' followed by a number
    """
    request = admin_v1beta.ListCustomMetricsRequest(
        parent=construct_property_rn(property_id)
    )
    pager = await create_admin_api_client().list_custom_metrics(request=request)
    return [proto_to_dict(item) async for item in pager]


def _create_custom_metric_description() -> str:
    return """Creates a new custom metric for a GA4 property.

Args:
    property_id: The Google Analytics property ID (number or 'properties/123').
    parameter_name: The event parameter name to register as a custom metric.
        Must match the parameter name sent via gtag/Firebase.
        Examples: 'revenue_value', 'scroll_depth', 'time_on_page'.
        Cannot be changed after creation.
    display_name: Human-readable name shown in the GA4 UI.
    scope: The scope of the metric. Value: 'EVENT' (only event-scoped metrics
        are supported).
    measurement_unit: The unit of measurement. Values:
        STANDARD, CURRENCY, FEET, METERS, KILOMETERS, MILES,
        MILLISECONDS, SECONDS, MINUTES, HOURS
    description: Optional description of the metric.
    restricted_metric_type: Optional list of restricted data types.
        Values: 'COST_DATA', 'REVENUE_DATA'.
        Restricts who can see this metric based on their access level.
"""


async def create_custom_metric(
    property_id: int | str,
    parameter_name: str,
    display_name: str,
    scope: str,
    measurement_unit: str,
    description: str = "",
    restricted_metric_type: Optional[List[str]] = None,
) -> Dict[str, Any]:
    metric_kwargs: Dict[str, Any] = {
        "parameter_name": parameter_name,
        "display_name": display_name,
        "scope": admin_v1beta.CustomMetric.MetricScope[scope],
        "measurement_unit": admin_v1beta.CustomMetric.MeasurementUnit[measurement_unit],
        "description": description,
    }
    if restricted_metric_type is not None:
        metric_kwargs["restricted_metric_type"] = [
            admin_v1beta.CustomMetric.RestrictedMetricType[t]
            for t in restricted_metric_type
        ]

    custom_metric = admin_v1beta.CustomMetric(**metric_kwargs)
    request = admin_v1beta.CreateCustomMetricRequest(
        parent=construct_property_rn(property_id),
        custom_metric=custom_metric,
    )
    response = await create_admin_api_client().create_custom_metric(request=request)
    return proto_to_dict(response)


mcp.add_tool(
    create_custom_metric,
    title="Create a custom metric for a GA4 property",
    description=_create_custom_metric_description(),
)


@mcp.tool(title="Update a custom metric")
async def update_custom_metric(
    custom_metric_name: str,
    display_name: Optional[str] = None,
    measurement_unit: Optional[str] = None,
    description: Optional[str] = None,
    restricted_metric_type: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Updates an existing custom metric. parameter_name and scope cannot
    be changed after creation.

    Args:
        custom_metric_name: Full resource name of the custom metric.
            Example: 'properties/123/customMetrics/456'.
            Get this from list_custom_metrics.
        display_name: New display name (optional).
        measurement_unit: New measurement unit (optional). Values:
            STANDARD, CURRENCY, FEET, METERS, KILOMETERS, MILES,
            MILLISECONDS, SECONDS, MINUTES, HOURS
        description: New description (optional).
        restricted_metric_type: New restricted types (optional).
            Values: 'COST_DATA', 'REVENUE_DATA'.
    """
    metric_dict: Dict[str, Any] = {"name": custom_metric_name}
    update_fields = []

    if display_name is not None:
        metric_dict["display_name"] = display_name
        update_fields.append("display_name")
    if measurement_unit is not None:
        metric_dict["measurement_unit"] = measurement_unit
        update_fields.append("measurement_unit")
    if description is not None:
        metric_dict["description"] = description
        update_fields.append("description")
    if restricted_metric_type is not None:
        metric_dict["restricted_metric_type"] = restricted_metric_type
        update_fields.append("restricted_metric_type")

    if not update_fields:
        raise ValueError("At least one field must be provided to update.")

    request = admin_v1beta.UpdateCustomMetricRequest(
        custom_metric=metric_dict,
        update_mask=field_mask_pb2.FieldMask(paths=update_fields),
    )
    response = await create_admin_api_client().update_custom_metric(request=request)
    return proto_to_dict(response)


@mcp.tool(title="Archive (soft-delete) a custom metric")
async def archive_custom_metric(custom_metric_name: str) -> str:
    """Archives a custom metric. Archived metrics no longer collect data
    but historical data is preserved.

    Args:
        custom_metric_name: Full resource name of the custom metric.
            Example: 'properties/123/customMetrics/456'.
            Get this from list_custom_metrics.
    """
    request = admin_v1beta.ArchiveCustomMetricRequest(name=custom_metric_name)
    await create_admin_api_client().archive_custom_metric(request=request)
    return f"Custom metric '{custom_metric_name}' archived successfully."
