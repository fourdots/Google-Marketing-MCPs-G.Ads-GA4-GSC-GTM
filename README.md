# Google Marketing MCPs — Complete Toolkit

**165 tools across 4 MCP servers. One Google Cloud project. One OAuth setup. Full programmatic control over Google Ads, GA4, Search Console, and Tag Manager.**

No more clicking through UIs. No more writing one-off scripts. Tell your AI what you want done, and it does it.

```
"Pause campaign X"                          → Google Ads MCP
"Mark purchase as a key event"              → GA4 MCP
"Request indexing for this page"            → GSC MCP
"Create a custom event trigger"             → GTM MCP
```

---

## What's Inside

| MCP | Tools | What you control |
|-----|-------|-----------------|
| **[Google Ads](#google-ads-mcp)** | 72 | Campaigns, ad groups, ads, keywords, budgets, bidding, extensions, conversion actions, labels |
| **[GA4](#ga4-mcp)** | 44 | Reports, key events (conversions), audiences, custom dimensions/metrics, event rules, data streams, enhanced measurement, Google Ads links, property settings |
| **[Search Console](#search-console-mcp)** | 21 | Search analytics, URL inspection, indexing requests, PageSpeed testing, sitemap management |
| **[Tag Manager](#tag-manager-mcp)** | 28 | Tags, triggers, variables, built-in variables, workspaces, versions, publishing — web and server-side containers |
| **Total** | **165** | |

---

## Setup: One Google Cloud Project, All Four MCPs

The entire setup takes 15-30 minutes. You create one Google Cloud project, enable four APIs, create one OAuth credential, and all four MCPs share it. The only exception is Google Ads, which also needs a developer token from an MCC account.

### Step 1: Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click **New Project** (top bar)
3. Name it something like "Marketing MCPs"
4. Note the **Project ID** — you'll need it for GTM

### Step 2: Enable the APIs

Go to **APIs & Services → Library** and enable these four:

| API to enable | Search for | Used by |
|---------------|-----------|---------|
| **Google Ads API** | "Google Ads API" | Google Ads MCP |
| **Google Analytics Admin API** | "Google Analytics Admin API" | GA4 MCP |
| **Google Analytics Data API** | "Google Analytics Data API" | GA4 MCP |
| **Google Search Console API** | "Google Search Console API" | GSC MCP |
| **Web Search Indexing API** | "Web Search Indexing API" | GSC MCP (indexing requests) |
| **Tag Manager API** | "Tag Manager API" | GTM MCP |
| **PageSpeed Insights API** | "PageSpeed Insights API" | GSC MCP (page speed testing) |

Just search for each name, click it, click **Enable**. Takes 2 minutes.

### Step 3: Create OAuth Credentials

1. Go to **APIs & Services → Credentials**
2. Click **Create Credentials → OAuth client ID**
3. If prompted to configure consent screen:
   - Choose **External** (works for personal use)
   - App name: "Marketing MCPs" (anything works)
   - Add your email as a test user
   - Save and go back to create credentials
4. Application type: **Desktop app**
5. Name: "Marketing MCPs Desktop"
6. Click **Create**
7. **Download the JSON file** — this is your `client_secrets.json`

This one file works for GSC and GTM. GA4 uses the same credentials but through Application Default Credentials (ADC). Google Ads uses a YAML file.

### Step 4: Set Up Each MCP

#### Google Search Console

```bash
# Clone and install
cd your-projects/
git clone <this-repo> google-marketing-mcps
cd google-marketing-mcps/gsc

# Copy your OAuth credentials
cp /path/to/client_secrets.json .

# Install dependencies
pip install -r requirements.txt

# First run will open browser for OAuth consent
# Authorizes both Search Console + Indexing API scopes
```

**MCP config** (`.mcp.json` or `claude_desktop_config.json`):
```json
{
  "gsc": {
    "command": "python3",
    "args": ["path/to/gsc/gsc_server.py"],
    "env": {
      "GSC_OAUTH_CLIENT_SECRETS_FILE": "path/to/gsc/client_secrets.json"
    }
  }
}
```

#### GA4 (Google Analytics)

GA4 uses **Application Default Credentials** instead of the JSON file directly.

```bash
cd google-marketing-mcps/ga4

# Install dependencies
uv sync  # or: pip install -e .

# Generate ADC using your OAuth client
python reauth_edit_scope.py
# This opens browser → authorize → saves credentials to
# ~/.config/gcloud/application_default_credentials.json
```

> **Why not `gcloud auth`?** The `gcloud` CLI has SSL cert issues on some machines. The `reauth_edit_scope.py` script does the same thing without gcloud.

**MCP config:**
```json
{
  "ga4": {
    "command": "path/to/ga4/.venv/bin/python3",
    "args": ["-m", "analytics_mcp.server"]
  }
}
```

No env vars needed — it reads ADC automatically.

#### Google Ads

Google Ads requires one extra credential: a **developer token** from a Manager (MCC) account.

```bash
cd google-marketing-mcps/google-ads

# Install dependencies
uv sync

# Create your credentials file
cp google-ads.yaml.example google-ads.yaml
# Fill in your values (see below)
```

**Getting the developer token** (the hard part):

1. You need a **Google Ads Manager Account (MCC)**
   - If you don't have one: [Create MCC](https://ads.google.com/home/tools/manager-accounts/)
   - Link your Google Ads account(s) to it
2. Sign into the MCC at [ads.google.com](https://ads.google.com)
3. Go to **Admin → API Center** (or [ads.google.com/aw/apicenter](https://ads.google.com/aw/apicenter))
4. Copy your **Developer Token**
   
> **The #1 gotcha:** If you sign in with a regular (non-MCC) account, the API Center doesn't show the developer token option at all. No error, no hint — it just doesn't appear. You must be signed into the MCC.

> **Token levels:** Test tokens work fine for single-account use. Default quota is 200 requests/day. Apply for Basic access only if you need more.

**Generating the refresh token:**

```bash
python -c "
from google_auth_oauthlib.flow import InstalledAppFlow
flow = InstalledAppFlow.from_client_config(
    {'installed': {
        'client_id': 'YOUR_CLIENT_ID',
        'client_secret': 'YOUR_CLIENT_SECRET',
        'auth_uri': 'https://accounts.google.com/o/oauth2/auth',
        'token_uri': 'https://oauth2.googleapis.com/token',
    }},
    scopes=['https://www.googleapis.com/auth/adwords']
)
flow.run_local_server(port=8080)
print(f'Refresh token: {flow.credentials.refresh_token}')
"
```

**Fill in `google-ads.yaml`:**
```yaml
client_id: YOUR_CLIENT_ID.apps.googleusercontent.com
client_secret: YOUR_CLIENT_SECRET
refresh_token: YOUR_REFRESH_TOKEN
developer_token: YOUR_DEVELOPER_TOKEN
login_customer_id: "YOUR_MCC_CUSTOMER_ID"
use_proto_plus: True
```

**MCP config:**
```json
{
  "google_ads": {
    "command": "path/to/google-ads/.venv/bin/python3",
    "args": ["-m", "ads_mcp.stdio"],
    "env": {
      "GOOGLE_ADS_CREDENTIALS": "path/to/google-ads/google-ads.yaml"
    }
  }
}
```

#### Google Tag Manager

```bash
# Install the gtm-mcp package
pip install gtm-mcp

# First run triggers browser OAuth consent
# Tokens saved to ~/.gtm-mcp/token.json
```

**MCP config:**
```json
{
  "gtm": {
    "command": "gtm-mcp",
    "args": [],
    "env": {
      "GTM_CLIENT_ID": "YOUR_CLIENT_ID.apps.googleusercontent.com",
      "GTM_CLIENT_SECRET": "YOUR_CLIENT_SECRET",
      "GTM_PROJECT_ID": "YOUR_PROJECT_ID"
    }
  }
}
```

The Client ID and Client Secret are the same ones from Step 3. The Project ID is your Google Cloud project ID (visible in the Cloud Console top bar).

### Step 5: Verify

Once all four MCPs are running, test each one:

| MCP | Test command | What you should see |
|-----|-------------|-------------------|
| GSC | "List my Search Console properties" | Your verified domains |
| GA4 | "List my GA4 accounts and properties" | Your GA4 properties |
| Google Ads | "List my Google Ads accounts" | Your customer IDs |
| GTM | "List my GTM accounts" | Your GTM accounts |

If any fail, it's almost always an auth issue. Check:
- API enabled in Google Cloud Console?
- OAuth consent screen configured?
- Credentials file in the right place?
- For Google Ads: developer token from MCC, not regular account?

---

## Credential Files Summary

| File | Where it goes | What it is | Shared? |
|------|--------------|-----------|---------|
| `client_secrets.json` | GSC dir, GA4 reauth | OAuth Desktop Client from Google Cloud | Same file for GSC + GA4 + GTM |
| `token.json` | GSC dir | Cached OAuth token (auto-generated on first run) | GSC only |
| `~/.config/gcloud/application_default_credentials.json` | Home dir | ADC for GA4 (auto-generated by reauth script) | GA4 only |
| `google-ads.yaml` | Google Ads dir | Ads API credentials + developer token | Google Ads only |
| `~/.gtm-mcp/token.json` | Home dir | GTM OAuth token (auto-generated) | GTM only |

**Never commit any of these files.** They're all in `.gitignore`.

---

## Google Ads MCP

72 tools (7 read, 65 write) for full campaign management — see [TOOLS_REFERENCE.md](google-ads/TOOLS_REFERENCE.md) for the current, complete list; the collapsed list below reflects the earlier 53-tool build. Fork of [Google's official MCP](https://github.com/google-marketing-solutions/google_ads_mcp) (originally 4 read-only tools).

<details>
<summary><strong>All 53 tools</strong></summary>

### Read (4)
- `execute_gaql` — Run any GAQL query
- `list_accessible_accounts` — List all account IDs
- `get_gaql_doc` / `get_reporting_view_doc` — API documentation

### Campaigns (14)
- `create_campaign_budget` — Create daily/shared budgets
- `create_campaign` — Full campaign creation (Search, Display, PMax, Video, Shopping)
- `update_campaign_status` — Pause / Enable / Remove
- `update_campaign_budget` — Change daily spend
- `update_campaign_budget_assignment` — Reassign budget (detach from portfolio)
- `update_campaign_bidding` — Switch strategy (Manual CPC, Maximize Clicks/Conversions, Target CPA/ROAS)
- `update_campaign_network_settings` — Toggle Search, Partners, Display Network
- `update_campaign_url_options` — UTM tracking + ValueTrack custom parameters
- `update_campaign_settings` — Location targeting type, ad rotation, start/end dates
- `update_campaign_devices` — Device bid adjustments (exclude mobile, boost desktop)
- `update_campaign_ad_schedule` — Dayparting
- `set_campaign_targeting` — Geo + language targeting
- `remove_campaign_targeting` — Remove geo/language criteria

### Ad Groups (4)
- `create_ad_group` — With type, bid, status
- `update_ad_group_status` / `update_ad_group_bid`
- `set_ad_group_audience` — Target or exclude user lists (remarketing)

### Ads (4)
- `create_responsive_search_ad` — RSA with headlines, pinning, descriptions, paths
- `create_responsive_display_ad` — RDA with text + image assets
- `update_ad_status` / `remove_ad` — Pause or remove (copy is immutable)

### Keywords (7 + 4 removals)
- `add_keywords` — Batch add with match type
- `update_keyword_status` / `update_keyword_bid`
- `add_negative_keywords_to_campaign`
- `create_negative_keyword_list` → `add_to_negative_keyword_list` → `attach_negative_keyword_list`
- `remove_negative_keyword_from_campaign` / `remove_negative_keyword_from_list`
- `detach_negative_keyword_list` / `list_shared_sets`

### Assets & Extensions (8)
- `create_sitelink_asset` / `create_callout_asset` / `create_structured_snippet_asset` / `create_call_asset`
- `upload_image_asset` — From URL or base64
- `link_asset_to_campaign` / `link_asset_to_ad_group` / `remove_asset_link`

### Conversions (3)
- `create_conversion_action` / `update_conversion_action` / `list_conversion_actions`

### Labels (4)
- `create_label` / `apply_label_to_campaign` / `apply_label_to_ad_group` / `apply_label_to_ad`

### Research (2)
- `get_keyword_ideas` — Keyword Planner API
- `get_change_history` — Account change log
</details>

---

## GA4 MCP

44 tools for analytics and property administration. Fork of [Google's official MCP](https://github.com/googleanalytics/google-analytics-mcp) (originally 27 tools).

<details>
<summary><strong>All 44 tools</strong></summary>

### Reporting (3)
- `run_report` — Full GA4 Data API reports with filtering, ordering, pagination
- `run_realtime_report` — Live data
- `get_custom_dimensions_and_metrics` — Property metadata

### Account Info (4)
- `get_account_summaries` / `get_property_details` / `list_google_ads_links` / `list_property_annotations`

### Key Events / Conversions (5) — NEW
- `list_key_events` / `create_key_event` / `update_key_event` / `delete_key_event` / `get_key_event`

### Google Ads Links (3) — NEW
- `create_google_ads_link` / `update_google_ads_link` / `delete_google_ads_link`

### Data Streams (4) — NEW
- `list_data_streams` / `get_data_stream` / `create_data_stream` / `update_data_stream`

### Enhanced Measurement (2) — NEW
- `get_enhanced_measurement_settings` / `update_enhanced_measurement_settings`

### Property Settings (1) — NEW
- `update_property` — Timezone, currency, industry category

### Annotations (2) — NEW
- `create_annotation` / `delete_annotation`

### Audiences (4)
- `list_audiences` / `create_audience` / `update_audience` / `archive_audience`

### Custom Dimensions (4)
- `list_custom_dimensions` / `create_custom_dimension` / `update_custom_dimension` / `archive_custom_dimension`

### Custom Metrics (4)
- `list_custom_metrics` / `create_custom_metric` / `update_custom_metric` / `archive_custom_metric`

### Event Rules (8)
- `create_event_create_rule` / `list_event_create_rules` / `update_event_create_rule` / `delete_event_create_rule`
- `create_event_edit_rule` / `list_event_edit_rules` / `update_event_edit_rule` / `delete_event_edit_rule`
</details>

---

## Search Console MCP

21 tools for search analytics, URL inspection, and indexing. Based on [AminForou/mcp-gsc](https://github.com/AminForou/mcp-gsc) (originally 19 tools).

<details>
<summary><strong>All 21 tools</strong></summary>

### Search Analytics (5)
- `get_search_analytics` / `get_advanced_search_analytics` / `get_performance_overview`
- `compare_search_periods` / `get_search_by_page_query`

### URL Inspection (3)
- `inspect_url_enhanced` — Full indexing status, crawl info, rich results
- `batch_url_inspection` — Inspect up to 10 URLs at once
- `check_indexing_issues` — Diagnose why pages aren't indexed

### Indexing (1) — NEW
- `request_indexing` — Submit URL to Google Indexing API (single URL, respectful use)

### PageSpeed (1) — NEW
- `test_page_speed` — Lighthouse audit via PageSpeed Insights API (triggers Google fetch)

### Sitemaps (6)
- `get_sitemaps` / `list_sitemaps_enhanced` / `get_sitemap_details`
- `submit_sitemap` / `delete_sitemap` / `manage_sitemaps`

### Properties (3)
- `list_properties` / `add_site` / `delete_site` / `get_site_details`
</details>

---

## Tag Manager MCP

27 tools for full GTM container management. Based on [gtm-mcp](https://pypi.org/project/gtm-mcp/) by Paolo Bietolini (originally 12 tools). Works with **all container types** — web, server-side, iOS, Android.

<details>
<summary><strong>All 27 tools</strong></summary>

### Accounts & Containers (3)
- `gtm_list_accounts` / `gtm_list_containers` / `gtm_get_container`

### Tags (5)
- `gtm_list_tags` / `gtm_get_tag` / `gtm_create_tag` / `gtm_update_tag` / `gtm_delete_tag`

### Triggers (5)
- `gtm_list_triggers` / `gtm_get_trigger` / `gtm_create_trigger` / `gtm_update_trigger` / `gtm_delete_trigger`

### Variables (5)
- `gtm_list_variables` / `gtm_get_variable` / `gtm_create_variable` / `gtm_update_variable` / `gtm_delete_variable`

### Workspaces (2)
- `gtm_list_workspaces` / `gtm_create_workspace`

### Versions (3)
- `gtm_list_versions` / `gtm_get_version` / `gtm_publish_container`

### Built-in Variables (2)
- `gtm_list_built_in_variables` / `gtm_enable_built_in_variable`

### Folders (2)
- `gtm_list_folders` / `gtm_create_folder`
</details>

---

## Attribution

This project builds on the work of others. All original licenses (Apache 2.0 / MIT) are preserved.

| MCP | Original | Author | What we added |
|-----|----------|--------|--------------|
| Google Ads | [google-marketing-solutions/google_ads_mcp](https://github.com/google-marketing-solutions/google_ads_mcp) | Google | 49 write tools, research module |
| GA4 | [googleanalytics/google-analytics-mcp](https://github.com/googleanalytics/google-analytics-mcp) | Google | 17 admin tools (key events, Ads links, data streams, settings) |
| GSC | [AminForou/mcp-gsc](https://github.com/AminForou/mcp-gsc) | Amin Foroutan | Indexing API, PageSpeed Insights |
| GTM | [gtm-mcp](https://pypi.org/project/gtm-mcp/) | Paolo Bietolini | 15 tools (delete ops, workspaces, versions, built-in vars, folders) |

---

## Disclaimer

These tools can create, modify, and delete resources across Google Ads (affecting ad spend), GA4, Search Console, and Tag Manager. Use with care. Always start campaigns in PAUSED status. The authors are not responsible for unintended changes or ad spend.

---

## License

Apache License 2.0. See individual MCP directories for their respective licenses.

Built by [Four Dots](https://fourdots.com) + Claude.
