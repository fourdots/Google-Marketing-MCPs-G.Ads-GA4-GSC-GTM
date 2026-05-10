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

"""Canned report presets that mirror the GA4 UI's standard report tabs.

Each preset is a thin wrapper over `run_report` (or `run_realtime_report` for
the realtime preset). Defaults match GA4 UI conventions: 28-day window,
limit 25, sort by primary metric descending. Callers can override the date
range, limit, default order, add a dimension filter, and extend the locked
dimensions/metrics via `extra_dimensions` / `extra_metrics`.

For power use cases the underlying `run_report` tool remains available.
"""
from typing import Any, Dict, List

from analytics_mcp.coordinator import mcp
from analytics_mcp.tools.reporting.core import run_report
from analytics_mcp.tools.reporting.realtime import run_realtime_report


@mcp.tool(
    title="GA4 Traffic Acquisition (sessions by channel/source/medium)"
)
async def get_traffic_acquisition(
    property_id: int | str,
    start_date: str = "28daysAgo",
    end_date: str = "yesterday",
    limit: int = 25,
    dimension_filter: Dict[str, Any] = None,
    order_bys: List[Dict[str, Any]] = None,
    extra_dimensions: List[str] = None,
    extra_metrics: List[str] = None,
) -> Dict[str, Any]:
    """Mirrors the GA4 "Acquisition → Traffic acquisition" report.

    Locked dimensions: sessionDefaultChannelGroup, sessionSource, sessionMedium.
    Locked metrics: sessions, engagedSessions, engagementRate, keyEvents, totalRevenue.
    Default order: sessions desc. Default window: last 28 days.

    Args:
        property_id: GA4 property ID. Number or "properties/<id>".
        start_date: Inclusive start date. Default "28daysAgo".
        end_date: Inclusive end date. Default "yesterday".
        limit: Row limit. Default 25.
        dimension_filter: Optional FilterExpression to scope by dimension
          (passed through to run_report unchanged).
        order_bys: Optional list of OrderBy objects. Defaults to sessions desc.
        extra_dimensions: Optional additional dimensions appended to the locked list.
        extra_metrics: Optional additional metrics appended to the locked list.

    Returns:
        The Data API response, same shape as `run_report`.
    """
    dimensions = ["sessionDefaultChannelGroup", "sessionSource", "sessionMedium"]
    metrics = ["sessions", "engagedSessions", "engagementRate", "keyEvents", "totalRevenue"]
    if extra_dimensions:
        dimensions = dimensions + list(extra_dimensions)
    if extra_metrics:
        metrics = metrics + list(extra_metrics)
    if order_bys is None:
        order_bys = [{"metric": {"metric_name": "sessions"}, "desc": True}]

    return await run_report(
        property_id=property_id,
        date_ranges=[{"start_date": start_date, "end_date": end_date}],
        dimensions=dimensions,
        metrics=metrics,
        dimension_filter=dimension_filter,
        order_bys=order_bys,
        limit=limit,
    )


@mcp.tool(
    title="GA4 User Acquisition (new users by first-touch channel)"
)
async def get_user_acquisition(
    property_id: int | str,
    start_date: str = "28daysAgo",
    end_date: str = "yesterday",
    limit: int = 25,
    dimension_filter: Dict[str, Any] = None,
    order_bys: List[Dict[str, Any]] = None,
    extra_dimensions: List[str] = None,
    extra_metrics: List[str] = None,
) -> Dict[str, Any]:
    """Mirrors the GA4 "Acquisition → User acquisition" report.

    Locked dimensions: firstUserDefaultChannelGroup, firstUserSource, firstUserMedium.
    Locked metrics: newUsers, totalUsers, engagedSessions, keyEvents, totalRevenue.
    Default order: newUsers desc. Default window: last 28 days.
    """
    dimensions = ["firstUserDefaultChannelGroup", "firstUserSource", "firstUserMedium"]
    metrics = ["newUsers", "totalUsers", "engagedSessions", "keyEvents", "totalRevenue"]
    if extra_dimensions:
        dimensions = dimensions + list(extra_dimensions)
    if extra_metrics:
        metrics = metrics + list(extra_metrics)
    if order_bys is None:
        order_bys = [{"metric": {"metric_name": "newUsers"}, "desc": True}]

    return await run_report(
        property_id=property_id,
        date_ranges=[{"start_date": start_date, "end_date": end_date}],
        dimensions=dimensions,
        metrics=metrics,
        dimension_filter=dimension_filter,
        order_bys=order_bys,
        limit=limit,
    )


