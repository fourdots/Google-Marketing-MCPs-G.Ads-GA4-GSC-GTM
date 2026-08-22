# Google Ads MCP — Tools Reference

72 tools. 7 read, 65 write. All tools require `customer_id` (digits only). Write tools optionally accept `login_customer_id` for MCC access.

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

## CAMPAIGN Tools (16)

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

### remove_campaign_targeting
```
remove_campaign_targeting(customer_id, campaign_criterion_resource_name)
```
Find criterion resource names first:
```sql
SELECT campaign_criterion.resource_name,
       campaign_criterion.location.geo_target_constant,
       campaign_criterion.language.language_constant
FROM campaign_criterion WHERE campaign.id = {campaign_id}
```

### update_campaign_budget_assignment
```
update_campaign_budget_assignment(customer_id, campaign_id, budget_resource_name)
```
Reassigns which budget a campaign uses — e.g. detaching from a portfolio budget.

### update_campaign_url_options
```
update_campaign_url_options(customer_id, campaign_id,
    final_url_suffix=None,     # "utm_source=google&utm_medium=cpc"
    custom_parameters=None)    # [{"key": "src", "value": "gads"}]
```

### update_campaign_settings
```
update_campaign_settings(customer_id, campaign_id,
    positive_geo_target_type=None,  # PRESENCE | PRESENCE_OR_INTEREST
    negative_geo_target_type=None,  # PRESENCE | PRESENCE_OR_INTEREST
    ad_rotation=None,               # OPTIMIZE | ROTATE_FOREVER
    start_date=None, end_date=None) # "YYYY-MM-DD"
```
Only provided fields are updated.

### update_campaign_devices
```
update_campaign_devices(customer_id, campaign_id,
    devices)   # {"MOBILE": -100, "DESKTOP": 20, "TABLET": 0}
```
Percentages. -100 excludes the device entirely; 20 means +20% bid.

### update_campaign_ad_schedule
```
update_campaign_ad_schedule(customer_id, campaign_resource_name,
    schedules)  # [{"day": "MONDAY", "start_hour": 9, "end_hour": 17}, ...]
```
Optional per-entry `start_minute` / `end_minute`: ZERO | FIFTEEN | THIRTY | FORTY_FIVE.

### add_campaign_negative_placements
```
add_campaign_negative_placements(customer_id, campaign_resource_name,
    placements=None,              # ["quizfarm.example", "site.example/section"]
    mobile_app_ids=None,          # ["1-234567890", "2-com.example.app"]
    mobile_app_category_ids=None, # [69500] = all apps
    youtube_channel_ids=None, youtube_video_ids=None,
    content_labels=None)          # PARKED_DOMAIN | BELOW_THE_FOLD | JUVENILE |
                                  # PROFANITY | TRAGEDY | VIDEO | SOCIAL_ISSUES ...
```
The negative-keyword tools cover keywords only; this excludes actual placements.
For a set you want on every campaign, use `create_placement_exclusion_list`.

### set_campaign_audience
```
set_campaign_audience(customer_id, campaign_resource_name, user_list_id,
    exclude=False)
```
Campaign-level counterpart to `set_ad_group_audience`. Whether a positive
attachment observes or restricts is decided by the campaign's targeting setting
for AUDIENCE — check it before attaching.

### update_campaign_targeting_setting
```
update_campaign_targeting_setting(customer_id, campaign_id,
    targeting_dimension,  # AUDIENCE | KEYWORD | TOPIC | PLACEMENT | GENDER |
                          # AGE_RANGE | PARENTAL_STATUS | INCOME_RANGE
    bid_only)             # True = Observation, False = Targeting
```
Observation adjusts bids only. Targeting restricts delivery — an audience left
in Targeting mode by mistake leaves the campaign ENABLED but barely serving.
Reads the current restrictions and merges, so other dimensions are preserved.

---

## AD GROUP Tools (6)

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

### update_ad_group_targeting_setting
```
update_ad_group_targeting_setting(customer_id, ad_group_id,
    targeting_dimension,  # AUDIENCE | KEYWORD | TOPIC | PLACEMENT | GENDER |
                          # AGE_RANGE | PARENTAL_STATUS | INCOME_RANGE
    bid_only)             # True = Observation, False = Targeting
```
Ad-group counterpart to `update_campaign_targeting_setting`. Other dimensions
already configured are preserved.

### update_ad_group_optimized_targeting
```
update_ad_group_optimized_targeting(customer_id, ad_group_id, enabled)
```
Display and Demand Gen ad groups expand past your chosen audience by default.
`enabled=False` holds delivery to the audiences you actually picked — the usual
mechanism behind spend landing on inventory you never selected.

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

## KEYWORD Tools (11)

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

