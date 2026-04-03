# Google Ads MCP — Tools Reference

41 tools. 4 read, 37 write. All tools require `customer_id` (digits only). Write tools optionally accept `login_customer_id` for MCC access.

---

## Key Concepts

- **Micros**: All money values are in micros. $1 = 1,000,000. $30/day = `30000000`.
- **Resource names**: Outputs from create tools (e.g. `customers/123/campaigns/456`). Chain them as inputs to subsequent tools.
- **Immutable ad copy**: RSA/RDA headlines and descriptions cannot be edited after creation. To change copy: `remove_ad` then `create_responsive_search_ad` with new copy.
- **Immutable sitelink URLs**: To change a sitelink URL: `remove_asset_link`, then create a new sitelink + re-link.
- **Assets vs Links**: Assets (sitelinks, callouts, etc.) are created first, then linked to campaigns/ad groups separately.

---

## READ Tools (4)

### execute_gaql
Query any Google Ads data using GAQL (Google Ads Query Language).
```
execute_gaql(query, customer_id, login_customer_id?)
```
Common queries:
```sql
-- All campaigns with budget
SELECT campaign.id, campaign.name, campaign.status, campaign_budget.amount_micros
FROM campaign ORDER BY campaign.name

-- Ad groups in a campaign
SELECT ad_group.id, ad_group.name, ad_group.status, ad_group.cpc_bid_micros
FROM ad_group WHERE campaign.id = {campaign_id}

-- Keywords in an ad group
SELECT ad_group_criterion.resource_name, ad_group_criterion.keyword.text,
       ad_group_criterion.keyword.match_type, ad_group_criterion.status
FROM ad_group_criterion
WHERE ad_group.id = {ad_group_id} AND ad_group_criterion.type = KEYWORD

-- Ads in an ad group
SELECT ad_group_ad.ad.id, ad_group_ad.status,
       ad_group_ad.ad.responsive_search_ad.headlines,
       ad_group_ad.ad.responsive_search_ad.descriptions
FROM ad_group_ad WHERE ad_group.id = {ad_group_id}

-- Campaign assets (extensions)
SELECT campaign_asset.resource_name, campaign_asset.asset,
       campaign_asset.field_type
FROM campaign_asset WHERE campaign.id = {campaign_id}

-- Campaign budget resource name (needed for update_campaign_budget)
SELECT campaign.campaign_budget FROM campaign WHERE campaign.id = {campaign_id}

-- Performance data (last 30 days)
SELECT campaign.name, metrics.impressions, metrics.clicks, metrics.cost_micros,
       metrics.conversions, metrics.cost_per_conversion
FROM campaign WHERE segments.date DURING LAST_30_DAYS
ORDER BY metrics.cost_micros DESC

-- User lists (audiences for targeting)
SELECT user_list.id, user_list.name, user_list.type, user_list.size_for_display
FROM user_list ORDER BY user_list.name
```

### list_accessible_accounts
Returns all customer IDs accessible to the authenticated user.
```
list_accessible_accounts()
```

### get_gaql_doc / get_reporting_view_doc
Returns GAQL grammar reference and reporting view documentation.

---

## CAMPAIGN Tools (7)

### create_campaign_budget
```
create_campaign_budget(customer_id, name, amount_micros, is_shared=False)
```
Returns `resource_name` — pass this to `create_campaign`.

### create_campaign
```
create_campaign(customer_id, name, budget_resource_name,
    channel_type="SEARCH",    # SEARCH | DISPLAY | PERFORMANCE_MAX | VIDEO | SHOPPING
    status="PAUSED",          # PAUSED | ENABLED
    bidding_strategy="MANUAL_CPC",  # MANUAL_CPC | MAXIMIZE_CONVERSIONS | TARGET_CPA | MAXIMIZE_CONVERSION_VALUE | TARGET_ROAS
    target_cpa_micros=None,   # for TARGET_CPA or MAXIMIZE_CONVERSIONS
    target_roas=None,         # for TARGET_ROAS or MAXIMIZE_CONVERSION_VALUE (2.0 = 200%)
    enhanced_cpc=False)       # for MANUAL_CPC only
```
Auto-sets network settings per channel type and EU political advertising compliance.

### update_campaign_status
```
update_campaign_status(customer_id, campaign_id, status)
# status: PAUSED | ENABLED | REMOVED
```

### update_campaign_budget
```
update_campaign_budget(customer_id, budget_id, amount_micros)
```
To find `budget_id`: query `SELECT campaign.campaign_budget FROM campaign WHERE campaign.id = {id}`, extract the numeric ID from the resource name.

### update_campaign_network_settings
```
update_campaign_network_settings(customer_id, campaign_id,
    target_google_search=None,    # True/False
    target_search_network=None,   # True/False (Search Partners)
    target_content_network=None)  # True/False (Display Network)
```
Only provided fields are updated.

