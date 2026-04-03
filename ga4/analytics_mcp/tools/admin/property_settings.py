# Copyright 2025 Google LLC All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tools for managing GA4 property settings and annotations."""

from typing import Any, Dict

from analytics_mcp.coordinator import mcp
from analytics_mcp.tools.utils import (
    construct_property_rn,
    create_admin_api_client,
    create_admin_alpha_api_client,
    proto_to_dict,
)
from google.analytics import admin_v1beta, admin_v1alpha
from google.protobuf import field_mask_pb2


@mcp.tool(title="Update property settings")
async def update_property(
    property_id: int | str,
    display_name: str | None = None,
    time_zone: str | None = None,
    currency_code: str | None = None,
    industry_category: str | None = None,
) -> Dict[str, Any]:
    """Updates a GA4 property's core settings.

    Only provided fields are updated.

    Args:
        property_id: The GA4 property ID (number or "properties/X").
        display_name: Property display name.
        time_zone: IANA time zone (e.g. "America/New_York",
            "Europe/London", "Asia/Hong_Kong",
            "Australia/Sydney"). Affects how dates are
            reported.
        currency_code: ISO 4217 currency code (e.g. "USD",
            "EUR", "GBP", "AUD", "HKD"). Used for revenue
            metrics.
        industry_category: One of: AUTOMOTIVE, BUSINESS_AND_INDUSTRIAL_MARKETS,
            FINANCE, HEALTHCARE, TECHNOLOGY, TRAVEL, OTHER,
            ARTS_AND_ENTERTAINMENT, BEAUTY_AND_FITNESS,
            BOOKS_AND_LITERATURE, FOOD_AND_DRINK, GAMES,
            HOBBIES_AND_LEISURE, HOME_AND_GARDEN,
            INTERNET_AND_TELECOM, LAW_AND_GOVERNMENT,
            NEWS, ONLINE_COMMUNITIES, PEOPLE_AND_SOCIETY,
            PETS_AND_ANIMALS, REAL_ESTATE, REFERENCE,
            SCIENCE, SHOPPING, SPORTS, JOBS_AND_EDUCATION.
    """
    prop = admin_v1beta.Property(
        name=construct_property_rn(property_id),
    )
    update_paths = []

    if display_name is not None:
        prop.display_name = display_name
        update_paths.append("display_name")

    if time_zone is not None:
        prop.time_zone = time_zone
        update_paths.append("time_zone")

    if currency_code is not None:
        prop.currency_code = currency_code
        update_paths.append("currency_code")

    if industry_category is not None:
        prop.industry_category = getattr(
            admin_v1beta.IndustryCategory,
            industry_category,
        )
        update_paths.append("industry_category")

    if not update_paths:
        raise ValueError("At least one field must be provided.")

    request = admin_v1beta.UpdatePropertyRequest(
        property=prop,
        update_mask=field_mask_pb2.FieldMask(paths=update_paths),
    )
    response = await create_admin_api_client().update_property(
        request=request
    )
    return proto_to_dict(response)


@mcp.tool(title="Create annotation")
async def create_annotation(
    property_id: int | str,
    title: str,
    description: str = "",
    annotation_date: str | None = None,
    color: str = "PURPLE",
) -> Dict[str, Any]:
    """Creates a timeline annotation on a GA4 property.

    Annotations are notes on specific dates — useful for marking
    campaign launches, site changes, or incidents.

    Args:
        property_id: The GA4 property ID (number or "properties/X").
        title: Annotation title (e.g. "PMax campaign launched").
        description: Optional longer description.
        annotation_date: Date in "YYYY-MM-DD" format.
            If omitted, uses today's date.
        color: Annotation color. One of: PURPLE, BROWN, BLUE,
            TEAL, GREEN, ORANGE, PINK, RED, YELLOW, CYAN.
            Default: PURPLE.
    """
    annotation = admin_v1alpha.ReportingDataAnnotation(
        title=title,
    )

    if description:
        annotation.description = description

    annotation.color = getattr(
        admin_v1alpha.ReportingDataAnnotation.Color,
        color,
    )

    if annotation_date:
        parts = annotation_date.split("-")
        annotation.annotation_date = admin_v1alpha.ReportingDataAnnotation.AnnotationDate(
            year=int(parts[0]),
            month=int(parts[1]),
            day=int(parts[2]),
        )

    request = admin_v1alpha.CreateReportingDataAnnotationRequest(
        parent=construct_property_rn(property_id),
        reporting_data_annotation=annotation,
    )
    response = await create_admin_alpha_api_client().create_reporting_data_annotation(
        request=request
    )
    return proto_to_dict(response)


@mcp.tool(title="Delete annotation")
async def delete_annotation(
    annotation_name: str,
) -> Dict[str, str]:
    """Deletes a property annotation.

    Args:
        annotation_name: Full resource name of the annotation
            (e.g. "properties/123/reportingDataAnnotations/456").
            Get this from list_property_annotations.
    """
    request = admin_v1alpha.DeleteReportingDataAnnotationRequest(
        name=annotation_name,
    )
    await create_admin_alpha_api_client().delete_reporting_data_annotation(
        request=request
    )
    return {"deleted": annotation_name}
