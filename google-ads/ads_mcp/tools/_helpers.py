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

"""Shared utilities for Google Ads API mutation tools."""

from typing import Any

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException


def set_login_customer_id(
    client: GoogleAdsClient,
    login_customer_id: str | None,
) -> None:
  """Sets the login_customer_id on the client if provided."""
  if login_customer_id:
    client.login_customer_id = login_customer_id


def execute_mutation(
    client: GoogleAdsClient,
    service_name: str,
    mutate_method: str,
    customer_id: str,
    operations: list[Any],
    login_customer_id: str | None = None,
) -> list[str]:
  """Executes a mutation and returns the resource names from results.

  Args:
      client: GoogleAdsClient instance.
      service_name: Name of the service (e.g. "CampaignService").
      mutate_method: Name of the mutate method (e.g. "mutate_campaigns").
      customer_id: The customer ID (digits only).
      operations: List of operation objects.
      login_customer_id: Optional MCC account ID.

  Returns:
      List of resource name strings from the mutation results.

  Raises:
      RuntimeError: If the Google Ads API returns an error.
  """
  set_login_customer_id(client, login_customer_id)
  service = client.get_service(service_name)
  method = getattr(service, mutate_method)
  try:
    response = method(customer_id=customer_id, operations=operations)
    return [r.resource_name for r in response.results]
  except GoogleAdsException as e:
    raise RuntimeError(format_google_ads_error(e)) from e


def format_google_ads_error(ex: GoogleAdsException) -> str:
  """Formats a GoogleAdsException into a readable error message."""
  lines = [f"Google Ads API error (request_id: {ex.request_id}):"]
  for error in ex.failure.errors:
    lines.append(f"  {error.error_code}: {error.message}")
    if error.location:
      for field in error.location.field_path_elements:
        lines.append(f"    Field: {field.field_name}, Index: {field.index}")
  return "\n".join(lines)


def merge_target_restrictions(
    client: GoogleAdsClient,
    customer_id: str,
    resource: str,
    entity_id: str,
    targeting_dimension: str,
    bid_only: bool,
) -> list[Any]:
  """Returns target_restrictions with one dimension changed.

  Writing `targeting_setting.target_restrictions` REPLACES the whole
  repeated field, so flipping one dimension without reading first
  would silently drop the restrictions set on every other dimension.
  This reads the current set, replaces the entry for the requested
  dimension (or appends it), and returns the full list to send back.

  Args:
      client: GoogleAdsClient instance.
      customer_id: The customer ID (digits only).
      resource: Either "campaign" or "ad_group".
      entity_id: The campaign or ad group ID (digits only).
      targeting_dimension: The TargetingDimensionEnum member name.
      bid_only: True for Observation, False for Targeting.

  Returns:
      List of TargetRestriction objects to write back.

  Raises:
      RuntimeError: If the Google Ads API returns an error.
      ValueError: If the entity is not found.
  """
  ads_service = client.get_service("GoogleAdsService")
  query = (
      f"SELECT {resource}.targeting_setting.target_restrictions "
      f"FROM {resource} WHERE {resource}.id = {entity_id} "
      f"PARAMETERS omit_unselected_resource_names=true"
  )
  try:
    existing = None
    for batch in ads_service.search_stream(
        query=query, customer_id=customer_id,
    ):
      for row in batch.results:
        entity = getattr(row, resource)
        existing = list(entity.targeting_setting.target_restrictions)
        break
      if existing is not None:
        break
  except GoogleAdsException as e:
    raise RuntimeError(format_google_ads_error(e)) from e

  if existing is None:
    raise ValueError(
        f"No {resource} found with id {entity_id} in customer "
        f"{customer_id}."
    )

  dimension = getattr(
      client.enums.TargetingDimensionEnum, targeting_dimension,
  )
  merged = [
      r for r in existing if r.targeting_dimension != dimension
  ]
  restriction = client.get_type("TargetRestriction")
  restriction.targeting_dimension = dimension
  restriction.bid_only = bid_only
  merged.append(restriction)
  return merged


def validate_text_length(
    text: str,
    max_len: int,
    field_name: str,
) -> None:
  """Validates that text does not exceed the maximum length.

  Raises:
      ValueError: If text exceeds max_len, with a clear message.
  """
  if len(text) > max_len:
    raise ValueError(
        f"{field_name} exceeds {max_len} chars: "
        f"{len(text)} chars -> \"{text}\""
    )