@mcp.tool(
    title="GA4 Pages and Screens (page views by path/title)"
)
async def get_pages_and_screens(
    property_id: int | str,
    start_date: str = "28daysAgo",
    end_date: str = "yesterday",
    limit: int = 25,
    dimension_filter: Dict[str, Any] = None,
    order_bys: List[Dict[str, Any]] = None,
    extra_dimensions: List[str] = None,
    extra_metrics: List[str] = None,
) -> Dict[str, Any]:
    """Mirrors the GA4 "Engagement → Pages and screens" report.

    Locked dimensions: pagePath, pageTitle.
    Locked metrics: screenPageViews, activeUsers, userEngagementDuration, engagementRate.
    Default order: screenPageViews desc. Default window: last 28 days.
    """
    dimensions = ["pagePath", "pageTitle"]
    metrics = ["screenPageViews", "activeUsers", "userEngagementDuration", "engagementRate"]
    if extra_dimensions:
        dimensions = dimensions + list(extra_dimensions)
    if extra_metrics:
        metrics = metrics + list(extra_metrics)
    if order_bys is None:
        order_bys = [{"metric": {"metric_name": "screenPageViews"}, "desc": True}]

    return await run_report(
        property_id=property_id,
        date_ranges=[{"start_date": start_date, "end_date": end_date}],
        dimensions=dimensions,
        metrics=metrics,
        dimension_filter=dimension_filter,
        order_bys=order_bys,
        limit=limit,
    )


@mcp.tool(
    title="GA4 Landing Page report (sessions by landing page)"
)
async def get_landing_page_report(
    property_id: int | str,
    start_date: str = "28daysAgo",
    end_date: str = "yesterday",
    limit: int = 25,
    dimension_filter: Dict[str, Any] = None,
    order_bys: List[Dict[str, Any]] = None,
    extra_dimensions: List[str] = None,
    extra_metrics: List[str] = None,
) -> Dict[str, Any]:
    """Mirrors the GA4 "Engagement → Landing page" report.

    Locked dimensions: landingPagePlusQueryString.
    Locked metrics: sessions, totalUsers, engagementRate, averageSessionDuration, keyEvents.
    Default order: sessions desc. Default window: last 28 days.
    """
    dimensions = ["landingPagePlusQueryString"]
    metrics = ["sessions", "totalUsers", "engagementRate", "averageSessionDuration", "keyEvents"]
    if extra_dimensions:
        dimensions = dimensions + list(extra_dimensions)
    if extra_metrics:
        metrics = metrics + list(extra_metrics)
    if order_bys is None:
        order_bys = [{"metric": {"metric_name": "sessions"}, "desc": True}]

    return await run_report(
        property_id=property_id,
        date_ranges=[{"start_date": start_date, "end_date": end_date}],
        dimensions=dimensions,
        metrics=metrics,
        dimension_filter=dimension_filter,
        order_bys=order_bys,
        limit=limit,
    )


