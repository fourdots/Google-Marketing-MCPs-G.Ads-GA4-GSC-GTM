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

"""Ad management tools for the Google Ads API MCP."""

from typing import Any

from ads_mcp.coordinator import mcp_server as mcp
from ads_mcp.tools.api import get_ads_client
from ads_mcp.tools._helpers import execute_mutation, validate_text_length


# Headline pinning positions
_PIN_MAP = {
    "HEADLINE_1": "HEADLINE_1",
    "HEADLINE_2": "HEADLINE_2",
    "HEADLINE_3": "HEADLINE_3",
    "DESCRIPTION_1": "DESCRIPTION_1",
    "DESCRIPTION_2": "DESCRIPTION_2",
}


@mcp.tool()
def create_responsive_search_ad(
    customer_id: str,
    ad_group_resource_name: str,
    final_urls: list[str],
    headlines: list[dict[str, Any]],
    descriptions: list[str],
    path1: str | None = None,
    path2: str | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates a Responsive Search Ad (RSA).

  Note: Ad copy is immutable after creation. To change copy,
  remove the ad and create a new one.

  Args:
      customer_id: The customer ID (digits only).
      ad_group_resource_name: Full resource name of the ad group
          (e.g. "customers/123/adGroups/456").
      final_urls: List of landing page URLs (usually one).
      headlines: List of headline objects. Each must have:
          - "text" (str): Headline text, max 30 chars.
          - "pinned_to" (str|null): Optional pin position.
            One of: HEADLINE_1, HEADLINE_2, HEADLINE_3.
          Min 3, max 15 headlines.
          Example: [{"text": "Buy Now", "pinned_to": "HEADLINE_1"},
                    {"text": "Free Trial", "pinned_to": null}]
      descriptions: List of description strings, max 90 chars each.
          Min 2, max 4 descriptions.
      path1: Display URL path1, max 15 chars (e.g. "AI").
      path2: Display URL path2, max 15 chars (e.g. "Tools").
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created ad's resource_name.
  """
  # Validate counts
  if len(headlines) < 3 or len(headlines) > 15:
    raise ValueError(
        f"RSA requires 3-15 headlines, got {len(headlines)}."
    )
  if len(descriptions) < 2 or len(descriptions) > 4:
    raise ValueError(
        f"RSA requires 2-4 descriptions, got {len(descriptions)}."
    )

  # Validate text lengths
  for i, h in enumerate(headlines):
    validate_text_length(h["text"], 30, f"Headline {i+1}")
  for i, d in enumerate(descriptions):
    validate_text_length(d, 90, f"Description {i+1}")
  if path1:
    validate_text_length(path1, 15, "path1")
  if path2:
    validate_text_length(path2, 15, "path2")

  client = get_ads_client()
  op = client.get_type("AdGroupAdOperation")
  aga = op.create
  aga.ad_group = ad_group_resource_name
  aga.status = client.enums.AdGroupAdStatusEnum.ENABLED

  for url in final_urls:
    aga.ad.final_urls.append(url)

  rsa = aga.ad.responsive_search_ad
  if path1:
    rsa.path1 = path1
  if path2:
    rsa.path2 = path2

  for h in headlines:
    asset = client.get_type("AdTextAsset")
    asset.text = h["text"]
    pin = h.get("pinned_to")
    if pin:
      asset.pinned_field = getattr(
          client.enums.ServedAssetFieldTypeEnum, pin,
      )
    rsa.headlines.append(asset)

  for d in descriptions:
    asset = client.get_type("AdTextAsset")
    asset.text = d
    rsa.descriptions.append(asset)

  resource_names = execute_mutation(
      client, "AdGroupAdService", "mutate_ad_group_ads",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def create_responsive_display_ad(
    customer_id: str,
    ad_group_resource_name: str,
    final_url: str,
    headlines: list[str],
    long_headline: str,
    descriptions: list[str],
    business_name: str,
    marketing_image_assets: list[str] | None = None,
    square_image_assets: list[str] | None = None,
    logo_image_assets: list[str] | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates a Responsive Display Ad (RDA).

  Use upload_image_asset to upload images first, then pass
  the returned resource_names here.

  Args:
      customer_id: The customer ID (digits only).
      ad_group_resource_name: Full resource name of the ad group.
      final_url: Landing page URL.
      headlines: Short headlines, max 30 chars each. 1-5 required.
      long_headline: Long headline, max 90 chars. Exactly 1 required.
      descriptions: Descriptions, max 90 chars each. 1-5 required.
      business_name: Business name, max 25 chars.
      marketing_image_assets: Resource names of landscape images
          (1.91:1 ratio, min 600x314). At least 1 required.
      square_image_assets: Resource names of square images
          (1:1 ratio, min 300x300). At least 1 required.
      logo_image_assets: Resource names of logo images
          (optional, 4:1 ratio, min 512x128).
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created ad's resource_name.
  """
  # Validate text lengths
  for i, h in enumerate(headlines):
    validate_text_length(h, 30, f"Headline {i+1}")
  validate_text_length(long_headline, 90, "Long headline")
  for i, d in enumerate(descriptions):
    validate_text_length(d, 90, f"Description {i+1}")
  validate_text_length(business_name, 25, "Business name")

  client = get_ads_client()
  op = client.get_type("AdGroupAdOperation")
  aga = op.create
  aga.ad_group = ad_group_resource_name
  aga.status = client.enums.AdGroupAdStatusEnum.ENABLED
  aga.ad.final_urls.append(final_url)

  rda = aga.ad.responsive_display_ad

  for h in headlines:
    asset = client.get_type("AdTextAsset")
    asset.text = h
    rda.headlines.append(asset)

  rda.long_headline.text = long_headline

  for d in descriptions:
    asset = client.get_type("AdTextAsset")
    asset.text = d
    rda.descriptions.append(asset)

  rda.business_name = business_name

  if marketing_image_assets:
    for res in marketing_image_assets:
      img = client.get_type("AdImageAsset")
      img.asset = res
      rda.marketing_images.append(img)

  if square_image_assets:
    for res in square_image_assets:
      img = client.get_type("AdImageAsset")
      img.asset = res
      rda.square_marketing_images.append(img)

  if logo_image_assets:
    for res in logo_image_assets:
      img = client.get_type("AdImageAsset")
      img.asset = res
      rda.logo_images.append(img)

  resource_names = execute_mutation(
      client, "AdGroupAdService", "mutate_ad_group_ads",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_ad_status(
    customer_id: str,
    ad_group_id: str,
    ad_id: str,
    status: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Updates an ad's status (pause or enable).

  To find ad IDs, query:
    SELECT ad_group_ad.ad.id, ad_group_ad.ad.name,
           ad_group_ad.status
    FROM ad_group_ad
    WHERE ad_group.id = {ad_group_id}

  Args:
      customer_id: The customer ID (digits only).
      ad_group_id: The ad group ID (digits only).
      ad_id: The ad ID (digits only).
      status: One of: PAUSED, ENABLED.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated ad's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("AdGroupAdService")
  op = client.get_type("AdGroupAdOperation")
  op.update.resource_name = service.ad_group_ad_path(
      customer_id, ad_group_id, ad_id,
  )
  op.update.status = getattr(
      client.enums.AdGroupAdStatusEnum, status,
  )
  op.update_mask.paths.append("status")
  resource_names = execute_mutation(
      client, "AdGroupAdService", "mutate_ad_group_ads",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def remove_ad(
    customer_id: str,
    ad_group_id: str,
    ad_id: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Removes an ad. Use this to replace ad copy (copy is immutable):
  remove the old ad, then create a new one with updated copy.

  Args:
      customer_id: The customer ID (digits only).
      ad_group_id: The ad group ID (digits only).
      ad_id: The ad ID (digits only).
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the removed ad's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("AdGroupAdService")
  op = client.get_type("AdGroupAdOperation")
  op.remove = service.ad_group_ad_path(
      customer_id, ad_group_id, ad_id,
  )
  resource_names = execute_mutation(
      client, "AdGroupAdService", "mutate_ad_group_ads",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}
