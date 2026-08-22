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

"""Conversion action management tools for the Google Ads API MCP."""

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
def create_conversion_action(
    customer_id: str,
    name: str,
    conversion_type: str = "WEBPAGE",
    category: str = "DEFAULT",
    counting_type: str = "ONE_PER_CLICK",
    value_per_conversion: float | None = None,
    always_use_default_value: bool = True,
    click_through_lookback_window_days: int = 30,
    view_through_lookback_window_days: int = 1,
    primary_for_goal: bool = True,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates a conversion action.

  Args:
      customer_id: The customer ID (digits only).
      name: Conversion action name (e.g. "Purchase",
          "Lead Form Submit").
      conversion_type: One of: WEBPAGE, PHONE_CALL, IMPORT,
          UPLOAD_CLICKS, UPLOAD_CALLS, CLICK_TO_CALL,
          STORE_VISIT, STORE_SALE. Default: WEBPAGE.
      category: One of: DEFAULT, PAGE_VIEW, PURCHASE, SIGNUP,
          LEAD, DOWNLOAD, ADD_TO_CART, BEGIN_CHECKOUT,
          SUBSCRIBE_PAID, PHONE_CALL_LEAD, IMPORTED_LEAD,
          SUBMIT_LEAD_FORM, BOOK_APPOINTMENT, REQUEST_QUOTE,
          GET_DIRECTIONS, OUTBOUND_CLICK, CONTACT, ENGAGEMENT,
          STORE_VISIT, STORE_SALE, QUALIFIED_LEAD,
          CONVERTED_LEAD. Default: DEFAULT.
      counting_type: ONE_PER_CLICK (leads) or
          MANY_PER_CLICK (purchases). Default: ONE_PER_CLICK.
      value_per_conversion: Default value per conversion in
          dollars (e.g. 25.0). If None, no default value is set.
      always_use_default_value: If True, always use the default
          value. If False, use transaction-specific values when
          available. Default: True.
      click_through_lookback_window_days: Days to count
          click-through conversions. Default: 30.
      view_through_lookback_window_days: Days to count
          view-through conversions. Default: 1.
      primary_for_goal: If True, this is a primary conversion
          used for bidding. If False, it's a secondary/observation
          conversion. Default: True.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created conversion action's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("ConversionActionOperation")
  action = op.create
  action.name = name
  action.type_ = getattr(
      client.enums.ConversionActionTypeEnum, conversion_type,
  )
  action.category = getattr(
      client.enums.ConversionActionCategoryEnum, category,
  )
  action.counting_type = getattr(
      client.enums.ConversionActionCountingTypeEnum, counting_type,
  )
  action.click_through_lookback_window_days = (
      click_through_lookback_window_days
  )
  action.view_through_lookback_window_days = (
      view_through_lookback_window_days
  )
  action.primary_for_goal = primary_for_goal

  if value_per_conversion is not None:
    action.value_settings.default_value = value_per_conversion
    action.value_settings.always_use_default_value = (
        always_use_default_value
    )
    action.value_settings.default_currency_code = "USD"

  resource_names = execute_mutation(
      client, "ConversionActionService",
      "mutate_conversion_actions",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_conversion_action(
    customer_id: str,
    conversion_action_id: str,
    primary_for_goal: bool | None = None,
    counting_type: str | None = None,
    category: str | None = None,
    name: str | None = None,
    status: str | None = None,
    value_per_conversion: float | None = None,
    always_use_default_value: bool | None = None,
    click_through_lookback_window_days: int | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Updates a conversion action's settings.

  Only provided fields are updated. Omit a field to leave
  it unchanged.

  Common use: demote to secondary (observation only):
    update_conversion_action(cid, action_id, primary_for_goal=False)

  Args:
      customer_id: The customer ID (digits only).
      conversion_action_id: The conversion action ID (digits only).
      primary_for_goal: True = primary (used for bidding),
          False = secondary (observation only).
      counting_type: ONE_PER_CLICK or MANY_PER_CLICK.
      category: Conversion category (e.g. PURCHASE, LEAD).
      name: New name for the conversion action.
      status: One of: ENABLED, REMOVED, HIDDEN.
      value_per_conversion: Default value in dollars.
      always_use_default_value: Whether to always use default.
      click_through_lookback_window_days: Click-through window.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated conversion action's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("ConversionActionService")
  op = client.get_type("ConversionActionOperation")
  action = op.update
  action.resource_name = service.conversion_action_path(
      customer_id, conversion_action_id,
  )

  if primary_for_goal is not None:
    action.primary_for_goal = primary_for_goal
    op.update_mask.paths.append("primary_for_goal")

  if counting_type is not None:
    action.counting_type = getattr(
        client.enums.ConversionActionCountingTypeEnum,
        counting_type,
    )
    op.update_mask.paths.append("counting_type")

  if category is not None:
    action.category = getattr(
        client.enums.ConversionActionCategoryEnum, category,
    )
    op.update_mask.paths.append("category")

  if name is not None:
    action.name = name
    op.update_mask.paths.append("name")

  if status is not None:
    action.status = getattr(
        client.enums.ConversionActionStatusEnum, status,
    )
    op.update_mask.paths.append("status")

  if value_per_conversion is not None:
    action.value_settings.default_value = value_per_conversion
    op.update_mask.paths.append("value_settings.default_value")

  if always_use_default_value is not None:
    action.value_settings.always_use_default_value = (
        always_use_default_value
    )
    op.update_mask.paths.append(
        "value_settings.always_use_default_value"
    )

  if click_through_lookback_window_days is not None:
    action.click_through_lookback_window_days = (
        click_through_lookback_window_days
    )
    op.update_mask.paths.append(
        "click_through_lookback_window_days"
    )

  if not op.update_mask.paths:
    raise ValueError(
        "At least one field must be provided to update."
    )

  resource_names = execute_mutation(
      client, "ConversionActionService",
      "mutate_conversion_actions",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def list_conversion_actions(
    customer_id: str,
    login_customer_id: str | None = None,
) -> list[dict[str, Any]]:
  """Lists all conversion actions in the account.

  Returns key details for each conversion action including
  ID, name, type, category, status, primary/secondary, and
  counting type.

  Args:
      customer_id: The customer ID (digits only).
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      List of dicts, each containing conversion action details.
  """
  client = get_ads_client()
  set_login_customer_id(client, login_customer_id)
  ads_service = client.get_service("GoogleAdsService")
  query = """
      SELECT
        conversion_action.id,
        conversion_action.name,
        conversion_action.type,
        conversion_action.category,
        conversion_action.status,
        conversion_action.primary_for_goal,
        conversion_action.counting_type,
        conversion_action.click_through_lookback_window_days,
        conversion_action.value_settings.default_value,
        conversion_action.value_settings.always_use_default_value
      FROM conversion_action
      ORDER BY conversion_action.name
  """
  try:
    results = ads_service.search_stream(
        query=query, customer_id=customer_id,
    )
    output = []
    for batch in results:
      for row in batch.results:
        ca = row.conversion_action
        entry = {
            "id": ca.id,
            "name": ca.name,
            "type": ca.type_.name if isinstance(
                ca.type_, proto.Enum
            ) else str(ca.type_),
            "category": ca.category.name if isinstance(
                ca.category, proto.Enum
            ) else str(ca.category),
            "status": ca.status.name if isinstance(
                ca.status, proto.Enum
            ) else str(ca.status),
            "primary_for_goal": ca.primary_for_goal,
            "counting_type": ca.counting_type.name if isinstance(
                ca.counting_type, proto.Enum
            ) else str(ca.counting_type),
            "lookback_days": (
                ca.click_through_lookback_window_days
            ),
            "default_value": ca.value_settings.default_value,
            "always_use_default": (
                ca.value_settings.always_use_default_value
            ),
        }
        output.append(entry)
    return output
  except GoogleAdsException as e:
    raise RuntimeError(format_google_ads_error(e)) from e


@mcp.tool()
def update_campaign_conversion_goal(
    customer_id: str,
    campaign_id: str,
    category: str,
    origin: str,
    biddable: bool,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Sets whether one campaign bids on a conversion goal.

  `update_conversion_action`'s `primary_for_goal` is account-wide.
  This is the per-campaign override, which is what you need to say
  "this campaign bids on SIGNUP only" while the rest of the account
  keeps its own goals.

  A goal is identified by the (category, origin) pair, not by a
  conversion action ID -- all conversion actions sharing that pair
  move together.

  Read current state with:
    SELECT campaign.id, campaign.name,
           campaign_conversion_goal.category,
           campaign_conversion_goal.origin,
           campaign_conversion_goal.biddable
    FROM campaign_conversion_goal
    WHERE campaign.id = {campaign_id}

  Args:
      customer_id: The customer ID (digits only).
      campaign_id: The campaign ID (digits only).
      category: Conversion category. Common values: DEFAULT,
          PAGE_VIEW, PURCHASE, SIGNUP, DOWNLOAD, ADD_TO_CART,
          BEGIN_CHECKOUT, SUBSCRIBE_PAID, PHONE_CALL_LEAD,
          IMPORTED_LEAD.
      origin: Conversion origin. One of: WEBSITE, GOOGLE_HOSTED,
          APP, CALL_FROM_ADS, STORE, YOUTUBE_HOSTED.
      biddable: True to bid on this goal, False to stop bidding.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated goal's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("CampaignConversionGoalService")
  op = client.get_type("CampaignConversionGoalOperation")
  goal = op.update
  goal.resource_name = service.campaign_conversion_goal_path(
      customer_id, campaign_id, category, origin,
  )
  goal.biddable = biddable
  op.update_mask.paths.append("biddable")

  resource_names = execute_mutation(
      client, "CampaignConversionGoalService",
      "mutate_campaign_conversion_goals",
      customer_id, [op], login_customer_id,
  )
  return {
      "resource_name": resource_names[0],
      "category": category,
      "origin": origin,
      "biddable": biddable,
  }


@mcp.tool()
def create_conversion_value_rule(
    customer_id: str,
    operation: str,
    value: float,
    user_list_ids: list[str] | None = None,
    device_types: list[str] | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates a rule that adjusts conversion value by condition.

  The main legitimate use of a small high-value audience: rather than
  targeting a list too small to serve, multiply reported conversion
  value when the converter is on it, so Smart Bidding leans toward
  that kind of user.

  A rule does NOTHING on its own. It must be added to a conversion
  value rule set -- pass the returned resource_name to
  `create_conversion_value_rule_set`.

  Args:
      customer_id: The customer ID (digits only).
      operation: How to apply `value`. One of: MULTIPLY, ADD, SET.
      value: The multiplier (for MULTIPLY, e.g. 1.5) or the amount
          in account currency (for ADD / SET).
      user_list_ids: User list IDs the rule applies to. Creates an
          AUDIENCE-dimension rule.
      device_types: Device types the rule applies to. One or more
          of: MOBILE, DESKTOP, TABLET. Creates a DEVICE-dimension
          rule.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created rule's resource_name and dimension.
  """
  if not user_list_ids and not device_types:
    raise ValueError(
        "At least one of user_list_ids or device_types must be "
        "provided."
    )
  if user_list_ids and device_types:
    raise ValueError(
        "Provide either user_list_ids or device_types, not both. "
        "A rule carries a single dimension; use one rule per "
        "condition and combine them in a rule set."
    )

  client = get_ads_client()
  op = client.get_type("ConversionValueRuleOperation")
  rule = op.create
  rule.action.operation = getattr(
      client.enums.ValueRuleOperationEnum, operation,
  )
  rule.action.value = value

  if user_list_ids:
    user_list_service = client.get_service("UserListService")
    dimension = "AUDIENCE"
    for user_list_id in user_list_ids:
      rule.audience_condition.user_lists.append(
          user_list_service.user_list_path(customer_id, user_list_id)
      )
  else:
    dimension = "DEVICE"
    for device_type in device_types:
      rule.device_condition.device_types.append(
          getattr(client.enums.ValueRuleDeviceTypeEnum, device_type)
      )

  resource_names = execute_mutation(
      client, "ConversionValueRuleService",
      "mutate_conversion_value_rules",
      customer_id, [op], login_customer_id,
  )
  return {
      "resource_name": resource_names[0],
      "dimension": dimension,
      "note": (
          "Not active yet. Add it to a rule set with "
          "create_conversion_value_rule_set."
      ),
  }


@mcp.tool()
def create_conversion_value_rule_set(
    customer_id: str,
    conversion_value_rule_resource_names: list[str],
    dimensions: list[str],
    campaign_id: str | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Activates conversion value rules by grouping them into a set.

  Rules only take effect through a set. Attach the set to the whole
  account (default) or to one campaign.

  Args:
      customer_id: The customer ID (digits only).
      conversion_value_rule_resource_names: Rules to include, from
          `create_conversion_value_rule`. Order matters: the first
          matching rule in the list wins.
      dimensions: Dimensions the rules in this set condition on.
          One or more of: AUDIENCE, DEVICE, GEO_LOCATION,
          NO_CONDITION. Must cover the rules you included.
      campaign_id: If given, attaches the set to that campaign only.
          Otherwise the set applies account-wide.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created rule set's resource_name.
  """
  if not conversion_value_rule_resource_names:
    raise ValueError(
        "conversion_value_rule_resource_names must not be empty."
    )
  if not dimensions:
    raise ValueError("dimensions must not be empty.")

  client = get_ads_client()
  op = client.get_type("ConversionValueRuleSetOperation")
  rule_set = op.create
  rule_set.conversion_value_rules.extend(
      conversion_value_rule_resource_names
  )
  for dimension in dimensions:
    rule_set.dimensions.append(
        getattr(client.enums.ValueRuleSetDimensionEnum, dimension)
    )
  if campaign_id:
    rule_set.attachment_type = (
        client.enums.ValueRuleSetAttachmentTypeEnum.CAMPAIGN
    )
    rule_set.campaign = (
        client.get_service("CampaignService")
        .campaign_path(customer_id, campaign_id)
    )
  else:
    rule_set.attachment_type = (
        client.enums.ValueRuleSetAttachmentTypeEnum.CUSTOMER
    )

  resource_names = execute_mutation(
      client, "ConversionValueRuleSetService",
      "mutate_conversion_value_rule_sets",
      customer_id, [op], login_customer_id,
  )
  return {
      "resource_name": resource_names[0],
      "attached_to": f"campaign {campaign_id}" if campaign_id
                     else "account",
  }


@mcp.tool()
def update_conversion_value_rule_status(
    customer_id: str,
    conversion_value_rule_id: str,
    status: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Pauses, enables or removes a conversion value rule.

  Args:
      customer_id: The customer ID (digits only).
      conversion_value_rule_id: The rule ID (digits only).
      status: One of: ENABLED, PAUSED, REMOVED.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated rule's resource_name.
  """
  client = get_ads_client()
  service = client.get_service("ConversionValueRuleService")
  op = client.get_type("ConversionValueRuleOperation")
  rule = op.update
  rule.resource_name = service.conversion_value_rule_path(
      customer_id, conversion_value_rule_id,
  )
  rule.status = getattr(
      client.enums.ConversionValueRuleStatusEnum, status,
  )
  op.update_mask.paths.append("status")

  resource_names = execute_mutation(
      client, "ConversionValueRuleService",
      "mutate_conversion_value_rules",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0], "status": status}