### update_campaign_bidding
```
update_campaign_bidding(customer_id, campaign_id, bidding_strategy,
    target_cpa_micros=None, target_roas=None, enhanced_cpc=None)
# bidding_strategy: MANUAL_CPC | MAXIMIZE_CONVERSIONS | TARGET_CPA | MAXIMIZE_CONVERSION_VALUE | TARGET_ROAS
```

### set_campaign_targeting
```
set_campaign_targeting(customer_id, campaign_resource_name,
    geo_target_ids=[2840, 2826],   # 2840=US, 2826=UK, 2124=CA, 2036=AU
    language_ids=[1000])            # 1000=English, 1003=Spanish, 1001=French
```
Adds criteria. Does not remove existing ones.

---

## AD GROUP Tools (4)

### create_ad_group
```
create_ad_group(customer_id, campaign_resource_name, name,
    ad_group_type="SEARCH_STANDARD",  # SEARCH_STANDARD | DISPLAY_STANDARD | SHOPPING_PRODUCT_ADS
    cpc_bid_micros=None,              # omit to use campaign-level bid
    status="ENABLED")
```

### update_ad_group_status
```
update_ad_group_status(customer_id, ad_group_id, status)
# status: ENABLED | PAUSED | REMOVED
```

### update_ad_group_bid
```
update_ad_group_bid(customer_id, ad_group_id, cpc_bid_micros)
# $2.50 = 2500000
```

### set_ad_group_audience
```
set_ad_group_audience(customer_id, ad_group_resource_name, user_list_id,
    exclude=False)  # True to exclude instead of target
```
Query user lists with `execute_gaql` first (see query above).

---

## AD Tools (4)

### create_responsive_search_ad
```
create_responsive_search_ad(customer_id, ad_group_resource_name,
    final_urls=["https://example.com"],
    headlines=[
        {"text": "Headline One", "pinned_to": "HEADLINE_1"},  # pin optional
        {"text": "Headline Two", "pinned_to": null},
        {"text": "Headline Three", "pinned_to": null}
    ],  # 3-15 headlines, max 30 chars each
    descriptions=[
        "Description one, max 90 chars.",
        "Description two, max 90 chars."
    ],  # 2-4 descriptions
    path1="AI",      # max 15 chars, optional
    path2="Tools")   # max 15 chars, optional
```
Pin positions: `HEADLINE_1`, `HEADLINE_2`, `HEADLINE_3`, `DESCRIPTION_1`, `DESCRIPTION_2`.

### create_responsive_display_ad
```
create_responsive_display_ad(customer_id, ad_group_resource_name,
    final_url="https://example.com",
    headlines=["Short Headline"],        # 1-5, max 30 chars
    long_headline="Long headline here",  # exactly 1, max 90 chars
    descriptions=["Description"],        # 1-5, max 90 chars
    business_name="My Brand",            # max 25 chars
    marketing_image_assets=["customers/123/assets/456"],  # landscape 1.91:1
    square_image_assets=["customers/123/assets/789"],      # square 1:1
    logo_image_assets=None)                                # optional 4:1
```
Upload images first with `upload_image_asset`.

### update_ad_status
```
update_ad_status(customer_id, ad_group_id, ad_id, status)
# status: PAUSED | ENABLED
```

### remove_ad
```
remove_ad(customer_id, ad_group_id, ad_id)
```

---

## KEYWORD Tools (7)

### add_keywords
```
add_keywords(customer_id, ad_group_resource_name,
    keywords=[
        {"text": "ai tools", "match_type": "PHRASE"},
        {"text": "best ai platform", "match_type": "EXACT"},
        {"text": "ai software", "match_type": "BROAD"}
    ])
```

### update_keyword_status
```
update_keyword_status(customer_id, criterion_resource_name, status)
# status: ENABLED | PAUSED | REMOVED
# Get criterion_resource_name from execute_gaql query
```

### update_keyword_bid
```
update_keyword_bid(customer_id, criterion_resource_name, cpc_bid_micros)
```

### add_negative_keywords_to_campaign
```
add_negative_keywords_to_campaign(customer_id, campaign_resource_name,
    keywords=["free", "tutorial", "jobs"],
    match_type="BROAD")  # BROAD | PHRASE | EXACT
```

### Shared Negative Keyword Lists (3 tools, used together)
```
# Step 1: Create the list
create_negative_keyword_list(customer_id, name="Brand Negatives")
# Returns resource_name

# Step 2: Populate it (auto-batches in 1000s)
add_to_negative_keyword_list(customer_id, shared_set_resource_name,
    keywords=["competitor1", "competitor2", ...],
    match_type="EXACT")

# Step 3: Attach to campaigns
attach_negative_keyword_list(customer_id, shared_set_id,
    campaign_ids=["23567879479", "23556799572"])
```

---

## ASSET / EXTENSION Tools (8)

All assets follow a two-step pattern: **create asset**, then **link to campaign/ad group**.