@mcp.tool(
    title="GA4 Events report (event counts by name)"
)
async def get_events_report(
    property_id: int | str,
    start_date: str = "28daysAgo",
    end_date: str = "yesterday",
    limit: int = 25,
    dimension_filter: Dict[str, Any] = None,
    order_bys: List[Dict[str, Any]] = None,
    extra_dimensions: List[str] = None,
    extra_metrics: List[str] = None,
) -> Dict[str, Any]:
    """Mirrors the GA4 "Engagement → Events" report.

    Locked dimensions: eventName.
    Locked metrics: eventCount, totalUsers, eventCountPerUser, eventValue.
    Default order: eventCount desc. Default window: last 28 days.
    """
    dimensions = ["eventName"]
    metrics = ["eventCount", "totalUsers", "eventCountPerUser", "eventValue"]
    if extra_dimensions:
        dimensions = dimensions + list(extra_dimensions)
    if extra_metrics:
        metrics = metrics + list(extra_metrics)
    if order_bys is None:
        order_bys = [{"metric": {"metric_name": "eventCount"}, "desc": True}]

    return await run_report(
        property_id=property_id,
        date_ranges=[{"start_date": start_date, "end_date": end_date}],
        dimensions=dimensions,
        metrics=metrics,
        dimension_filter=dimension_filter,
        order_bys=order_bys,
        limit=limit,
    )


@mcp.tool(
    title="GA4 Key Events report (key events by event name)"
)
async def get_key_events_report(
    property_id: int | str,
    start_date: str = "28daysAgo",
    end_date: str = "yesterday",
    limit: int = 25,
    dimension_filter: Dict[str, Any] = None,
    order_bys: List[Dict[str, Any]] = None,
    extra_dimensions: List[str] = None,
    extra_metrics: List[str] = None,
) -> Dict[str, Any]:
    """Mirrors the GA4 "Engagement → Key events" report (formerly Conversions).

    Locked dimensions: eventName.
    Locked metrics: keyEvents, totalRevenue, sessionConversionRate.
    Default order: keyEvents desc. Default window: last 28 days.
    """
    dimensions = ["eventName"]
    metrics = ["keyEvents", "totalRevenue", "sessionConversionRate"]
    if extra_dimensions:
        dimensions = dimensions + list(extra_dimensions)
    if extra_metrics:
        metrics = metrics + list(extra_metrics)
    if order_bys is None:
        order_bys = [{"metric": {"metric_name": "keyEvents"}, "desc": True}]

    return await run_report(
        property_id=property_id,
        date_ranges=[{"start_date": start_date, "end_date": end_date}],
        dimensions=dimensions,
        metrics=metrics,
        dimension_filter=dimension_filter,
        order_bys=order_bys,
        limit=limit,
    )


@mcp.tool(
    title="GA4 User Demographics (active users by country/city/language)"
)
async def get_user_demographics(
    property_id: int | str,
    start_date: str = "28daysAgo",
    end_date: str = "yesterday",
    limit: int = 25,
    dimension_filter: Dict[str, Any] = None,
    order_bys: List[Dict[str, Any]] = None,
    extra_dimensions: List[str] = None,
    extra_metrics: List[str] = None,
) -> Dict[str, Any]:
    """Mirrors the GA4 "User → Demographic details" report.

    Locked dimensions: country, city, language.
    Locked metrics: activeUsers, newUsers, engagementRate, keyEvents.
    Default order: activeUsers desc. Default window: last 28 days.
    """
    dimensions = ["country", "city", "language"]
    metrics = ["activeUsers", "newUsers", "engagementRate", "keyEvents"]
    if extra_dimensions:
        dimensions = dimensions + list(extra_dimensions)
    if extra_metrics:
        metrics = metrics + list(extra_metrics)
    if order_bys is None:
        order_bys = [{"metric": {"metric_name": "activeUsers"}, "desc": True}]

    return await run_report(
        property_id=property_id,
        date_ranges=[{"start_date": start_date, "end_date": end_date}],
        dimensions=dimensions,
        metrics=metrics,
        dimension_filter=dimension_filter,
        order_bys=order_bys,
        limit=limit,
    )


