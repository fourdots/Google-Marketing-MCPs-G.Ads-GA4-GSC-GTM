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

"""Customer acquisition (lifecycle goal) tools for the Google Ads MCP."""

from typing import Any

from ads_mcp.coordinator import mcp_server as mcp
from ads_mcp.tools.api import get_ads_client
from ads_mcp.tools._helpers import (
    format_google_ads_error,
    set_login_customer_id,
)

from google.ads.googleads.errors import GoogleAdsException


# CustomerAcquisitionOptimizationModeEnum members. Note the singular
# "CUSTOMER" -- the API does not use the plural forms.
OPTIMIZATION_MODES = (
    "TARGET_ALL_EQUALLY",
    "BID_HIGHER_FOR_NEW_CUSTOMER",
    "TARGET_NEW_CUSTOMER",
)


@mcp.tool()
def configure_campaign_lifecycle_goal(
    customer_id: str,
    campaign_id: str,
    optimization_mode: str,
    value: float | None = None,
    high_lifetime_value: float | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Sets a campaign's customer acquisition (new customer) mode.

  Campaigns default to TARGET_ALL_EQUALLY, which is a no-op: it makes
  account-level new-customer values inert. Set one of the other two
  modes for acquisition bidding to actually take effect.

  PRECONDITIONS. The API rejects the call unless all of these hold
  (verified live -- it returns CUSTOMER_ACQUISITION_MISSING_* and
  INCOMPATIBLE_BIDDING_STRATEGY rather than partially applying):

    1. At least one user list is labelled with an existing-customer
       category via `set_user_list_customer_type`, or you get
       CUSTOMER_ACQUISITION_MISSING_EXISTING_CUSTOMER_DEFINITION.
    2. To pass `high_lifetime_value`, a list must carry the
       HIGH_VALUE_CUSTOMERS label, or you get
       CUSTOMER_ACQUISITION_MISSING_HIGH_VALUE_CUSTOMER_DEFINITION.
    3. The campaign uses a conversion-value bidding strategy
       (MAXIMIZE_CONVERSION_VALUE / TARGET_ROAS). Manual and
       clicks-based strategies return INCOMPATIBLE_BIDDING_STRATEGY.

  So the order is: label lists first, then configure campaigns.

  Read current state with `get_campaign_lifecycle_goals`.

  Args:
      customer_id: The customer ID (digits only).
      campaign_id: The campaign ID (digits only).
      optimization_mode: One of TARGET_ALL_EQUALLY (default, no-op),
          BID_HIGHER_FOR_NEW_CUSTOMER (bid more for new customers),
          TARGET_NEW_CUSTOMER (bid only for new customers).
      value: Optional per-campaign value of a new customer, in
          account currency. Overrides the account-level value.
      high_lifetime_value: Optional per-campaign value of a
          high-lifetime-value new customer. Must be >= value.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the configured goal's resource_name.
  """
  if optimization_mode not in OPTIMIZATION_MODES:
    raise ValueError(
        f"optimization_mode must be one of "
        f"{', '.join(OPTIMIZATION_MODES)}. Got: {optimization_mode}"
    )
  if (
      value is not None
      and high_lifetime_value is not None
      and high_lifetime_value < value
  ):
    raise ValueError(
        f"high_lifetime_value ({high_lifetime_value}) must be greater "
        f"than or equal to value ({value})."
    )

  client = get_ads_client()
  set_login_customer_id(client, login_customer_id)
  service = client.get_service("CampaignLifecycleGoalService")

  op = client.get_type("CampaignLifecycleGoalOperation")
  goal = op.create
  goal.campaign = (
      client.get_service("CampaignService")
      .campaign_path(customer_id, campaign_id)
  )
  settings = goal.customer_acquisition_goal_settings
  settings.optimization_mode = getattr(
      client.enums.CustomerAcquisitionOptimizationModeEnum,
      optimization_mode,
  )
  if value is not None:
    settings.value_settings.value = value
  if high_lifetime_value is not None:
    settings.value_settings.high_lifetime_value = high_lifetime_value

  try:
    response = service.configure_campaign_lifecycle_goals(
        customer_id=customer_id, operation=op,
    )
  except GoogleAdsException as e:
    raise RuntimeError(format_google_ads_error(e)) from e

  return {
      "resource_name": getattr(response.result, "resource_name", ""),
      "optimization_mode": optimization_mode,
  }


@mcp.tool()
def configure_customer_lifecycle_goals(
    customer_id: str,
    value: float,
    high_lifetime_value: float | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Sets account-level new customer values.

  These values only influence bidding on campaigns whose
  optimization_mode is not TARGET_ALL_EQUALLY -- see
  `configure_campaign_lifecycle_goal`.

  Set `value` to what acquiring a new customer is actually worth to
  you, not the first purchase amount. For a subscription product that
  usually means expected lifetime margin, not one month's price.

  Read current state with:
    SELECT customer_lifecycle_goal.customer_acquisition_goal_value_settings.value,
           customer_lifecycle_goal.customer_acquisition_goal_value_settings.high_lifetime_value
    FROM customer_lifecycle_goal

  Args:
      customer_id: The customer ID (digits only).
      value: Value of a new customer, in account currency.
      high_lifetime_value: Optional value of a high-lifetime-value
          new customer. Must be >= value.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the configured goal's resource_name.
  """
  if high_lifetime_value is not None and high_lifetime_value < value:
    raise ValueError(
        f"high_lifetime_value ({high_lifetime_value}) must be greater "
        f"than or equal to value ({value})."
    )

  client = get_ads_client()
  set_login_customer_id(client, login_customer_id)
  service = client.get_service("CustomerLifecycleGoalService")

  op = client.get_type("CustomerLifecycleGoalOperation")
  goal = op.create
  settings = goal.customer_acquisition_goal_value_settings
  settings.value = value
  op.update_mask.paths.append(
      "customer_acquisition_goal_value_settings.value"
  )
  if high_lifetime_value is not None:
    settings.high_lifetime_value = high_lifetime_value
    op.update_mask.paths.append(
        "customer_acquisition_goal_value_settings.high_lifetime_value"
    )

  try:
    response = service.configure_customer_lifecycle_goals(
        customer_id=customer_id, operation=op,
    )
  except GoogleAdsException as e:
    raise RuntimeError(format_google_ads_error(e)) from e

  return {
      "resource_name": getattr(response.result, "resource_name", ""),
      "value": value,
      "high_lifetime_value": high_lifetime_value,
  }


@mcp.tool()
def get_campaign_lifecycle_goals(
    customer_id: str,
    login_customer_id: str | None = None,
) -> list[dict[str, Any]]:
  """Lists per-campaign customer acquisition settings, with names.

  GAQL rejects selecting `campaign_lifecycle_goal` fields alongside
  `campaign` (PROHIBITED_RESOURCE_TYPE_IN_SELECT_CLAUSE), and the
  lifecycle goal resource returns only campaign resource names. This
  runs both queries and joins them so callers don't have to.

  Campaigns with no lifecycle goal row are returned with
  optimization_mode "TARGET_ALL_EQUALLY (default)" -- the effective
  behaviour, which is that acquisition bidding is off.

  Args:
      customer_id: The customer ID (digits only).
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      List of dicts, one per non-removed campaign.
  """
  client = get_ads_client()
  set_login_customer_id(client, login_customer_id)
  ads_service = client.get_service("GoogleAdsService")

  goals_query = """
      SELECT campaign_lifecycle_goal.campaign,
             campaign_lifecycle_goal.customer_acquisition_goal_settings.optimization_mode,
             campaign_lifecycle_goal.customer_acquisition_goal_settings.value_settings.value,
             campaign_lifecycle_goal.customer_acquisition_goal_settings.value_settings.high_lifetime_value
      FROM campaign_lifecycle_goal
  """
  campaigns_query = """
      SELECT campaign.id, campaign.name, campaign.status,
             campaign.advertising_channel_type
      FROM campaign
      WHERE campaign.status != 'REMOVED'
      ORDER BY campaign.name
  """
  try:
    goals: dict[str, dict[str, Any]] = {}
    for batch in ads_service.search_stream(
        query=goals_query, customer_id=customer_id,
    ):
      for row in batch.results:
        clg = row.campaign_lifecycle_goal
        settings = clg.customer_acquisition_goal_settings
        goals[clg.campaign] = {
            "optimization_mode": settings.optimization_mode.name,
            "value": settings.value_settings.value,
            "high_lifetime_value": (
                settings.value_settings.high_lifetime_value
            ),
        }

    output = []
    for batch in ads_service.search_stream(
        query=campaigns_query, customer_id=customer_id,
    ):
      for row in batch.results:
        c = row.campaign
        goal = goals.get(c.resource_name)
        output.append({
            "campaign_id": c.id,
            "campaign_name": c.name,
            "status": c.status.name,
            "channel_type": c.advertising_channel_type.name,
            "optimization_mode": (
                goal["optimization_mode"] if goal
                else "TARGET_ALL_EQUALLY (default)"
            ),
            "value": goal["value"] if goal else None,
            "high_lifetime_value": (
                goal["high_lifetime_value"] if goal else None
            ),
            "configured": goal is not None,
        })
    return output
  except GoogleAdsException as e:
    raise RuntimeError(format_google_ads_error(e)) from e
