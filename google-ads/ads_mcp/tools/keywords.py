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

"""Keyword management tools for the Google Ads API MCP."""

from typing import Any

from ads_mcp.coordinator import mcp_server as mcp
from ads_mcp.tools.api import get_ads_client
from ads_mcp.tools._helpers import (
    execute_mutation,
    format_google_ads_error,
    set_login_customer_id,
)

from google.ads.googleads.errors import GoogleAdsException
from google.ads.googleads.util import get_nested_attr
import proto


@mcp.tool()
def add_keywords(
    customer_id: str,
    ad_group_resource_name: str,
    keywords: list[dict[str, str]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Adds keywords to an ad group.

  Args:
      customer_id: The customer ID (digits only).
      ad_group_resource_name: Full resource name of the ad group
          (e.g. "customers/123/adGroups/456").
      keywords: List of keyword objects. Each must have:
          - "text" (str): The keyword text.
          - "match_type" (str): One of BROAD, PHRASE, EXACT.
          Example: [{"text": "ai tools", "match_type": "PHRASE"},
                    {"text": "best ai", "match_type": "EXACT"}]
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with count and resource_names of added keywords.
  """
  client = get_ads_client()
  operations = []
  for kw in keywords:
    op = client.get_type("AdGroupCriterionOperation")
    cr = op.create
    cr.ad_group = ad_group_resource_name
    cr.status = client.enums.AdGroupCriterionStatusEnum.ENABLED
    cr.keyword.text = kw["text"]
    cr.keyword.match_type = getattr(
        client.enums.KeywordMatchTypeEnum, kw["match_type"],
    )
    operations.append(op)
  resource_names = execute_mutation(
      client, "AdGroupCriterionService",
      "mutate_ad_group_criteria",
      customer_id, operations, login_customer_id,
  )
  return {
      "keywords_added": len(resource_names),
      "resource_names": resource_names,
  }


@mcp.tool()
def update_keyword_status(
    customer_id: str,
    criterion_resource_name: str,
    status: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Updates a keyword's status (pause, enable, or remove).

  To find criterion resource names, query:
    SELECT ad_group_criterion.resource_name,
           ad_group_criterion.keyword.text,
           ad_group_criterion.status
    FROM ad_group_criterion
    WHERE ad_group.id = {ad_group_id}
      AND ad_group_criterion.type = KEYWORD

  Args:
      customer_id: The customer ID (digits only).
      criterion_resource_name: Full resource name of the criterion
          (e.g. "customers/123/adGroupCriteria/456~789").
      status: One of: ENABLED, PAUSED, REMOVED.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated criterion's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("AdGroupCriterionOperation")
  op.update.resource_name = criterion_resource_name
  op.update.status = getattr(
      client.enums.AdGroupCriterionStatusEnum, status,
  )
  op.update_mask.paths.append("status")
  resource_names = execute_mutation(
      client, "AdGroupCriterionService",
      "mutate_ad_group_criteria",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_keyword_bid(
    customer_id: str,
    criterion_resource_name: str,
    cpc_bid_micros: int,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Updates a keyword-level CPC bid override.

  Args:
      customer_id: The customer ID (digits only).
      criterion_resource_name: Full resource name of the criterion
          (e.g. "customers/123/adGroupCriteria/456~789").
      cpc_bid_micros: Keyword-level max CPC in micros. $1 = 1000000.
          Example: $5.00 = 5000000.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated criterion's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("AdGroupCriterionOperation")
  op.update.resource_name = criterion_resource_name
  op.update.cpc_bid_micros = cpc_bid_micros
  op.update_mask.paths.append("cpc_bid_micros")
  resource_names = execute_mutation(
      client, "AdGroupCriterionService",
      "mutate_ad_group_criteria",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def add_negative_keywords_to_campaign(
    customer_id: str,
    campaign_resource_name: str,
    keywords: list[str],
    match_type: str = "BROAD",
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Adds negative keywords directly to a campaign.

  For large-scale negatives shared across campaigns, use
  create_negative_keyword_list + add_to_negative_keyword_list
  + attach_negative_keyword_list instead.

  Args:
      customer_id: The customer ID (digits only).
      campaign_resource_name: Full resource name of the campaign
          (e.g. "customers/123/campaigns/456").
      keywords: List of negative keyword strings.
      match_type: Match type for all keywords. One of:
          BROAD, PHRASE, EXACT. Default: BROAD.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with count and resource_names of added negatives.
  """
  client = get_ads_client()
  operations = []
  for kw_text in keywords:
    op = client.get_type("CampaignCriterionOperation")
    cr = op.create
    cr.campaign = campaign_resource_name
    cr.negative = True
    cr.keyword.text = kw_text
    cr.keyword.match_type = getattr(
        client.enums.KeywordMatchTypeEnum, match_type,
    )
    operations.append(op)
  resource_names = execute_mutation(
      client, "CampaignCriterionService",
      "mutate_campaign_criteria",
      customer_id, operations, login_customer_id,
  )
  return {
      "negatives_added": len(resource_names),
      "resource_names": resource_names,
  }


@mcp.tool()
def create_negative_keyword_list(
    customer_id: str,
    name: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates a shared negative keyword list.

  After creating, use add_to_negative_keyword_list to populate it,
  then attach_negative_keyword_list to apply it to campaigns.

  Args:
      customer_id: The customer ID (digits only).
      name: Name for the shared negative keyword list.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created shared set's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("SharedSetOperation")
  shared_set = op.create
  shared_set.name = name
  shared_set.type_ = client.enums.SharedSetTypeEnum.NEGATIVE_KEYWORDS
  resource_names = execute_mutation(
      client, "SharedSetService", "mutate_shared_sets",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def add_to_negative_keyword_list(
    customer_id: str,
    shared_set_resource_name: str,
    keywords: list[str],
    match_type: str = "EXACT",
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Adds keywords to a shared negative keyword list.

  Automatically batches in chunks of 1000 (API limit).

  Args:
      customer_id: The customer ID (digits only).
      shared_set_resource_name: Resource name of the shared set
          (from create_negative_keyword_list).
      keywords: List of negative keyword strings.
      match_type: Match type for all keywords. One of:
          BROAD, PHRASE, EXACT. Default: EXACT.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with total count of keywords added.
  """
  client = get_ads_client()
  operations = []
  for kw_text in keywords:
    op = client.get_type("SharedCriterionOperation")
    cr = op.create
    cr.shared_set = shared_set_resource_name
    cr.keyword.text = kw_text
    cr.keyword.match_type = getattr(
        client.enums.KeywordMatchTypeEnum, match_type,
    )
    operations.append(op)

  # Batch in chunks of 1000
  all_resource_names = []
  batch_size = 1000
  for i in range(0, len(operations), batch_size):
    batch = operations[i:i + batch_size]
    resource_names = execute_mutation(
        client, "SharedCriterionService",
        "mutate_shared_criteria",
        customer_id, batch, login_customer_id,
    )
    all_resource_names.extend(resource_names)

  return {"keywords_added": len(all_resource_names)}


@mcp.tool()
def attach_negative_keyword_list(
    customer_id: str,
    shared_set_id: str,
    campaign_ids: list[str],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Attaches a shared negative keyword list to one or more campaigns.

  Args:
      customer_id: The customer ID (digits only).
      shared_set_id: The shared set ID (digits only).
      campaign_ids: List of campaign IDs to attach the list to.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with count and resource_names of created links.
  """
  client = get_ads_client()
  campaign_service = client.get_service("CampaignService")
  shared_set_service = client.get_service("SharedSetService")
  operations = []
  for campaign_id in campaign_ids:
    op = client.get_type("CampaignSharedSetOperation")
    css = op.create
    css.campaign = campaign_service.campaign_path(
        customer_id, campaign_id,
    )
    css.shared_set = shared_set_service.shared_set_path(
        customer_id, shared_set_id,
    )
    operations.append(op)
  resource_names = execute_mutation(
      client, "CampaignSharedSetService",
      "mutate_campaign_shared_sets",
      customer_id, operations, login_customer_id,
  )
  return {
      "campaigns_linked": len(resource_names),
      "resource_names": resource_names,
  }


@mcp.tool()
def detach_negative_keyword_list(
    customer_id: str,
    campaign_shared_set_resource_name: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Detaches a shared negative keyword list from a campaign.

  To find campaign_shared_set resource names, query:
    SELECT campaign_shared_set.resource_name,
           campaign_shared_set.shared_set,
           shared_set.name
    FROM campaign_shared_set
    WHERE campaign.id = {campaign_id}

  Args:
      customer_id: The customer ID (digits only).
      campaign_shared_set_resource_name: Full resource name.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the removed link's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("CampaignSharedSetOperation")
  op.remove = campaign_shared_set_resource_name
  resource_names = execute_mutation(
      client, "CampaignSharedSetService",
      "mutate_campaign_shared_sets",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def remove_negative_keyword_from_campaign(
    customer_id: str,
    campaign_criterion_resource_name: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Removes a negative keyword from a campaign.

  To find campaign criterion resource names for negatives:
    SELECT campaign_criterion.resource_name,
           campaign_criterion.keyword.text,
           campaign_criterion.keyword.match_type
    FROM campaign_criterion
    WHERE campaign.id = {campaign_id}
      AND campaign_criterion.negative = TRUE
      AND campaign_criterion.type = KEYWORD

  Args:
      customer_id: The customer ID (digits only).
      campaign_criterion_resource_name: Full resource name.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the removed criterion's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("CampaignCriterionOperation")
  op.remove = campaign_criterion_resource_name
  resource_names = execute_mutation(
      client, "CampaignCriterionService",
      "mutate_campaign_criteria",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def remove_negative_keyword_from_list(
    customer_id: str,
    shared_criterion_resource_name: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Removes a keyword from a shared negative keyword list.

  To find shared criterion resource names:
    SELECT shared_criterion.resource_name,
           shared_criterion.keyword.text,
           shared_criterion.keyword.match_type
    FROM shared_criterion
    WHERE shared_set.resource_name = '{shared_set_resource_name}'

  Args:
      customer_id: The customer ID (digits only).
      shared_criterion_resource_name: Full resource name.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the removed criterion's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("SharedCriterionOperation")
  op.remove = shared_criterion_resource_name
  resource_names = execute_mutation(
      client, "SharedCriterionService",
      "mutate_shared_criteria",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def list_shared_sets(
    customer_id: str,
    login_customer_id: str | None = None,
) -> list[dict[str, Any]]:
  """Lists all shared sets (negative keyword lists) in the account.

  Args:
      customer_id: The customer ID (digits only).
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      List of dicts with shared set details.
  """
  client = get_ads_client()
  set_login_customer_id(client, login_customer_id)
  ads_service = client.get_service("GoogleAdsService")
  query = """
      SELECT shared_set.id, shared_set.name, shared_set.type,
             shared_set.status, shared_set.member_count
      FROM shared_set
      ORDER BY shared_set.name
  """
  try:
    results = ads_service.search_stream(
        query=query, customer_id=customer_id,
    )
    output = []
    for batch in results:
      for row in batch.results:
        ss = row.shared_set
        output.append({
            "id": ss.id,
            "name": ss.name,
            "type": ss.type_.name if isinstance(
                ss.type_, proto.Enum
            ) else str(ss.type_),
            "status": ss.status.name if isinstance(
                ss.status, proto.Enum
            ) else str(ss.status),
            "member_count": ss.member_count,
            "resource_name": ss.resource_name,
        })
    return output
  except GoogleAdsException as e:
    raise RuntimeError(format_google_ads_error(e)) from e