### Remove negatives / inspect shared sets
```
remove_negative_keyword_from_campaign(customer_id, campaign_criterion_resource_name)
remove_negative_keyword_from_list(customer_id, shared_criterion_resource_name)
list_shared_sets(customer_id)
```
`list_shared_sets` returns id, name, type, status and member_count for every
shared set — negative keyword AND negative placement lists. Find criterion
resource names to remove with:
```sql
SELECT campaign_criterion.resource_name, campaign_criterion.keyword.text
FROM campaign_criterion
WHERE campaign.id = {campaign_id} AND campaign_criterion.negative = TRUE

SELECT shared_criterion.resource_name, shared_criterion.keyword.text
FROM shared_criterion WHERE shared_set.id = {shared_set_id}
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

## CONVERSION Tools (7)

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

### update_campaign_conversion_goal
```
update_campaign_conversion_goal(customer_id, campaign_id,
    category,   # SIGNUP | PURCHASE | PAGE_VIEW | DOWNLOAD | ADD_TO_CART |
                # BEGIN_CHECKOUT | SUBSCRIBE_PAID | PHONE_CALL_LEAD | IMPORTED_LEAD | DEFAULT
    origin,     # WEBSITE | GOOGLE_HOSTED | APP | CALL_FROM_ADS | STORE | YOUTUBE_HOSTED
    biddable)   # True = this campaign bids on the goal
```
`update_conversion_action(primary_for_goal=...)` is account-wide. This is the
per-campaign override. A goal is keyed by (category, origin), not by conversion
action ID — every action sharing that pair moves together.

### create_conversion_value_rule
```
create_conversion_value_rule(customer_id,
    operation,            # MULTIPLY | ADD | SET
    value,                # 1.5 for MULTIPLY; currency amount for ADD/SET
    user_list_ids=None,   # AUDIENCE-dimension rule
    device_types=None)    # DEVICE-dimension rule (MOBILE|DESKTOP|TABLET)
```
Pass one dimension, not both. A rule does NOTHING until it is in a rule set.

### create_conversion_value_rule_set
```
create_conversion_value_rule_set(customer_id,
    conversion_value_rule_resource_names,  # order matters, first match wins
    dimensions,                            # AUDIENCE | DEVICE | GEO_LOCATION | NO_CONDITION
    campaign_id=None)                      # None = account-wide
```

### update_conversion_value_rule_status
```
update_conversion_value_rule_status(customer_id, conversion_value_rule_id,
    status)   # ENABLED | PAUSED | REMOVED
```

---

## AUDIENCE / USER LIST Tools (5)

### list_user_lists
```
list_user_lists(customer_id)
```
Returns size, match eligibility and the customer-type label per list. Runs two
queries and joins them — `user_list_customer_type` cannot be selected alongside
`user_list` in one GAQL statement.

### set_user_list_customer_type / remove_user_list_customer_type
```
set_user_list_customer_type(customer_id, user_list_id, customer_type_category)
remove_user_list_customer_type(customer_id, user_list_id, customer_type_category)
```
Categories: ALL_CUSTOMERS | PURCHASERS | HIGH_VALUE_CUSTOMERS |
DISENGAGED_CUSTOMERS | QUALIFIED_LEADS | CONVERTED_LEADS | PAID_SUBSCRIBERS |
LOYALTY_SIGN_UPS | CART_ABANDONERS | LOYALTY_TIER_1/2/3_MEMBERS

There is no update operation — remove from the old list, then set on the new one.
These labels also define which lists count as "existing customers" for
acquisition bidding. `CustomerLifecycleGoal.lifecycle_goal_customer_definition_settings`
was removed from the API; this service replaced it.

### create_crm_user_list / update_user_list
```
create_crm_user_list(customer_id, name, description=None,
    membership_life_span=10000,     # 10000 = no expiry (Customer Match only)
    upload_key_type="CONTACT_INFO") # CONTACT_INFO | CRM_ID | MOBILE_ADVERTISING_ID

update_user_list(customer_id, user_list_id, name=None, description=None,
    membership_life_span=None,
    membership_status=None)         # OPEN | CLOSED
```
Creates the container only; members go in via the Data Manager API. Only the
arguments you pass are changed.

---

## CUSTOMER ACQUISITION Tools (3)

### configure_campaign_lifecycle_goal
```
configure_campaign_lifecycle_goal(customer_id, campaign_id,
    optimization_mode,          # TARGET_ALL_EQUALLY (default, no-op)
                                # BID_HIGHER_FOR_NEW_CUSTOMER
                                # TARGET_NEW_CUSTOMER
    value=None, high_lifetime_value=None)
