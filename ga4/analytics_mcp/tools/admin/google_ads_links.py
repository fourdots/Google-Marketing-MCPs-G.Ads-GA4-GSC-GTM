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

"""Tools for managing GA4 ↔ Google Ads link integration."""

from typing import Any, Dict

from analytics_mcp.coordinator import mcp
from analytics_mcp.tools.utils import (
    construct_property_rn,
    create_admin_api_client,
    proto_to_dict,
)
from google.analytics import admin_v1beta
from google.protobuf import field_mask_pb2


@mcp.tool(title="Create Google Ads link")
async def create_google_ads_link(
    property_id: int | str,
    google_ads_customer_id: str,
    ads_personalization_enabled: bool = True,
) -> Dict[str, Any]:
    """Creates a link between a GA4 property and a Google Ads account.

    This enables:
    - Importing GA4 conversions (key events) into Google Ads
    - Remarketing audiences from GA4 in Google Ads
    - Google Ads campaign data in GA4 reports

    Args:
        property_id: The GA4 property ID (number or "properties/X").
        google_ads_customer_id: The Google Ads customer ID
            (digits only, e.g. "1353682886").
        ads_personalization_enabled: If True, GA4 audience lists
            and events will be published to Google Ads for
            personalization. Default: True.
    """
    link = admin_v1beta.GoogleAdsLink(
        customer_id=google_ads_customer_id,
        ads_personalization_enabled=ads_personalization_enabled,
    )
    request = admin_v1beta.CreateGoogleAdsLinkRequest(
        parent=construct_property_rn(property_id),
        google_ads_link=link,
    )
    response = await create_admin_api_client().create_google_ads_link(
        request=request
    )
    return proto_to_dict(response)


@mcp.tool(title="Update Google Ads link")
async def update_google_ads_link(
    google_ads_link_name: str,
    ads_personalization_enabled: bool | None = None,
) -> Dict[str, Any]:
    """Updates a Google Ads link's settings.

    Args:
        google_ads_link_name: Full resource name of the link
            (e.g. "properties/123/googleAdsLinks/456").
            Get this from list_google_ads_links.
        ads_personalization_enabled: Toggle whether GA4 audiences
            and events are published to Google Ads.
    """
    link = admin_v1beta.GoogleAdsLink(name=google_ads_link_name)
    update_paths = []

    if ads_personalization_enabled is not None:
        link.ads_personalization_enabled = ads_personalization_enabled
        update_paths.append("ads_personalization_enabled")

    if not update_paths:
        raise ValueError("At least one field must be provided.")

    request = admin_v1beta.UpdateGoogleAdsLinkRequest(
        google_ads_link=link,
        update_mask=field_mask_pb2.FieldMask(paths=update_paths),
    )
    response = await create_admin_api_client().update_google_ads_link(
        request=request
    )
    return proto_to_dict(response)


@mcp.tool(title="Delete Google Ads link")
async def delete_google_ads_link(
    google_ads_link_name: str,
) -> Dict[str, str]:
    """Deletes a link between GA4 and Google Ads.

    This will stop conversion import, audience sharing, and
    campaign data flow between the two platforms.

    Args:
        google_ads_link_name: Full resource name of the link
            (e.g. "properties/123/googleAdsLinks/456").
    """
    request = admin_v1beta.DeleteGoogleAdsLinkRequest(
        name=google_ads_link_name,
    )
    await create_admin_api_client().delete_google_ads_link(
        request=request
    )
    return {"deleted": google_ads_link_name}
