# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Asset and extension management tools for the Google Ads API MCP."""

import base64
from typing import Any

from ads_mcp.coordinator import mcp_server as mcp
from ads_mcp.tools.api import get_ads_client
from ads_mcp.tools._helpers import execute_mutation, validate_text_length

import httpx


@mcp.tool()
def create_sitelink_asset(
    customer_id: str,
    link_text: str,
    final_url: str,
    description1: str = "",
    description2: str = "",
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates a sitelink asset (extension).

  After creating, use link_asset_to_campaign or
  link_asset_to_ad_group to attach it.

  Note: Sitelink URLs are immutable after creation. To change
  a URL, remove the asset link and create a new sitelink.

  Args:
      customer_id: The customer ID (digits only).
      link_text: Sitelink text, max 25 chars.
      final_url: Landing page URL for this sitelink.
      description1: First description line, max 35 chars.
      description2: Second description line, max 35 chars.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created asset's resource_name.
  """
  validate_text_length(link_text, 25, "Sitelink link_text")
  if description1:
    validate_text_length(description1, 35, "Sitelink description1")
  if description2:
    validate_text_length(description2, 35, "Sitelink description2")

  client = get_ads_client()
  op = client.get_type("AssetOperation")
  op.create.sitelink_asset.link_text = link_text
  if description1:
    op.create.sitelink_asset.description1 = description1
  if description2:
    op.create.sitelink_asset.description2 = description2
  op.create.final_urls.append(final_url)
  resource_names = execute_mutation(
      client, "AssetService", "mutate_assets",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def create_callout_asset(
    customer_id: str,
    callout_text: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates a callout asset (extension).

  After creating, use link_asset_to_campaign or
  link_asset_to_ad_group to attach it.

  Args:
      customer_id: The customer ID (digits only).
      callout_text: Callout text, max 25 chars.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created asset's resource_name.
  """
  validate_text_length(callout_text, 25, "Callout text")

  client = get_ads_client()
  op = client.get_type("AssetOperation")
  op.create.callout_asset.callout_text = callout_text
  resource_names = execute_mutation(
      client, "AssetService", "mutate_assets",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def create_structured_snippet_asset(
    customer_id: str,
    header: str,
    values: list[str],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates a structured snippet asset (extension).

  After creating, use link_asset_to_campaign or
  link_asset_to_ad_group to attach it.

  Valid headers: Amenities, Brands, Courses, Degree programs,
  Destinations, Featured hotels, Insurance coverage, Models,
  Neighborhoods, Service catalog, Shows, Styles, Types.

  Args:
      customer_id: The customer ID (digits only).
      header: Snippet header (must be a valid predefined header).
      values: List of snippet values, max 25 chars each.
          Minimum 3 values required.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created asset's resource_name.
  """
  for i, v in enumerate(values):
    validate_text_length(v, 25, f"Snippet value {i+1}")

  client = get_ads_client()
  op = client.get_type("AssetOperation")
  op.create.structured_snippet_asset.header = header
  for v in values:
    op.create.structured_snippet_asset.values.append(v)
  resource_names = execute_mutation(
      client, "AssetService", "mutate_assets",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def create_call_asset(
    customer_id: str,
    phone_number: str,
    country_code: str = "US",
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates a call asset (extension).

  After creating, use link_asset_to_campaign or
  link_asset_to_ad_group to attach it.

  Args:
      customer_id: The customer ID (digits only).
      phone_number: Phone number string (e.g. "+18005551234"
          or "8005551234").
      country_code: Two-letter country code. Default: "US".
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created asset's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("AssetOperation")
  op.create.call_asset.phone_number = phone_number
  op.create.call_asset.country_code = country_code
  resource_names = execute_mutation(
      client, "AssetService", "mutate_assets",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def upload_image_asset(
    customer_id: str,
    asset_name: str,
    image_url: str | None = None,
    image_data_base64: str | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Uploads an image asset for use in ads or extensions.

  Provide either image_url (downloaded automatically) or
  image_data_base64 (raw bytes as base64 string). Exactly one
  must be provided.

  Image requirements for Display ads:
  - Landscape (1.91:1): min 600x314px, recommended 1200x628px
  - Square (1:1): min 300x300px, recommended 1200x1200px
  - Logo (4:1): min 512x128px

  Args:
      customer_id: The customer ID (digits only).
      asset_name: Name for the image asset.
      image_url: URL to download the image from.
      image_data_base64: Base64-encoded image data.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created asset's resource_name.
  """
  if not image_url and not image_data_base64:
    raise ValueError(
        "Provide either image_url or image_data_base64."
    )
  if image_url and image_data_base64:
    raise ValueError(
        "Provide only one of image_url or image_data_base64."
    )

  if image_url:
    response = httpx.get(image_url, timeout=30.0, follow_redirects=True)
    response.raise_for_status()
    image_data = response.content
  else:
    image_data = base64.b64decode(image_data_base64)

  client = get_ads_client()
  op = client.get_type("AssetOperation")
  asset = op.create
  asset.name = asset_name
  asset.type_ = client.enums.AssetTypeEnum.IMAGE
  asset.image_asset.data = image_data
  resource_names = execute_mutation(
      client, "AssetService", "mutate_assets",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def link_asset_to_campaign(
    customer_id: str,
    campaign_resource_name: str,
    asset_resource_name: str,
    field_type: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Links an asset to a campaign.

  Args:
      customer_id: The customer ID (digits only).
      campaign_resource_name: Full resource name of the campaign
          (e.g. "customers/123/campaigns/456").
      asset_resource_name: Full resource name of the asset
          (from create_sitelink_asset, create_callout_asset, etc.).
      field_type: Asset field type. One of: SITELINK, CALLOUT,
          STRUCTURED_SNIPPET, CALL, IMAGE, LOGO, BUSINESS_NAME,
          MARKETING_IMAGE, SQUARE_MARKETING_IMAGE.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created campaign asset link's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("CampaignAssetOperation")
  op.create.campaign = campaign_resource_name
  op.create.asset = asset_resource_name
  op.create.field_type = getattr(
      client.enums.AssetFieldTypeEnum, field_type,
  )
  resource_names = execute_mutation(
      client, "CampaignAssetService", "mutate_campaign_assets",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def link_asset_to_ad_group(
    customer_id: str,
    ad_group_resource_name: str,
    asset_resource_name: str,
    field_type: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Links an asset to an ad group.

  Args:
      customer_id: The customer ID (digits only).
      ad_group_resource_name: Full resource name of the ad group
          (e.g. "customers/123/adGroups/456").
      asset_resource_name: Full resource name of the asset.
      field_type: Asset field type. One of: SITELINK, CALLOUT,
          STRUCTURED_SNIPPET, CALL, IMAGE, LOGO, BUSINESS_NAME,
          MARKETING_IMAGE, SQUARE_MARKETING_IMAGE.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created ad group asset link's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("AdGroupAssetOperation")
  op.create.ad_group = ad_group_resource_name
  op.create.asset = asset_resource_name
  op.create.field_type = getattr(
      client.enums.AssetFieldTypeEnum, field_type,
  )
  resource_names = execute_mutation(
      client, "AdGroupAssetService", "mutate_ad_group_assets",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def remove_asset_link(
    customer_id: str,
    asset_link_resource_name: str,
    link_level: str = "campaign",
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Removes an asset link from a campaign or ad group.

  To find asset link resource names, query:
    SELECT campaign_asset.resource_name, campaign_asset.asset,
           campaign_asset.field_type
    FROM campaign_asset
    WHERE campaign.id = {campaign_id}

  Or for ad group assets:
    SELECT ad_group_asset.resource_name, ad_group_asset.asset,
           ad_group_asset.field_type
    FROM ad_group_asset
    WHERE ad_group.id = {ad_group_id}

  Args:
      customer_id: The customer ID (digits only).
      asset_link_resource_name: Full resource name of the asset link
          (e.g. "customers/123/campaignAssets/456~789~SITELINK").
      link_level: One of: "campaign", "ad_group".
          Default: "campaign".
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the removed asset link's resource_name.
  """
  client = get_ads_client()
  if link_level == "campaign":
    op = client.get_type("CampaignAssetOperation")
    op.remove = asset_link_resource_name
    resource_names = execute_mutation(
        client, "CampaignAssetService",
        "mutate_campaign_assets",
        customer_id, [op], login_customer_id,
    )
  elif link_level == "ad_group":
    op = client.get_type("AdGroupAssetOperation")
    op.remove = asset_link_resource_name
    resource_names = execute_mutation(
        client, "AdGroupAssetService",
        "mutate_ad_group_assets",
        customer_id, [op], login_customer_id,
    )
  else:
    raise ValueError(
        f"Invalid link_level: {link_level}. "
        "Use 'campaign' or 'ad_group'."
    )
  return {"resource_name": resource_names[0]}