@mcp.tool(
    title="GA4 Tech Details (active users by device/browser/OS)"
)
async def get_tech_details(
    property_id: int | str,
    start_date: str = "28daysAgo",
    end_date: str = "yesterday",
    limit: int = 25,
    dimension_filter: Dict[str, Any] = None,
    order_bys: List[Dict[str, Any]] = None,
    extra_dimensions: List[str] = None,
    extra_metrics: List[str] = None,
) -> Dict[str, Any]:
    """Mirrors the GA4 "User → Tech details" report.

    Locked dimensions: deviceCategory, browser, operatingSystem.
    Locked metrics: activeUsers, sessions, engagementRate, keyEvents.
    Default order: activeUsers desc. Default window: last 28 days.
    """
    dimensions = ["deviceCategory", "browser", "operatingSystem"]
    metrics = ["activeUsers", "sessions", "engagementRate", "keyEvents"]
    if extra_dimensions:
        dimensions = dimensions + list(extra_dimensions)
    if extra_metrics:
        metrics = metrics + list(extra_metrics)
    if order_bys is None:
        order_bys = [{"metric": {"metric_name": "activeUsers"}, "desc": True}]

    return await run_report(
        property_id=property_id,
        date_ranges=[{"start_date": start_date, "end_date": end_date}],
        dimensions=dimensions,
        metrics=metrics,
        dimension_filter=dimension_filter,
        order_bys=order_bys,
        limit=limit,
    )


@mcp.tool(
    title="GA4 Ecommerce Purchases (revenue by item)"
)
async def get_ecommerce_purchases(
    property_id: int | str,
    start_date: str = "28daysAgo",
    end_date: str = "yesterday",
    limit: int = 25,
    dimension_filter: Dict[str, Any] = None,
    order_bys: List[Dict[str, Any]] = None,
    extra_dimensions: List[str] = None,
    extra_metrics: List[str] = None,
) -> Dict[str, Any]:
    """Mirrors the GA4 "Monetize → Ecommerce purchases" report.

    Locked dimensions: itemName, itemBrand, itemCategory.
    Locked metrics: itemsPurchased, itemRevenue, itemsViewedInPromotion.
    Default order: itemRevenue desc. Default window: last 28 days.

    Returns empty rows (without error) on properties without ecommerce tracking.
    """
    dimensions = ["itemName", "itemBrand", "itemCategory"]
    metrics = ["itemsPurchased", "itemRevenue", "itemsViewedInPromotion"]
    if extra_dimensions:
        dimensions = dimensions + list(extra_dimensions)
    if extra_metrics:
        metrics = metrics + list(extra_metrics)
    if order_bys is None:
        order_bys = [{"metric": {"metric_name": "itemRevenue"}, "desc": True}]

    return await run_report(
        property_id=property_id,
        date_ranges=[{"start_date": start_date, "end_date": end_date}],
        dimensions=dimensions,
        metrics=metrics,
        dimension_filter=dimension_filter,
        order_bys=order_bys,
        limit=limit,
    )


@mcp.tool(
    title="GA4 Realtime Overview (active users in the last 30 minutes)"
)
async def get_realtime_overview(
    property_id: int | str,
    limit: int = 25,
    dimension_filter: Dict[str, Any] = None,
    order_bys: List[Dict[str, Any]] = None,
    extra_dimensions: List[str] = None,
    extra_metrics: List[str] = None,
) -> Dict[str, Any]:
    """Mirrors the GA4 "Realtime" overview report.

    Locked dimensions: unifiedScreenName, country.
    Locked metrics: activeUsers, screenPageViews, eventCount.
    Default order: activeUsers desc.

    Realtime reports cover the last 30 minutes and do not accept a date range.
    Custom metrics are not supported by the realtime endpoint.
    """
    dimensions = ["unifiedScreenName", "country"]
    metrics = ["activeUsers", "screenPageViews", "eventCount"]
    if extra_dimensions:
        dimensions = dimensions + list(extra_dimensions)
    if extra_metrics:
        metrics = metrics + list(extra_metrics)
    if order_bys is None:
        order_bys = [{"metric": {"metric_name": "activeUsers"}, "desc": True}]

    return await run_realtime_report(
        property_id=property_id,
        dimensions=dimensions,
        metrics=metrics,
        dimension_filter=dimension_filter,
        order_bys=order_bys,
        limit=limit,
    )
