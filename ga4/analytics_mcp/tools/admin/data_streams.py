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

"""Tools for managing GA4 Data Streams and Enhanced Measurement."""

from typing import Any, Dict, List

from analytics_mcp.coordinator import mcp
from analytics_mcp.tools.utils import (
    construct_property_rn,
    create_admin_api_client,
    create_admin_alpha_api_client,
    proto_to_dict,
)
from google.analytics import admin_v1beta, admin_v1alpha
from google.protobuf import field_mask_pb2


@mcp.tool(title="List data streams")
async def list_data_streams(
    property_id: int | str,
) -> List[Dict[str, Any]]:
    """Lists all data streams (web, iOS, Android) for a property.

    Returns measurement IDs, stream URLs, and configuration details.

    Args:
        property_id: The GA4 property ID (number or "properties/X").
    """
    request = admin_v1beta.ListDataStreamsRequest(
        parent=construct_property_rn(property_id)
    )
    pager = await create_admin_api_client().list_data_streams(
        request=request
    )
    return [proto_to_dict(item) async for item in pager]


@mcp.tool(title="Get data stream details")
async def get_data_stream(
    data_stream_name: str,
) -> Dict[str, Any]:
    """Gets details of a specific data stream.

    Returns the measurement ID, stream URL, and all settings.

    Args:
        data_stream_name: Full resource name of the data stream
            (e.g. "properties/123/dataStreams/456").
    """
    request = admin_v1beta.GetDataStreamRequest(
        name=data_stream_name,
    )
    response = await create_admin_api_client().get_data_stream(
        request=request
    )
    return proto_to_dict(response)


@mcp.tool(title="Create web data stream")
async def create_data_stream(
    property_id: int | str,
    display_name: str,
    default_uri: str | None = None,
    stream_type: str = "WEB_DATA_STREAM",
) -> Dict[str, Any]:
    """Creates a new data stream for a GA4 property.

    For web streams, the measurement ID (G-XXXXXXXX) will be
    generated automatically and returned in the response.

    Args:
        property_id: The GA4 property ID (number or "properties/X").
        display_name: Display name for the stream (e.g. "Main Website").
        default_uri: Default URL for the website (e.g. "https://example.com").
            Required for web streams.
        stream_type: One of: WEB_DATA_STREAM, ANDROID_APP_DATA_STREAM,
            IOS_APP_DATA_STREAM. Default: WEB_DATA_STREAM.
    """
    data_stream = admin_v1beta.DataStream(
        display_name=display_name,
        type_=getattr(admin_v1beta.DataStream.DataStreamType, stream_type),
    )

    if default_uri and stream_type == "WEB_DATA_STREAM":
        data_stream.web_stream_data = (
            admin_v1beta.DataStream.WebStreamData(
                default_uri=default_uri,
            )
        )

    request = admin_v1beta.CreateDataStreamRequest(
        parent=construct_property_rn(property_id),
        data_stream=data_stream,
    )
    response = await create_admin_api_client().create_data_stream(
        request=request
    )
    return proto_to_dict(response)


@mcp.tool(title="Update data stream")
async def update_data_stream(
    data_stream_name: str,
    display_name: str | None = None,
    default_uri: str | None = None,
) -> Dict[str, Any]:
    """Updates a data stream's settings.

    Args:
        data_stream_name: Full resource name of the data stream
            (e.g. "properties/123/dataStreams/456").
        display_name: New display name for the stream.
        default_uri: New default URL (web streams only).
    """
    data_stream = admin_v1beta.DataStream(name=data_stream_name)
    update_paths = []

    if display_name is not None:
        data_stream.display_name = display_name
        update_paths.append("display_name")

    if default_uri is not None:
        data_stream.web_stream_data = (
            admin_v1beta.DataStream.WebStreamData(
                default_uri=default_uri,
            )
        )
        update_paths.append("web_stream_data.default_uri")

    if not update_paths:
        raise ValueError("At least one field must be provided.")

    request = admin_v1beta.UpdateDataStreamRequest(
        data_stream=data_stream,
        update_mask=field_mask_pb2.FieldMask(paths=update_paths),
    )
    response = await create_admin_api_client().update_data_stream(
        request=request
    )
    return proto_to_dict(response)


