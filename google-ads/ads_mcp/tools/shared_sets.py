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

"""Shared placement exclusion list tools for the Google Ads API MCP."""

from typing import Any

from ads_mcp.coordinator import mcp_server as mcp
from ads_mcp.tools.api import get_ads_client
from ads_mcp.tools._helpers import execute_mutation


@mcp.tool()
def create_placement_exclusion_list(
    customer_id: str,
    name: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates a shared negative placement list.

  The placement equivalent of `create_negative_keyword_list`. Use it
  to build one blocklist (e.g. made-for-advertising domains) and
  apply it across every campaign instead of excluding sites one
  campaign at a time.

  Workflow:
    1. create_placement_exclusion_list
    2. add_to_placement_exclusion_list  (populate it)
    3. attach_negative_keyword_list     (link it to campaigns)

  Step 3 is not a typo: `attach_negative_keyword_list` and
  `detach_negative_keyword_list` link ANY shared set type to a
  campaign. The names predate placement support.

  Args:
      customer_id: The customer ID (digits only).
      name: Name for the shared placement exclusion list.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created shared set's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("SharedSetOperation")
  shared_set = op.create
  shared_set.name = name
  shared_set.type_ = client.enums.SharedSetTypeEnum.NEGATIVE_PLACEMENTS
  resource_names = execute_mutation(
      client, "SharedSetService", "mutate_shared_sets",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def add_to_placement_exclusion_list(
    customer_id: str,
    shared_set_resource_name: str,
    placements: list[str] | None = None,
    mobile_app_ids: list[str] | None = None,
    mobile_app_category_ids: list[int] | None = None,
    youtube_channel_ids: list[str] | None = None,
    youtube_video_ids: list[str] | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Adds exclusions to a shared placement exclusion list.

  Automatically batches in chunks of 1000 (API limit).

  Args:
      customer_id: The customer ID (digits only).
      shared_set_resource_name: Resource name of the shared set
          (from create_placement_exclusion_list).
      placements: Website URLs or domains to exclude
          (e.g. "example.com", "example.com/section").
      mobile_app_ids: App IDs to exclude. Format is the store
          prefix plus the store ID, e.g. "1-234567890" for iOS or
          "2-com.example.app" for Android.
      mobile_app_category_ids: App category constant IDs. 69500 is
          the "all apps" category -- the one-line exclusion that
          removes app inventory wholesale.
      youtube_channel_ids: YouTube channel IDs to exclude.
      youtube_video_ids: YouTube video IDs to exclude.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the count of exclusions added.
  """
  if not any((
      placements, mobile_app_ids, mobile_app_category_ids,
      youtube_channel_ids, youtube_video_ids,
  )):
    raise ValueError(
        "At least one of placements, mobile_app_ids, "
        "mobile_app_category_ids, youtube_channel_ids or "
        "youtube_video_ids must be provided."
    )

  client = get_ads_client()
  operations = []

  def _new_criterion():
    op = client.get_type("SharedCriterionOperation")
    op.create.shared_set = shared_set_resource_name
    operations.append(op)
    return op.create

  for url in placements or []:
    _new_criterion().placement.url = url
  for app_id in mobile_app_ids or []:
    _new_criterion().mobile_application.app_id = app_id
  for category_id in mobile_app_category_ids or []:
    cr = _new_criterion()
    cr.mobile_app_category.mobile_app_category_constant = (
        f"mobileAppCategoryConstants/{category_id}"
    )
  for channel_id in youtube_channel_ids or []:
    _new_criterion().youtube_channel.channel_id = channel_id
  for video_id in youtube_video_ids or []:
    _new_criterion().youtube_video.video_id = video_id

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

  return {"exclusions_added": len(all_resource_names)}
