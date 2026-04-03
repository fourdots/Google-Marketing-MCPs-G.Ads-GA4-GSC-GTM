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
