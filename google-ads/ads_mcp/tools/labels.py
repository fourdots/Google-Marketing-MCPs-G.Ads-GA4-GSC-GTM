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

"""Label management tools for the Google Ads API MCP."""

from typing import Any

from ads_mcp.coordinator import mcp_server as mcp
from ads_mcp.tools.api import get_ads_client
from ads_mcp.tools._helpers import execute_mutation


@mcp.tool()
def create_label(
    customer_id: str,
    name: str,
    description: str | None = None,
    background_color: str | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates a label for organizing campaigns, ad groups, or ads.

  Args:
      customer_id: The customer ID (digits only).
      name: Label name.
      description: Optional label description.
      background_color: Optional hex color code with #
          (e.g. "#FF0000" for red, "#4285F4" for Google blue).
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created label's resource_name and ID.
  """
  client = get_ads_client()
  op = client.get_type("LabelOperation")
  label = op.create
  label.name = name
  if description:
    label.description = description
  if background_color:
    label.text_label.background_color = background_color
  resource_names = execute_mutation(
      client, "LabelService", "mutate_labels",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def apply_label_to_campaign(
    customer_id: str,
    campaign_id: str,
    label_id: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Applies a label to a campaign.

  Args:
      customer_id: The customer ID (digits only).
      campaign_id: The campaign ID (digits only).
      label_id: The label ID (digits only).
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created campaign-label link's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("CampaignLabelOperation")
  cl = op.create
  cl.campaign = client.get_service(
      "CampaignService"
  ).campaign_path(customer_id, campaign_id)
  cl.label = client.get_service(
      "LabelService"
  ).label_path(customer_id, label_id)
  resource_names = execute_mutation(
      client, "CampaignLabelService",
      "mutate_campaign_labels",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def apply_label_to_ad_group(
    customer_id: str,
    ad_group_id: str,
    label_id: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Applies a label to an ad group.

  Args:
      customer_id: The customer ID (digits only).
      ad_group_id: The ad group ID (digits only).
      label_id: The label ID (digits only).
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created ad_group-label link's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("AdGroupLabelOperation")
  agl = op.create
  agl.ad_group = client.get_service(
      "AdGroupService"
  ).ad_group_path(customer_id, ad_group_id)
  agl.label = client.get_service(
      "LabelService"
  ).label_path(customer_id, label_id)
  resource_names = execute_mutation(
      client, "AdGroupLabelService",
      "mutate_ad_group_labels",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def apply_label_to_ad(
    customer_id: str,
    ad_group_id: str,
    ad_id: str,
    label_id: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Applies a label to an ad.

  Args:
      customer_id: The customer ID (digits only).
      ad_group_id: The ad group ID (digits only).
      ad_id: The ad ID (digits only).
      label_id: The label ID (digits only).
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created ad-label link's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("AdGroupAdLabelOperation")
  aal = op.create
  aal.ad_group_ad = client.get_service(
      "AdGroupAdService"
  ).ad_group_ad_path(customer_id, ad_group_id, ad_id)
  aal.label = client.get_service(
      "LabelService"
  ).label_path(customer_id, label_id)
  resource_names = execute_mutation(
      client, "AdGroupAdLabelService",
      "mutate_ad_group_ad_labels",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}
