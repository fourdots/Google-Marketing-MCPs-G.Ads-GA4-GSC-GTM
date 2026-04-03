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

"""Research and planning tools for the Google Ads API MCP."""

from datetime import datetime, timedelta
from typing import Any

from ads_mcp.coordinator import mcp_server as mcp
from ads_mcp.tools.api import get_ads_client
from ads_mcp.tools._helpers import (
    format_google_ads_error,
    set_login_customer_id,
)

from google.ads.googleads.errors import GoogleAdsException
from google.ads.googleads.util import get_nested_attr
import proto


@mcp.tool()
def get_keyword_ideas(
    customer_id: str,
    seed_keywords: list[str] | None = None,
    page_url: str | None = None,
    language_id: int = 1000,
    geo_target_ids: list[int] | None = None,
    login_customer_id: str | None = None,
) -> list[dict[str, Any]]:
  """Gets keyword ideas from Google Keyword Planner.

  Provide seed_keywords and/or page_url. At least one is required.

  Args:
      customer_id: The customer ID (digits only).
      seed_keywords: List of seed keyword strings to get ideas for.
          Example: ["ai orchestration", "multi ai chat"]
      page_url: URL to extract keyword ideas from.
      language_id: Language constant ID. Default: 1000 (English).
      geo_target_ids: List of geo target IDs for localized data.
          Default: [2840] (US). Common: 2826=UK, 2124=CA, 2036=AU.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      List of dicts with keyword text, avg monthly searches,
      competition level, and suggested bid ranges.
  """
  if not seed_keywords and not page_url:
    raise ValueError(
        "Provide at least one of seed_keywords or page_url."
    )

  client = get_ads_client()
  set_login_customer_id(client, login_customer_id)

  kp_service = client.get_service("KeywordPlanIdeaService")
  ads_service = client.get_service("GoogleAdsService")
  geo_service = client.get_service("GeoTargetConstantService")

  request = client.get_type("GenerateKeywordIdeasRequest")
  request.customer_id = customer_id
  request.language = ads_service.language_constant_path(language_id)
  request.keyword_plan_network = (
      client.enums.KeywordPlanNetworkEnum.GOOGLE_SEARCH
  )

  geos = geo_target_ids or [2840]
  for geo_id in geos:
    request.geo_target_constants.append(
        geo_service.geo_target_constant_path(geo_id)
    )

  if seed_keywords and page_url:
    request.keyword_and_url_seed.url = page_url
    request.keyword_and_url_seed.keywords.extend(seed_keywords)
  elif seed_keywords:
    request.keyword_seed.keywords.extend(seed_keywords)
  elif page_url:
    request.url_seed.url = page_url

  try:
    response = kp_service.generate_keyword_ideas(request=request)
    output = []
    for idea in response.results:
      metrics = idea.keyword_idea_metrics
      entry = {
          "keyword": idea.text,
          "avg_monthly_searches": metrics.avg_monthly_searches,
          "competition": metrics.competition.name if isinstance(
              metrics.competition, proto.Enum
          ) else str(metrics.competition),
          "competition_index": metrics.competition_index,
          "low_top_of_page_bid_micros": (
              metrics.low_top_of_page_bid_micros
          ),
          "high_top_of_page_bid_micros": (
              metrics.high_top_of_page_bid_micros
          ),
      }
      output.append(entry)
    return output
  except GoogleAdsException as e:
    raise RuntimeError(format_google_ads_error(e)) from e


@mcp.tool()
def get_change_history(
    customer_id: str,
    days_back: int = 7,
    resource_type: str | None = None,
    limit: int = 50,
    login_customer_id: str | None = None,
) -> list[dict[str, Any]]:
  """Gets recent account change history.

  Shows what changed, when, and by whom (UI, API, or rule).

  Args:
      customer_id: The customer ID (digits only).
      days_back: How many days back to look. Default: 7.
      resource_type: Filter by resource type. One of:
          CAMPAIGN, AD_GROUP, AD, KEYWORD, CRITERION,
          BID_MODIFIER, AD_GROUP_BID_MODIFIER, BUDGET,
          ASSET, ASSET_LINK. If None, shows all types.
      limit: Max number of changes to return. Default: 50.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      List of dicts with change details.
  """
  client = get_ads_client()
  set_login_customer_id(client, login_customer_id)
  ads_service = client.get_service("GoogleAdsService")

  start_date = (
      datetime.now() - timedelta(days=days_back)
  ).strftime("%Y-%m-%d")

  type_filter = ""
  if resource_type:
    type_filter = (
        f" AND change_event.change_resource_type = "
        f"'{resource_type}'"
    )

  query = f"""
      SELECT
        change_event.change_date_time,
        change_event.change_resource_type,
        change_event.changed_fields,
        change_event.client_type,
        change_event.user_email,
        change_event.resource_change_operation,
        change_event.campaign,
        change_event.ad_group,
        change_event.resource_name
      FROM change_event
      WHERE change_event.change_date_time >= '{start_date}'
        {type_filter}
      ORDER BY change_event.change_date_time DESC
      LIMIT {limit}
  """

  try:
    results = ads_service.search_stream(
        query=query, customer_id=customer_id,
    )
    output = []
    for batch in results:
      for row in batch.results:
        ce = row.change_event
        entry = {
            "date_time": ce.change_date_time,
            "resource_type": ce.change_resource_type.name
            if isinstance(ce.change_resource_type, proto.Enum)
            else str(ce.change_resource_type),
            "operation": ce.resource_change_operation.name
            if isinstance(
                ce.resource_change_operation, proto.Enum
            )
            else str(ce.resource_change_operation),
            "changed_fields": str(ce.changed_fields),
            "client_type": ce.client_type.name
            if isinstance(ce.client_type, proto.Enum)
            else str(ce.client_type),
            "user_email": ce.user_email,
            "campaign": ce.campaign,
            "ad_group": ce.ad_group,
        }
        output.append(entry)
    return output
  except GoogleAdsException as e:
    raise RuntimeError(format_google_ads_error(e)) from e
