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

"""User list and audience management tools for the Google Ads API MCP."""

from typing import Any

from ads_mcp.coordinator import mcp_server as mcp
from ads_mcp.tools.api import get_ads_client
from ads_mcp.tools._helpers import (
    execute_mutation,
    format_google_ads_error,
    set_login_customer_id,
)

from google.ads.googleads.errors import GoogleAdsException


# Categories accepted by UserListCustomerType.customer_type_category.
CUSTOMER_TYPE_CATEGORIES = (
    "ALL_CUSTOMERS",
    "PURCHASERS",
    "HIGH_VALUE_CUSTOMERS",
    "DISENGAGED_CUSTOMERS",
    "QUALIFIED_LEADS",
    "CONVERTED_LEADS",
    "PAID_SUBSCRIBERS",
    "LOYALTY_SIGN_UPS",
    "CART_ABANDONERS",
    "LOYALTY_TIER_1_MEMBERS",
    "LOYALTY_TIER_2_MEMBERS",
    "LOYALTY_TIER_3_MEMBERS",
)


@mcp.tool()
def set_user_list_customer_type(
    customer_id: str,
    user_list_id: str,
    customer_type_category: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Labels a user list with a customer type category.

  This is what tells Google which lists represent purchasers, paid
  subscribers, high-value customers and so on. It also defines which
  lists count as "existing customers" for customer acquisition
  bidding -- `CustomerLifecycleGoal` no longer carries a separate
  `lifecycle_goal_customer_definition_settings` field, so this single
  service covers both jobs.

  There is no update operation. To move a category to a different
  list, call `remove_user_list_customer_type` on the old list first,
  then call this. Applying the same category to a second list without
  removing it from the first will be rejected.

  To see the labels already in place:
    SELECT user_list_customer_type.user_list,
           user_list_customer_type.customer_type_category
    FROM user_list_customer_type

  That resource cannot be joined to `user_list` in one query, so use
  `list_user_lists` to resolve names.

  Args:
      customer_id: The customer ID (digits only).
      user_list_id: The user list ID (digits only).
      customer_type_category: One of: ALL_CUSTOMERS, PURCHASERS,
          HIGH_VALUE_CUSTOMERS, DISENGAGED_CUSTOMERS,
          QUALIFIED_LEADS, CONVERTED_LEADS, PAID_SUBSCRIBERS,
          LOYALTY_SIGN_UPS, CART_ABANDONERS, LOYALTY_TIER_1_MEMBERS,
          LOYALTY_TIER_2_MEMBERS, LOYALTY_TIER_3_MEMBERS.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created label's resource_name.
  """
  if customer_type_category not in CUSTOMER_TYPE_CATEGORIES:
    raise ValueError(
        f"customer_type_category must be one of "
        f"{', '.join(CUSTOMER_TYPE_CATEGORIES)}. "
        f"Got: {customer_type_category}"
    )

  client = get_ads_client()
  op = client.get_type("UserListCustomerTypeOperation")
  ulct = op.create
  ulct.user_list = (
      client.get_service("UserListService")
      .user_list_path(customer_id, user_list_id)
  )
  ulct.customer_type_category = getattr(
      client.enums.UserListCustomerTypeCategoryEnum,
      customer_type_category,
  )
  resource_names = execute_mutation(
      client, "UserListCustomerTypeService",
      "mutate_user_list_customer_types",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def remove_user_list_customer_type(
    customer_id: str,
    user_list_id: str,
    customer_type_category: str,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Removes a customer type label from a user list.

  Use this before re-pointing a category at a different list, since
  the service has no update operation.

  Args:
      customer_id: The customer ID (digits only).
      user_list_id: The user list ID (digits only).
      customer_type_category: The category to remove. Same values as
          `set_user_list_customer_type`.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the removed label's resource_name.
  """
  if customer_type_category not in CUSTOMER_TYPE_CATEGORIES:
    raise ValueError(
        f"customer_type_category must be one of "
        f"{', '.join(CUSTOMER_TYPE_CATEGORIES)}. "
        f"Got: {customer_type_category}"
    )

  client = get_ads_client()
  op = client.get_type("UserListCustomerTypeOperation")
  op.remove = (
      client.get_service("UserListCustomerTypeService")
      .user_list_customer_type_path(
          customer_id, user_list_id, customer_type_category,
      )
  )
  resource_names = execute_mutation(
      client, "UserListCustomerTypeService",
      "mutate_user_list_customer_types",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def list_user_lists(
    customer_id: str,
    login_customer_id: str | None = None,
) -> list[dict[str, Any]]:
  """Lists user lists with their sizes and match rates.

  Includes the customer type label attached to each list, resolved
  with a second query -- `user_list_customer_type` cannot be selected
  alongside `user_list` in a single GAQL statement.

  Args:
      customer_id: The customer ID (digits only).
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      List of dicts with user list details and `customer_type`
      (None when the list carries no label).
  """
  client = get_ads_client()
  set_login_customer_id(client, login_customer_id)
  ads_service = client.get_service("GoogleAdsService")

  lists_query = """
      SELECT user_list.id, user_list.name, user_list.type,
             user_list.membership_status, user_list.membership_life_span,
             user_list.size_for_display, user_list.size_for_search,
             user_list.eligible_for_display, user_list.eligible_for_search
      FROM user_list
      ORDER BY user_list.name
  """
  labels_query = """
      SELECT user_list_customer_type.user_list,
             user_list_customer_type.customer_type_category
      FROM user_list_customer_type
  """
  try:
    labels: dict[str, str] = {}
    for batch in ads_service.search_stream(
        query=labels_query, customer_id=customer_id,
    ):
      for row in batch.results:
        ulct = row.user_list_customer_type
        labels[ulct.user_list] = ulct.customer_type_category.name

    output = []
    for batch in ads_service.search_stream(
        query=lists_query, customer_id=customer_id,
    ):
      for row in batch.results:
        ul = row.user_list
        output.append({
            "id": ul.id,
            "name": ul.name,
            "type": ul.type_.name,
            "membership_status": ul.membership_status.name,
            "membership_life_span": ul.membership_life_span,
            "size_for_display": ul.size_for_display,
            "size_for_search": ul.size_for_search,
            "eligible_for_display": ul.eligible_for_display,
            "eligible_for_search": ul.eligible_for_search,
            "customer_type": labels.get(ul.resource_name),
            "resource_name": ul.resource_name,
        })
    return output
  except GoogleAdsException as e:
    raise RuntimeError(format_google_ads_error(e)) from e


@mcp.tool()
def create_crm_user_list(
    customer_id: str,
    name: str,
    description: str | None = None,
    membership_life_span: int = 10000,
    upload_key_type: str = "CONTACT_INFO",
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Creates an empty Customer Match (CRM-based) user list.

  Creates the container only. Members are uploaded separately via the
  Data Manager API or `OfflineUserDataJobService`.

  Args:
      customer_id: The customer ID (digits only).
      name: List name. Must be unique within the account.
      description: Optional description.
      membership_life_span: Days a member stays on the list.
          Max 540 for most list types; pass 10000 for no expiry
          (Customer Match only). Default: 10000.
      upload_key_type: How members are keyed. One of: CONTACT_INFO,
          CRM_ID, MOBILE_ADVERTISING_ID. Default: CONTACT_INFO.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the created list's resource_name.
  """
  client = get_ads_client()
  op = client.get_type("UserListOperation")
  ul = op.create
  ul.name = name
  if description:
    ul.description = description
  ul.membership_life_span = membership_life_span
  ul.membership_status = (
      client.enums.UserListMembershipStatusEnum.OPEN
  )
  ul.crm_based_user_list.upload_key_type = getattr(
      client.enums.CustomerMatchUploadKeyTypeEnum, upload_key_type,
  )
  resource_names = execute_mutation(
      client, "UserListService", "mutate_user_lists",
      customer_id, [op], login_customer_id,
  )
  return {"resource_name": resource_names[0]}


@mcp.tool()
def update_user_list(
    customer_id: str,
    user_list_id: str,
    name: str | None = None,
    description: str | None = None,
    membership_life_span: int | None = None,
    membership_status: str | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
  """Updates a user list's name, description, lifespan or status.

  Set `membership_status` to CLOSED to stop a stale list from
  accruing members while keeping it (and its history) in the account.
  OPEN reopens it.

  Only the arguments you pass are changed.

  Args:
      customer_id: The customer ID (digits only).
      user_list_id: The user list ID (digits only).
      name: New list name.
      description: New description.
      membership_life_span: New membership duration in days.
          10000 means no expiry (Customer Match lists only).
      membership_status: One of: OPEN, CLOSED.
      login_customer_id: Optional MCC account ID (digits only).

  Returns:
      Dict with the updated list's resource_name and fields changed.
  """
  if all(
      v is None for v in
      (name, description, membership_life_span, membership_status)
  ):
    raise ValueError(
        "At least one of name, description, membership_life_span "
        "or membership_status must be provided."
    )

  client = get_ads_client()
  service = client.get_service("UserListService")
  op = client.get_type("UserListOperation")
  ul = op.update
  ul.resource_name = service.user_list_path(customer_id, user_list_id)

  if name is not None:
    ul.name = name
    op.update_mask.paths.append("name")
  if description is not None:
    ul.description = description
    op.update_mask.paths.append("description")
  if membership_life_span is not None:
    ul.membership_life_span = membership_life_span
    op.update_mask.paths.append("membership_life_span")
  if membership_status is not None:
    ul.membership_status = getattr(
        client.enums.UserListMembershipStatusEnum, membership_status,
    )
    op.update_mask.paths.append("membership_status")

  resource_names = execute_mutation(
      client, "UserListService", "mutate_user_lists",
      customer_id, [op], login_customer_id,
  )
  return {
      "resource_name": resource_names[0],
      "fields_updated": list(op.update_mask.paths),
  }