@mcp.tool(title="Get enhanced measurement settings")
async def get_enhanced_measurement_settings(
    data_stream_name: str,
) -> Dict[str, Any]:
    """Gets enhanced measurement settings for a web data stream.

    Shows which automatic events are enabled: page views, scrolls,
    outbound clicks, site search, video engagement, file downloads,
    and form interactions.

    Args:
        data_stream_name: Full resource name of the data stream
            (e.g. "properties/123/dataStreams/456").
    """
    ems_name = f"{data_stream_name}/enhancedMeasurementSettings"
    request = admin_v1alpha.GetEnhancedMeasurementSettingsRequest(
        name=ems_name,
    )
    response = await create_admin_alpha_api_client().get_enhanced_measurement_settings(
        request=request
    )
    return proto_to_dict(response)


@mcp.tool(title="Update enhanced measurement settings")
async def update_enhanced_measurement_settings(
    data_stream_name: str,
    stream_enabled: bool | None = None,
    scrolls_enabled: bool | None = None,
    outbound_clicks_enabled: bool | None = None,
    site_search_enabled: bool | None = None,
    video_engagement_enabled: bool | None = None,
    file_downloads_enabled: bool | None = None,
    page_changes_enabled: bool | None = None,
    form_interactions_enabled: bool | None = None,
    search_query_parameter: str | None = None,
    uri_query_parameter: str | None = None,
) -> Dict[str, Any]:
    """Updates enhanced measurement settings for a web data stream.

    Controls which events GA4 automatically captures. Only provided
    fields are updated.

    Args:
        data_stream_name: Full resource name of the data stream
            (e.g. "properties/123/dataStreams/456").
        stream_enabled: Master toggle for enhanced measurement.
        scrolls_enabled: Track scroll depth (90% threshold).
        outbound_clicks_enabled: Track clicks to external domains.
        site_search_enabled: Track site search queries.
        video_engagement_enabled: Track embedded video plays.
        file_downloads_enabled: Track file download clicks.
        page_changes_enabled: Track SPA page/route changes.
        form_interactions_enabled: Track form starts and submits.
        search_query_parameter: Query parameter for site search
            (e.g. "q,search,query"). Comma-separated.
        uri_query_parameter: Query parameter for URI filtering.
    """
    ems_name = f"{data_stream_name}/enhancedMeasurementSettings"
    settings = admin_v1alpha.EnhancedMeasurementSettings(
        name=ems_name,
    )
    update_paths = []

    field_map = {
        "stream_enabled": stream_enabled,
        "scrolls_enabled": scrolls_enabled,
        "outbound_clicks_enabled": outbound_clicks_enabled,
        "site_search_enabled": site_search_enabled,
        "video_engagement_enabled": video_engagement_enabled,
        "file_downloads_enabled": file_downloads_enabled,
        "page_changes_enabled": page_changes_enabled,
        "form_interactions_enabled": form_interactions_enabled,
        "search_query_parameter": search_query_parameter,
        "uri_query_parameter": uri_query_parameter,
    }

    for field_name, value in field_map.items():
        if value is not None:
            setattr(settings, field_name, value)
            update_paths.append(field_name)

    if not update_paths:
        raise ValueError("At least one setting must be provided.")

    request = admin_v1alpha.UpdateEnhancedMeasurementSettingsRequest(
        enhanced_measurement_settings=settings,
        update_mask=field_mask_pb2.FieldMask(paths=update_paths),
    )
    response = await create_admin_alpha_api_client().update_enhanced_measurement_settings(
        request=request
    )
    return proto_to_dict(response)