### Create Assets
```
create_sitelink_asset(customer_id, link_text, final_url,
    description1="", description2="")
# link_text: max 25 chars. descriptions: max 35 chars.

create_callout_asset(customer_id, callout_text)
# max 25 chars

create_structured_snippet_asset(customer_id, header, values=["A", "B", "C"])
# headers: Amenities, Brands, Courses, Degree programs, Destinations,
#   Featured hotels, Insurance coverage, Models, Neighborhoods,
#   Service catalog, Shows, Styles, Types
# values: max 25 chars each, min 3 values

create_call_asset(customer_id, phone_number, country_code="US")

upload_image_asset(customer_id, asset_name,
    image_url="https://...",        # provide URL (auto-downloaded)
    image_data_base64=None)          # OR base64 string — exactly one
# Landscape: min 600x314, rec 1200x628 (1.91:1)
# Square: min 300x300, rec 1200x1200 (1:1)
# Logo: min 512x128 (4:1)
```

### Link & Remove
```
link_asset_to_campaign(customer_id, campaign_resource_name,
    asset_resource_name, field_type)
# field_type: SITELINK | CALLOUT | STRUCTURED_SNIPPET | CALL | IMAGE | LOGO |
#   MARKETING_IMAGE | SQUARE_MARKETING_IMAGE

link_asset_to_ad_group(customer_id, ad_group_resource_name,
    asset_resource_name, field_type)

remove_asset_link(customer_id, asset_link_resource_name,
    link_level="campaign")  # "campaign" | "ad_group"
```

---

## CONVERSION Tools (3)

### create_conversion_action
```
create_conversion_action(customer_id, name,
    conversion_type="WEBPAGE",       # WEBPAGE | PHONE_CALL | IMPORT | UPLOAD_CLICKS
    category="DEFAULT",              # DEFAULT | PURCHASE | LEAD | SIGNUP | PAGE_VIEW |
                                     # SUBMIT_LEAD_FORM | BOOK_APPOINTMENT | QUALIFIED_LEAD
    counting_type="ONE_PER_CLICK",   # ONE_PER_CLICK (leads) | MANY_PER_CLICK (purchases)
    value_per_conversion=None,       # e.g. 25.0 ($25 per conversion)
    always_use_default_value=True,
    click_through_lookback_window_days=30,
    view_through_lookback_window_days=1,
    primary_for_goal=True)           # False = secondary/observation only
```

### update_conversion_action
```
update_conversion_action(customer_id, conversion_action_id,
    primary_for_goal=None,  # True=primary (bidding), False=secondary
    counting_type=None, category=None, name=None,
    status=None,            # ENABLED | REMOVED | HIDDEN
    value_per_conversion=None, always_use_default_value=None,
    click_through_lookback_window_days=None)
```
Only provided fields are updated. Common use — demote to secondary:
```
update_conversion_action(cid, action_id, primary_for_goal=False)
```

### list_conversion_actions
```
list_conversion_actions(customer_id)
```
Returns all conversion actions with id, name, type, category, status, primary_for_goal, counting_type, lookback_days, default_value.

---

## LABEL Tools (4)

```
create_label(customer_id, name,
    description=None,
    background_color=None)  # hex e.g. "#FF0000"

apply_label_to_campaign(customer_id, campaign_id, label_id)
apply_label_to_ad_group(customer_id, ad_group_id, label_id)
apply_label_to_ad(customer_id, ad_group_id, ad_id, label_id)
```

---

## Common Workflows

### Create a full Search campaign
```
1. create_campaign_budget(cid, "My Budget", 30000000)           → budget_rn
2. create_campaign(cid, "My Campaign", budget_rn)               → campaign_rn
3. set_campaign_targeting(cid, campaign_rn, [2840], [1000])
4. create_ad_group(cid, campaign_rn, "Ad Group 1", cpc_bid_micros=3000000) → ag_rn
5. add_keywords(cid, ag_rn, [{"text": "...", "match_type": "PHRASE"}, ...])
6. create_responsive_search_ad(cid, ag_rn, ["https://..."], headlines, descriptions)
7. add_negative_keywords_to_campaign(cid, campaign_rn, ["free", "jobs"])
8. Create sitelinks/callouts → link_asset_to_campaign
```

### Update ad copy (immutable, so remove + recreate)
```
1. execute_gaql → get ad_group_id and ad_id
2. remove_ad(cid, ad_group_id, ad_id)
3. create_responsive_search_ad(cid, ag_rn, urls, new_headlines, new_descriptions)
```

### Fix a sitelink URL (immutable, so remove link + create new)
```
1. execute_gaql → get campaign_asset.resource_name for the sitelink
2. remove_asset_link(cid, asset_link_resource_name, "campaign")
3. create_sitelink_asset(cid, "New Text", "https://new-url.com", desc1, desc2)
4. link_asset_to_campaign(cid, campaign_rn, new_asset_rn, "SITELINK")
```

### Shared negative keyword list across campaigns
```
1. create_negative_keyword_list(cid, "Irrelevant Terms")        → shared_set_rn
2. add_to_negative_keyword_list(cid, shared_set_rn, [...500 keywords...])
3. attach_negative_keyword_list(cid, shared_set_id, [campaign_id1, campaign_id2])
```