```
Note the SINGULAR "CUSTOMER" in the enum members.

Preconditions (the API rejects the call otherwise, verified live):
1. A user list must carry an existing-customer label, else
   `CUSTOMER_ACQUISITION_MISSING_EXISTING_CUSTOMER_DEFINITION`.
2. `high_lifetime_value` requires a HIGH_VALUE_CUSTOMERS-labelled list, else
   `CUSTOMER_ACQUISITION_MISSING_HIGH_VALUE_CUSTOMER_DEFINITION`.
3. The campaign needs a conversion-value bidding strategy
   (MAXIMIZE_CONVERSION_VALUE / TARGET_ROAS), else `INCOMPATIBLE_BIDDING_STRATEGY`.

### configure_customer_lifecycle_goals
```
configure_customer_lifecycle_goals(customer_id, value, high_lifetime_value=None)
```
Account-level new-customer values. Inert on any campaign still on
TARGET_ALL_EQUALLY.

### get_campaign_lifecycle_goals
```
get_campaign_lifecycle_goals(customer_id)
```
Per-campaign settings with names resolved. GAQL rejects selecting
`campaign_lifecycle_goal` alongside `campaign`
(PROHIBITED_RESOURCE_TYPE_IN_SELECT_CLAUSE), so this issues both queries and
joins. Campaigns with no row are reported as "TARGET_ALL_EQUALLY (default)".

---

## PLACEMENT EXCLUSION Tools (2)

### create_placement_exclusion_list / add_to_placement_exclusion_list
```
create_placement_exclusion_list(customer_id, name)   → shared_set_rn

add_to_placement_exclusion_list(customer_id, shared_set_resource_name,
    placements=None,              # ["quizfarm.example", "site.example/section"]
    mobile_app_ids=None,          # ["1-234567890", "2-com.example.app"]
    mobile_app_category_ids=None, # [69500] = all apps
    youtube_channel_ids=None,
    youtube_video_ids=None)
```
Attach with `attach_negative_keyword_list` — despite the name it links ANY
shared set type to a campaign. Same for `detach_negative_keyword_list`.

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

## RESEARCH Tools (2)

### get_keyword_ideas
```
get_keyword_ideas(customer_id,
    seed_keywords=None,     # ["ai chat", "multi model ai"]
    page_url=None,          # seed from a landing page instead
    language_id=1000,       # 1000=English, 1003=Spanish, 1001=French
    geo_target_ids=None)    # [2840]=US, [2826]=UK
```
Keyword Planner API. Pass seed_keywords, page_url, or both.

### get_change_history
```
get_change_history(customer_id, days_back=7, resource_type=None, limit=50)
```
Account change log — who changed what, when. Useful for "this campaign stopped
serving last Tuesday, what happened". Max 30 days back (API limit).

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

### Exclude junk Display inventory across every campaign
```
1. execute_gaql on detail_placement_view → find the spend
   SELECT detail_placement_view.display_name, detail_placement_view.placement,
          metrics.cost_micros, metrics.clicks
   FROM detail_placement_view
   WHERE campaign.id = {id} AND segments.date DURING LAST_30_DAYS
   ORDER BY metrics.cost_micros DESC
2. create_placement_exclusion_list(cid, "MFA blocklist")        → shared_set_rn
3. add_to_placement_exclusion_list(cid, shared_set_rn,
       placements=[...], mobile_app_category_ids=[69500])
4. attach_negative_keyword_list(cid, shared_set_id, [campaign_ids...])
5. update_ad_group_optimized_targeting(cid, ag_id, enabled=False)
```

### Diagnose a campaign that is enabled but barely serving
```
1. execute_gaql:
   SELECT campaign.id, campaign.name,
          campaign.targeting_setting.target_restrictions
   FROM campaign WHERE campaign.status = 'ENABLED'
2. Any AUDIENCE restriction with bid_only=false is Targeting mode — it is
   restricting delivery, not just adjusting bids.
3. update_campaign_targeting_setting(cid, campaign_id, "AUDIENCE", bid_only=True)
```
Other dimensions already set on the entity are preserved — the tool reads the
current set and merges, because writing target_restrictions replaces the whole
repeated field.

### Turn on customer acquisition bidding (order matters)
```
1. list_user_lists(cid)                                    → find the real lists
2. set_user_list_customer_type(cid, list_id, "PURCHASERS")  → existing-customer definition
   set_user_list_customer_type(cid, list_id2, "HIGH_VALUE_CUSTOMERS")
3. configure_customer_lifecycle_goals(cid, value=..., high_lifetime_value=...)
4. get_campaign_lifecycle_goals(cid)                        → see who is on the default no-op
5. configure_campaign_lifecycle_goal(cid, campaign_id, "BID_HIGHER_FOR_NEW_CUSTOMER")
```
Step 2 before step 5, or the API rejects with MISSING_EXISTING_CUSTOMER_DEFINITION.
