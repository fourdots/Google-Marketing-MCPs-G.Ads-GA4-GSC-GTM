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

"""Ad group management tools for the Google Ads API MCP."""

from typing import Any

from ads_mcp.coordinator import mcp_server as mcp
from ads_mcp.tools.api import get_ads_client
from ads_mcp.tools._helpers import execute_mutation


@mcp.tool()
def create_ad_group(
    customer_id: str,
    campaign_resource_name: str,
    name: str,
    ad_group_type: str = "SEARCH_STANDARD",
    cpc_bid_micros: int | None = None,
    status: str = "ENABLED",
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates an ad group within a campaign.

  Args:
      customer_id: The customer ID (digits only).
      campaign_resource_name: Full resource name of the parent campaign
          (e.g. "customers/123/campaigns/456").
      name: Ad group name.
      ad_group_type: One of: SEARCH_STANDARD, DISPLAY_STANDARD,
          SHOPPING_PRODUCT_ADS, VIDEO_TRUE_VIEW_IN_STREAM.
          Default: SEARCH_STANDARD.
      cpc_bid_micros: Max CPC bid in micros. $3 = 3000000.
          If omitted, uses campaign-level bid.
      status: One of: ENABLED, PAUSED. Default: ENABLED.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created ad group's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("AdGroupOperation")
  ag = op.create
  ag.name = name
  ag.campaign = campaign_resource_name
  ag.status = getattr(client.enums.AdGroupStatusEnum, status)
  ag.type_ = getattr(client.enums.AdGroupTypeEnum, ad_group_type)
  if cpc_bid_micros is not None:
    ag.cpc_bid_micros = cpc_bid_micros
  resource_names = execute_mutation(
      client, "AdGroupService", "mutate_ad_groups",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_ad_group_status(
    customer_id: str,
    ad_group_id: str,
    status: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Updates an ad group's status (pause, enable, or remove).

  Args:
      customer_id: The customer ID (digits only).
      ad_group_id: The ad group ID (digits only).
      status: One of: PAUSED, ENABLED, REMOVED.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated ad group's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("AdGroupService")
  op = client.get_type("AdGroupOperation")
  op.update.resource_name = service.ad_group_path(
      customer_id, ad_group_id,
  )
  op.update.status = getattr(client.enums.AdGroupStatusEnum, status)
  op.update_mask.paths.append("status")
  resource_names = execute_mutation(
      client, "AdGroupService", "mutate_ad_groups",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_ad_group_bid(
    customer_id: str,
    ad_group_id: str,
    cpc_bid_micros: int,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Updates an ad group's CPC bid.

  Args:
      customer_id: The customer ID (digits only).
      ad_group_id: The ad group ID (digits only).
      cpc_bid_micros: New max CPC bid in micros. $1 = 1000000.
          Example: $2.50 = 2500000.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated ad group's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("AdGroupService")
  op = client.get_type("AdGroupOperation")
  op.update.resource_name = service.ad_group_path(
      customer_id, ad_group_id,
  )
  op.update.cpc_bid_micros = cpc_bid_micros
  op.update_mask.paths.append("cpc_bid_micros")
  resource_names = execute_mutation(
      client, "AdGroupService", "mutate_ad_groups",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def set_ad_group_audience(
    customer_id: str,
    ad_group_resource_name: str,
    user_list_id: str,
    exclude: bool = False,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Targets or excludes a user list (audience) on an ad group.

  Use execute_gaql to find user lists:
    SELECT user_list.id, user_list.name, user_list.type,
           user_list.size_for_display
    FROM user_list ORDER BY user_list.name

  Args:
      customer_id: The customer ID (digits only).
      ad_group_resource_name: Full resource name of the ad group
          (e.g. "customers/123/adGroups/456").
      user_list_id: The user list ID (digits only).
      exclude: If True, excludes the audience instead of targeting.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created criterion's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("AdGroupCriterionOperation")
  cr = op.create
  cr.ad_group = ad_group_resource_name
  if exclude:
    cr.negative = True
  cr.user_list.user_list = (
      client.get_service("UserListService")
      .user_list_path(customer_id, user_list_id)
  )
  resource_names = execute_mutation(
      client, "AdGroupCriterionService",
      "mutate_ad_group_criteria",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}
