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

"""Campaign management tools for the Google Ads API MCP."""

from typing import Any

from ads_mcp.coordinator import mcp_server as mcp
from ads_mcp.tools.api import get_ads_client
from ads_mcp.tools._helpers import (
    execute_mutation,
    merge_target_restrictions,
    set_login_customer_id,
    validate_text_length,
)

from google.ads.googleads.errors import GoogleAdsException


@mcp.tool()
def create_campaign_budget(
    customer_id: str,
    name: str,
    amount_micros: int,
    is_shared: bool = False,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates a campaign budget.

  Args:
      customer_id: The customer ID (digits only).
      name: Budget name (e.g. "My Campaign Budget").
      amount_micros: Daily budget in micros. $1 = 1000000.
          Example: $30/day = 30000000.
      is_shared: If True, budget can be shared across campaigns.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created budget's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("CampaignBudgetOperation")
  budget = op.create
  budget.name = name
  budget.amount_micros = amount_micros
  budget.delivery_method = (
      client.enums.BudgetDeliveryMethodEnum.STANDARD
  )
  budget.explicitly_shared = is_shared
  resource_names = execute_mutation(
      client, "CampaignBudgetService", "mutate_campaign_budgets",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def create_campaign(
    customer_id: str,
    name: str,
    budget_resource_name: str,
    channel_type: str = "SEARCH",
    status: str = "PAUSED",
    bidding_strategy: str = "MANUAL_CPC",
    target_cpa_micros: int | None = None,
    target_roas: float | None = None,
    enhanced_cpc: bool = False,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates a campaign.

  Args:
      customer_id: The customer ID (digits only).
      name: Campaign name.
      budget_resource_name: Resource name of the budget to use
          (from create_campaign_budget).
      channel_type: One of: SEARCH, DISPLAY, SHOPPING,
          VIDEO, PERFORMANCE_MAX. Default: SEARCH.
      status: One of: PAUSED, ENABLED. Default: PAUSED.
      bidding_strategy: One of: MANUAL_CPC, MAXIMIZE_CLICKS,
          MAXIMIZE_CONVERSIONS, MAXIMIZE_CONVERSION_VALUE,
          TARGET_CPA, TARGET_ROAS. Default: MANUAL_CPC.
      target_cpa_micros: Target CPA in micros (for TARGET_CPA or
          MAXIMIZE_CONVERSIONS). $10 = 10000000.
      target_roas: Target ROAS as a float (for TARGET_ROAS or
          MAXIMIZE_CONVERSION_VALUE). 2.0 = 200% ROAS.
      enhanced_cpc: Enable enhanced CPC (only for MANUAL_CPC).
          Note: Some accounts may reject enhanced_cpc on create.
          If you get OPERATION_NOT_PERMITTED_FOR_CONTEXT, create
          with enhanced_cpc=False, then update via
          update_campaign_bidding after creation.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created campaign's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("CampaignOperation")
  c = op.create
  c.name = name
  c.campaign_budget = budget_resource_name

  # Status
  status_enum = client.enums.CampaignStatusEnum
  c.status = getattr(status_enum, status)

  # Channel type
  channel_enum = client.enums.AdvertisingChannelTypeEnum
  c.advertising_channel_type = getattr(channel_enum, channel_type)

  # Bidding strategy
  if bidding_strategy == "MANUAL_CPC":
    c.manual_cpc.enhanced_cpc_enabled = enhanced_cpc
  elif bidding_strategy == "MAXIMIZE_CLICKS":
    c.maximize_clicks.cpc_bid_ceiling_micros = (
        target_cpa_micros or 0
    )
  elif bidding_strategy == "MAXIMIZE_CONVERSIONS":
    if target_cpa_micros is not None:
      c.maximize_conversions.target_cpa_micros = target_cpa_micros
    else:
      c.maximize_conversions.target_cpa_micros = 0
  elif bidding_strategy == "TARGET_CPA":
    c.target_cpa.target_cpa_micros = target_cpa_micros or 0
  elif bidding_strategy == "MAXIMIZE_CONVERSION_VALUE":
    if target_roas is not None:
      c.maximize_conversion_value.target_roas = target_roas
  elif bidding_strategy == "TARGET_ROAS":
    c.target_roas.target_roas = target_roas or 0.0

  # Network settings (sensible defaults per channel)
  if channel_type == "SEARCH":
    c.network_settings.target_google_search = True
    c.network_settings.target_search_network = False
    c.network_settings.target_content_network = False
    c.network_settings.target_partner_search_network = False
  elif channel_type == "DISPLAY":
    c.network_settings.target_google_search = False
    c.network_settings.target_search_network = False
    c.network_settings.target_content_network = True
    c.network_settings.target_partner_search_network = False

  # EU political advertising compliance
  c.contains_eu_political_advertising = (
      client.enums.EuPoliticalAdvertisingStatusEnum
      .DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING
  )

  resource_names = execute_mutation(
      client, "CampaignService", "mutate_campaigns",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_campaign_status(
    customer_id: str,
    campaign_id: str,
    status: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Updates a campaign's status (pause, enable, or remove).

  Args:
      customer_id: The customer ID (digits only).
      campaign_id: The campaign ID (digits only).
      status: One of: PAUSED, ENABLED, REMOVED.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated campaign's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("CampaignService")
  op = client.get_type("CampaignOperation")
  op.update.resource_name = service.campaign_path(
      customer_id, campaign_id,
  )
  op.update.status = getattr(client.enums.CampaignStatusEnum, status)
  op.update_mask.paths.append("status")
  resource_names = execute_mutation(
      client, "CampaignService", "mutate_campaigns",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_campaign_budget(
    customer_id: str,
    budget_id: str,
    amount_micros: int,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Updates a campaign budget's daily amount.

  To find the budget_id, query:
    SELECT campaign.campaign_budget FROM campaign
    WHERE campaign.id = {campaign_id}
  Then extract the numeric ID from the resource name.

  Args:
      customer_id: The customer ID (digits only).
      budget_id: The budget ID (digits only).
      amount_micros: New daily budget in micros. $1 = 1000000.
          Example: $50/day = 50000000.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated budget's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("CampaignBudgetService")
  op = client.get_type("CampaignBudgetOperation")
  op.update.resource_name = service.campaign_budget_path(
      customer_id, budget_id,
  )
  op.update.amount_micros = amount_micros
  op.update_mask.paths.append("amount_micros")
  resource_names = execute_mutation(
      client, "CampaignBudgetService", "mutate_campaign_budgets",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_campaign_network_settings(
    customer_id: str,
    campaign_id: str,
    target_google_search: bool | None = None,
    target_search_network: bool | None = None,
    target_content_network: bool | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Updates a campaign's network settings.

  Only provided fields are updated. Omit a field to leave it unchanged.

  Args:
      customer_id: The customer ID (digits only).
      campaign_id: The campaign ID (digits only).
      target_google_search: Show ads on Google Search.
      target_search_network: Show ads on Search Partners.
      target_content_network: Show ads on Display Network.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated campaign's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("CampaignService")
  op = client.get_type("CampaignOperation")
  op.update.resource_name = service.campaign_path(
      customer_id, campaign_id,
  )
  fields = {
      "network_settings.target_google_search": target_google_search,
      "network_settings.target_search_network": target_search_network,
      "network_settings.target_content_network": target_content_network,
  }
  for path, value in fields.items():
    if value is not None:
      # Navigate to the nested field and set it
      parts = path.split(".")
      obj = op.update
      for part in parts[:-1]:
        obj = getattr(obj, part)
      setattr(obj, parts[-1], value)
      op.update_mask.paths.append(path)

  if not op.update_mask.paths:
    raise ValueError("At least one network setting must be provided.")

  resource_names = execute_mutation(
      client, "CampaignService", "mutate_campaigns",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_campaign_bidding(
    customer_id: str,
    campaign_id: str,
    bidding_strategy: str,
    target_cpa_micros: int | None = None,
    target_roas: float | None = None,
    enhanced_cpc: bool | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Updates a campaign's bidding strategy.

  Args:
      customer_id: The customer ID (digits only).
      campaign_id: The campaign ID (digits only).
      bidding_strategy: One of: MANUAL_CPC, MAXIMIZE_CLICKS,
          MAXIMIZE_CONVERSIONS, MAXIMIZE_CONVERSION_VALUE,
          TARGET_CPA, TARGET_ROAS.
      target_cpa_micros: Target CPA in micros (for TARGET_CPA or
          MAXIMIZE_CONVERSIONS). $10 = 10000000.
          For MAXIMIZE_CLICKS: optional max CPC cap in micros.
      target_roas: Target ROAS float (for TARGET_ROAS or
          MAXIMIZE_CONVERSION_VALUE). 2.0 = 200% ROAS.
      enhanced_cpc: Enable enhanced CPC (only for MANUAL_CPC).
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated campaign's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("CampaignService")
  op = client.get_type("CampaignOperation")
  op.update.resource_name = service.campaign_path(
      customer_id, campaign_id,
  )

  if bidding_strategy == "MANUAL_CPC":
    op.update.manual_cpc.enhanced_cpc_enabled = (
        enhanced_cpc if enhanced_cpc is not None else False
    )
    op.update_mask.paths.append("manual_cpc.enhanced_cpc_enabled")
  elif bidding_strategy == "MAXIMIZE_CLICKS":
    cap = target_cpa_micros if target_cpa_micros is not None else 0
    op.update.maximize_clicks.cpc_bid_ceiling_micros = cap
    op.update_mask.paths.append(
        "maximize_clicks.cpc_bid_ceiling_micros"
    )
  elif bidding_strategy == "MAXIMIZE_CONVERSIONS":
    cpa = target_cpa_micros if target_cpa_micros is not None else 0
    op.update.maximize_conversions.target_cpa_micros = cpa
    op.update_mask.paths.append(
        "maximize_conversions.target_cpa_micros"
    )
  elif bidding_strategy == "TARGET_CPA":
    op.update.target_cpa.target_cpa_micros = (
        target_cpa_micros or 0
    )
    op.update_mask.paths.append("target_cpa.target_cpa_micros")
  elif bidding_strategy == "MAXIMIZE_CONVERSION_VALUE":
    if target_roas is not None:
      op.update.maximize_conversion_value.target_roas = target_roas
      op.update_mask.paths.append(
          "maximize_conversion_value.target_roas"
      )
  elif bidding_strategy == "TARGET_ROAS":
    op.update.target_roas.target_roas = target_roas or 0.0
    op.update_mask.paths.append("target_roas.target_roas")
  else:
    raise ValueError(
        f"Unknown bidding_strategy: {bidding_strategy}. "
        "Use: MANUAL_CPC, MAXIMIZE_CLICKS, MAXIMIZE_CONVERSIONS, "
        "MAXIMIZE_CONVERSION_VALUE, TARGET_CPA, TARGET_ROAS."
    )

  resource_names = execute_mutation(
      client, "CampaignService", "mutate_campaigns",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def set_campaign_targeting(
    customer_id: str,
    campaign_resource_name: str,
    geo_target_ids: list[int] | None = None,
    language_ids: list[int] | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Sets geographic and language targeting for a campaign.

  Adds targeting criteria. Does not remove existing criteria.
  Common geo IDs: 2840=US, 2826=UK, 2124=Canada, 2036=Australia.
  Common language IDs: 1000=English, 1003=Spanish, 1001=French.

  Args:
      customer_id: The customer ID (digits only).
      campaign_resource_name: Full resource name of the campaign
          (e.g. "customers/123/campaigns/456").
      geo_target_ids: List of geo target constant IDs.
      language_ids: List of language constant IDs.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with count of criteria added and their resource_names.
  """
  if not geo_target_ids and not language_ids:
    raise ValueError(
        "At least one of geo_target_ids or language_ids "
        "must be provided."
    )

  client = get_ads_client()
  operations = []

  if geo_target_ids:
    geo_service = client.get_service("GeoTargetConstantService")
    for geo_id in geo_target_ids:
      op = client.get_type("CampaignCriterionOperation")
      cr = op.create
      cr.campaign = campaign_resource_name
      cr.location.geo_target_constant = (
          geo_service.geo_target_constant_path(geo_id)
      )
      operations.append(op)

  if language_ids:
    ads_service = client.get_service("GoogleAdsService")
    for lang_id in language_ids:
      op = client.get_type("CampaignCriterionOperation")
      cr = op.create
      cr.campaign = campaign_resource_name
      cr.language.language_constant = (
          ads_service.language_constant_path(lang_id)
      )
      operations.append(op)

  resource_names = execute_mutation(
      client, "CampaignCriterionService",
      "mutate_campaign_criteria",
      customer_id, operations, login_customer_id,
  )
  return {
      "criteria_added": len(resource_names),
      "resource_names": resource_names,
  }


@mcp.tool()
def remove_campaign_targeting(
    customer_id: str,
    campaign_criterion_resource_name: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Removes a targeting criterion (geo, language, etc.) from a campaign.

  To find criterion resource names, query:
    SELECT campaign_criterion.resource_name,
           campaign_criterion.location.geo_target_constant,
           campaign_criterion.language.language_constant
    FROM campaign_criterion
    WHERE campaign.id = {campaign_id}
      AND campaign_criterion.negative = FALSE

  Args:
      customer_id: The customer ID (digits only).
      campaign_criterion_resource_name: Full resource name of the
          criterion to remove.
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
def update_campaign_url_options(
    customer_id: str,
    campaign_id: str,
    final_url_suffix: str | None = None,
    custom_parameters: list[dict[str, str]] | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Sets UTM tracking and custom parameters at campaign level.

  Args:
      customer_id: The customer ID (digits only).
      campaign_id: The campaign ID (digits only).
      final_url_suffix: URL suffix appended to all final URLs.
          Example: "utm_source=google&utm_medium=cpc&utm_campaign={campaignid}"
          Supports ValueTrack parameters: {campaignid}, {adgroupid},
          {creative}, {keyword}, {matchtype}, {network}, {device}.
      custom_parameters: List of custom parameter dicts with
          "key" and "value". Max 8 parameters, keys max 16 chars
          (lowercase, no spaces), values max 250 chars.
          Example: [{"key": "adgroup", "value": "{adgroupid}"},
                    {"key": "kw", "value": "{keyword}"}]
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated campaign's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("CampaignService")
  op = client.get_type("CampaignOperation")
  op.update.resource_name = service.campaign_path(
      customer_id, campaign_id,
  )

  if final_url_suffix is not None:
    op.update.final_url_suffix = final_url_suffix
    op.update_mask.paths.append("final_url_suffix")

  if custom_parameters is not None:
    for param in custom_parameters:
      cp = client.get_type("CustomParameter")
      cp.key = param["key"]
      cp.value = param["value"]
      op.update.url_custom_parameters.append(cp)
    op.update_mask.paths.append("url_custom_parameters")

  if not op.update_mask.paths:
    raise ValueError(
        "Provide final_url_suffix and/or custom_parameters."
    )

  resource_names = execute_mutation(
      client, "CampaignService", "mutate_campaigns",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_campaign_budget_assignment(
    customer_id: str,
    campaign_id: str,
    budget_resource_name: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Reassigns which budget a campaign uses.

  Use this to detach a campaign from a shared/portfolio budget
  and assign it to a new standalone budget (created via
  create_campaign_budget).

  Args:
      customer_id: The customer ID (digits only).
      campaign_id: The campaign ID (digits only).
      budget_resource_name: Full resource name of the new budget
          (from create_campaign_budget).
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated campaign's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("CampaignService")
  op = client.get_type("CampaignOperation")
  op.update.resource_name = service.campaign_path(
      customer_id, campaign_id,
  )
  op.update.campaign_budget = budget_resource_name
  op.update_mask.paths.append("campaign_budget")
  resource_names = execute_mutation(
      client, "CampaignService", "mutate_campaigns",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_campaign_settings(
    customer_id: str,
    campaign_id: str,
    positive_geo_target_type: str | None = None,
    negative_geo_target_type: str | None = None,
    ad_rotation: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Updates miscellaneous campaign settings.

  Only provided fields are updated.

  Args:
      customer_id: The customer ID (digits only).
      campaign_id: The campaign ID (digits only).
      positive_geo_target_type: Location targeting type.
          PRESENCE = people IN the location (recommended).
          PRESENCE_OR_INTEREST = people in OR interested in location.
          AREA_OF_INTEREST = people searching for the location.
      negative_geo_target_type: Negative location targeting type.
          PRESENCE = exclude people IN the location.
          PRESENCE_OR_INTEREST = exclude people in OR interested.
      ad_rotation: One of: OPTIMIZE (Google picks best ads),
          ROTATE_INDEFINITELY (show ads evenly).
      start_date: Campaign start date as "YYYY-MM-DD".
      end_date: Campaign end date as "YYYY-MM-DD".
          Pass empty string "" to remove end date.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated campaign's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("CampaignService")
  op = client.get_type("CampaignOperation")
  op.update.resource_name = service.campaign_path(
      customer_id, campaign_id,
  )

  if positive_geo_target_type is not None:
    op.update.geo_target_type_setting.positive_geo_target_type = (
        getattr(
            client.enums.PositiveGeoTargetTypeEnum,
            positive_geo_target_type,
        )
    )
    op.update_mask.paths.append(
        "geo_target_type_setting.positive_geo_target_type"
    )

  if negative_geo_target_type is not None:
    op.update.geo_target_type_setting.negative_geo_target_type = (
        getattr(
            client.enums.NegativeGeoTargetTypeEnum,
            negative_geo_target_type,
        )
    )
    op.update_mask.paths.append(
        "geo_target_type_setting.negative_geo_target_type"
    )

  if ad_rotation is not None:
    op.update.ad_serving_optimization_status = getattr(
        client.enums.AdServingOptimizationStatusEnum, ad_rotation,
    )
    op.update_mask.paths.append("ad_serving_optimization_status")

  if start_date is not None:
    op.update.start_date = start_date
    op.update_mask.paths.append("start_date")

  if end_date is not None:
    op.update.end_date = end_date
    op.update_mask.paths.append("end_date")

  if not op.update_mask.paths:
    raise ValueError("At least one setting must be provided.")

  resource_names = execute_mutation(
      client, "CampaignService", "mutate_campaigns",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_campaign_devices(
    customer_id: str,
    campaign_id: str,
    devices: dict[str, int],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Sets device bid adjustments for a campaign.

  Args:
      customer_id: The customer ID (digits only).
      campaign_id: The campaign ID (digits only).
      devices: Dict of device to bid adjustment percentage.
          Keys: "MOBILE", "DESKTOP", "TABLET".
          Values: percentage adjustment.
            0 = no adjustment
            50 = +50% bid increase
            -50 = -50% bid decrease
            -100 = exclude device entirely (mobile only)
          Example: {"MOBILE": -100, "DESKTOP": 0, "TABLET": -50}
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with count and resource_names of bid modifiers set.
  """
  client = get_ads_client()
  campaign_service = client.get_service("CampaignService")
  campaign_rn = campaign_service.campaign_path(
      customer_id, campaign_id,
  )
  operations = []
  for device_name, pct in devices.items():
    op = client.get_type("CampaignBidModifierOperation")
    modifier = op.create
    modifier.campaign = campaign_rn
    modifier.device.type_ = getattr(
        client.enums.DeviceEnum, device_name,
    )
    # Convert percentage to multiplier: -50% = 0.5, +50% = 1.5
    modifier.bid_modifier = 1.0 + (pct / 100.0)
    operations.append(op)
  resource_names = execute_mutation(
      client, "CampaignBidModifierService",
      "mutate_campaign_bid_modifiers",
      customer_id, operations, login_customer_id,
  )
  return {
      "modifiers_set": len(resource_names),
      "resource_names": resource_names,
  }


@mcp.tool()
def update_campaign_ad_schedule(
    customer_id: str,
    campaign_resource_name: str,
    schedules: list[dict[str, Any]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Sets ad scheduling (dayparting) for a campaign.

  Adds schedule criteria. Remove existing schedules first if
  needed using remove_campaign_targeting.

  Args:
      customer_id: The customer ID (digits only).
      campaign_resource_name: Full resource name of the campaign.
      schedules: List of schedule dicts. Each must have:
          - "day": MONDAY, TUESDAY, WEDNESDAY, THURSDAY,
            FRIDAY, SATURDAY, SUNDAY.
          - "start_hour": 0-23.
          - "end_hour": 0-24 (24 = midnight end).
          - "start_minute": (optional) ZERO, FIFTEEN, THIRTY,
            FORTY_FIVE. Default: ZERO.
          - "end_minute": (optional) same. Default: ZERO.
          Example: [{"day": "MONDAY", "start_hour": 8,
                     "end_hour": 22}]
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with count and resource_names of schedules added.
  """
  client = get_ads_client()
  operations = []
  for sched in schedules:
    op = client.get_type("CampaignCriterionOperation")
    cr = op.create
    cr.campaign = campaign_resource_name
    cr.ad_schedule.day_of_week = getattr(
        client.enums.DayOfWeekEnum, sched["day"],
    )
    cr.ad_schedule.start_hour = sched["start_hour"]
    cr.ad_schedule.end_hour = sched["end_hour"]
    cr.ad_schedule.start_minute = getattr(
        client.enums.MinuteOfHourEnum,
        sched.get("start_minute", "ZERO"),
    )
    cr.ad_schedule.end_minute = getattr(
        client.enums.MinuteOfHourEnum,
        sched.get("end_minute", "ZERO"),
    )
    operations.append(op)
  resource_names = execute_mutation(
      client, "CampaignCriterionService",
      "mutate_campaign_criteria",
      customer_id, operations, login_customer_id,
  )
  return {
      "schedules_added": len(resource_names),
      "resource_names": resource_names,
  }


@mcp.tool()
def add_campaign_negative_placements(
    customer_id: str,
    campaign_resource_name: str,
    placements: list[str] | None = None,
    mobile_app_ids: list[str] | None = None,
    mobile_app_category_ids: list[int] | None = None,
    youtube_channel_ids: list[str] | None = None,
    youtube_video_ids: list[str] | None = None,
    content_labels: list[str] | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Excludes placements, apps or content types from a campaign.

  The negative keyword tools cover keywords only; this is how you
  exclude an actual placement. Use it to cut Display spend going to
  junk inventory -- made-for-advertising domains, quiz farms, app
  inventory you never intended to buy.

  To find what a campaign is actually spending on:
    SELECT detail_placement_view.display_name,
           detail_placement_view.placement,
           detail_placement_view.placement_type,
           metrics.cost_micros, metrics.impressions, metrics.clicks
    FROM detail_placement_view
    WHERE campaign.id = {campaign_id}
      AND segments.date DURING LAST_30_DAYS
    ORDER BY metrics.cost_micros DESC

  For an exclusion set you want on every campaign, build it once with
  `create_placement_exclusion_list` instead of repeating this call.

  Args:
      customer_id: The customer ID (digits only).
      campaign_resource_name: Full resource name of the campaign
          (e.g. "customers/123/campaigns/456").
      placements: Website URLs or domains to exclude
          (e.g. "example.com", "example.com/section").
      mobile_app_ids: App IDs to exclude. Format is the store prefix
          plus the store ID, e.g. "1-234567890" for iOS or
          "2-com.example.app" for Android.
      mobile_app_category_ids: App category constant IDs. 69500 is
          the "all apps" category -- the single exclusion that
          removes app inventory wholesale.
      youtube_channel_ids: YouTube channel IDs to exclude.
      youtube_video_ids: YouTube video IDs to exclude.
      content_labels: Content categories to exclude. Common values:
          SEXUALLY_SUGGESTIVE, BELOW_THE_FOLD, PARKED_DOMAIN,
          JUVENILE, PROFANITY, TRAGEDY, VIDEO, EMBEDDED_VIDEO,
          LIVE_STREAMING_VIDEO, SOCIAL_ISSUES.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with count of exclusions added and their resource_names.
  """
  if not any((
      placements, mobile_app_ids, mobile_app_category_ids,
      youtube_channel_ids, youtube_video_ids, content_labels,
  )):
    raise ValueError(
        "At least one of placements, mobile_app_ids, "
        "mobile_app_category_ids, youtube_channel_ids, "
        "youtube_video_ids or content_labels must be provided."
    )

  client = get_ads_client()
  operations = []

  def _new_negative():
    op = client.get_type("CampaignCriterionOperation")
    op.create.campaign = campaign_resource_name
    op.create.negative = True
    operations.append(op)
    return op.create

  for url in placements or []:
    _new_negative().placement.url = url
  for app_id in mobile_app_ids or []:
    _new_negative().mobile_application.app_id = app_id
  for category_id in mobile_app_category_ids or []:
    cr = _new_negative()
    cr.mobile_app_category.mobile_app_category_constant = (
        f"mobileAppCategoryConstants/{category_id}"
    )
  for channel_id in youtube_channel_ids or []:
    _new_negative().youtube_channel.channel_id = channel_id
  for video_id in youtube_video_ids or []:
    _new_negative().youtube_video.video_id = video_id
  for label in content_labels or []:
    cr = _new_negative()
    cr.content_label.type_ = getattr(
        client.enums.ContentLabelTypeEnum, label,
    )

  resource_names = execute_mutation(
      client, "CampaignCriterionService",
      "mutate_campaign_criteria",
      customer_id, operations, login_customer_id,
  )
  return {
      "exclusions_added": len(resource_names),
      "resource_names": resource_names,
  }


@mcp.tool()
def set_campaign_audience(
    customer_id: str,
    campaign_resource_name: str,
    user_list_id: str,
    exclude: bool = False,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Targets or excludes a user list (audience) on a campaign.

  The campaign-level counterpart to `set_ad_group_audience`, and the
  normal shape for Search observation and Display remarketing.

  IMPORTANT: whether a positive attachment observes or restricts is
  NOT set here -- it is decided by the campaign's targeting setting
  for the AUDIENCE dimension. Check it first with
  `update_campaign_targeting_setting`'s read query, or you may
  silently throttle delivery on an otherwise healthy campaign.

  Find user lists with `list_user_lists`.

  Args:
      customer_id: The customer ID (digits only).
      campaign_resource_name: Full resource name of the campaign
          (e.g. "customers/123/campaigns/456").
      user_list_id: The user list ID (digits only).
      exclude: If True, excludes the audience instead of targeting.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created criterion's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("CampaignCriterionOperation")
  cr = op.create
  cr.campaign = campaign_resource_name
  if exclude:
    cr.negative = True
  cr.user_list.user_list = (
      client.get_service("UserListService")
      .user_list_path(customer_id, user_list_id)
  )
  resource_names = execute_mutation(
      client, "CampaignCriterionService",
      "mutate_campaign_criteria",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_campaign_targeting_setting(
    customer_id: str,
    campaign_id: str,
    targeting_dimension: str,
    bid_only: bool,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Flips a targeting dimension between Observation and Targeting.

  `bid_only=True` is Observation: the audience (or other dimension)
  only adjusts bids and does NOT restrict who sees the ads.
  `bid_only=False` is Targeting: delivery is restricted to that
  dimension.

  Attaching an audience in Targeting mode by mistake is a classic
  silent throttle -- the campaign stays ENABLED and simply stops
  reaching most of its audience.

  Read current state with:
    SELECT campaign.id, campaign.name,
           campaign.targeting_setting.target_restrictions
    FROM campaign WHERE campaign.status != 'REMOVED'

  Args:
      customer_id: The customer ID (digits only).
      campaign_id: The campaign ID (digits only).
      targeting_dimension: One of: AUDIENCE, KEYWORD, TOPIC,
          PLACEMENT, GENDER, AGE_RANGE, PARENTAL_STATUS,
          INCOME_RANGE.
      bid_only: True for Observation, False for Targeting.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated campaign's resource_name.
  """
  client = get_ads_client()
  set_login_customer_id(client, login_customer_id)
  service = client.get_service("CampaignService")

  # Writing this field replaces the whole repeated set, so merge with
  # what is already there rather than dropping other dimensions.
  merged = merge_target_restrictions(
      client, customer_id, "campaign", campaign_id,
      targeting_dimension, bid_only,
  )

  op = client.get_type("CampaignOperation")
  campaign = op.update
  campaign.resource_name = service.campaign_path(
      customer_id, campaign_id,
  )
  campaign.targeting_setting.target_restrictions.extend(merged)
  op.update_mask.paths.append("targeting_setting.target_restrictions")

  resource_names = execute_mutation(
      client, "CampaignService", "mutate_campaigns",
      customer_id, [op], login_customer_id,
  )
  return {
      "resource_name": resource_names[0],
      "targeting_dimension": targeting_dimension,
      "mode": "Observation" if bid_only else "Targeting",
  }
