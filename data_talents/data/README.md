# data/

Every table has one home, chosen by **who writes it**. All paths are defined once in `tools/paths.py`.
Column meanings: `research/DATA_DICTIONARY.md`.

| Folder | Who writes it | Edit by hand? | Rebuild |
|---|---|---|---|
| `sources/` | a person, or a research pass | **yes**: this is where corrections go | no, it is the input |
| `collected/` | fetch / parse scripts, from platforms or cached pages | no | re-run the fetch script (network) or the parser |
| `work/` | pipeline steps, intermediate | no | `python3 tools/build_all.py` |
| `review/` | `build_review_queue.py`, `build_social_final.py`; answers by you | only `your_answer` and `review_answers.csv` | `build_all.py` (answers are kept) |
| `graph/` | `build_graph.py` + `build_social_final.py` | **never** | `build_all.py` |
| `raw/` | API / page dumps | no | fetch scripts |

**Use `graph/` for anything downstream** (viz, ranking, analysis). Everything else exists to produce it.

## What is where

```
sources/
  roster/       who WBT / GTU / Global Records works with
    wbt_portfolio_2026.csv          cards on wbt.ro/portofolio (2026)
    gtu_roster_site.csv             talent cards on globaltalentunited.com (<= 2025-02)
    wbt_talent_evidence.csv         other WBT representation evidence (press, directories, contact pages)
    global_records_label_roster.csv Global Records label artists (label, NOT WBT representation)
  campaigns/
    campaigns.csv                   one row per campaign
    campaign_participants.csv       who was credited on which campaign
    campaign_briefs.csv             reconstructed briefs: one row per campaign x field, with quote + URL
    festival_links.csv              campaign / brand / talent -> festival links
    brand_categories.csv            brand -> category + parent group (ranker)
  evidence/
    brand_collab_evidence.csv       talent x brand collaborations seen on social media
    web_mentions_leads.csv          web search leads about WBT (to read / add)
    tiktok_post_links.csv           TikTok post URLs copied from a profile grid
  accounts/
    talent_accounts.csv             accounts checked by the user (the strongest account evidence)
    social_accounts_web.csv         account candidates from web / YouTube API search

collected/
  gtu_profiles.csv, gtu_profile_links.csv   parsed from raw/gtu_pages/ (parse_gtu.py)
  wbt_instagram_claims.csv                  WBT agency Instagram claims (wbt_ig_claims.py, from raw/exp03_instagram)
  youtube_channel_profiles.csv              YouTube channel bios (youtube_channel_bios.py) - delete_by rule
  tiktok_post_details.csv                   public TikTok post fields (tiktok_post_details.py)
  tiktok_comments.csv                       EXP-06 TikTok comments, one row per comment, deduplicated across runs (parse_tiktok_comments.py)
  social_accounts_checks.csv                YouTube / TikTok profile reads, cache (verify_social_accounts.py)
  ig_profile_checks.csv                     Instagram profile reads, cache (ig_profile_check.py)
  entity_images.csv                         thumbnails for the viz (fetch_images.py) - delete_by rule

work/                                       regenerable, safe to ignore
  accounts_seed.csv                         accounts known before the account pipeline (build_graph.py)
  social_accounts_research.csv              every account candidate, long format
  social_accounts_matrix.csv                best candidate per platform, wide format
  social_accounts_verified.csv              verdict per candidate
  social_accounts_final.csv                 one row per talent x platform, incl. missing
  social_accounts_gemini.csv                Gemini search results (gemini_social_search.py)
  ig_profile_verdicts.csv                   Instagram verdicts + apify_ready (ig_profile_check.py)
  talents/<slug>/                           one folder per talent: profiles, posts, comments from YouTube + Instagram + TikTok, README (build_talent_bundle.py)

review/
  review_queue.csv                          everything unclear, one question per row
  review_answers.csv                        your answers (kept across rebuilds)
  social_accounts_manual_review.csv         accounts to confirm or find: fill in `your_answer`

graph/                                      THE dataset
  entities.csv     one row per talent / brand / campaign / agency / company / festival
  relations.csv    one row per piece of evidence (subject -predicate-> object)
  accounts.csv     one row per confirmed / probable social account (status, trust, how)
  unresolved.csv   names the build could not map
```

## Pipeline

```
python3 tools/build_all.py      # offline: parse -> graph -> accounts -> review queue -> viz
```

Fetch scripts touch the network or a paid API and are run by hand (estimate the quota first):
`fetch_gtu.py`, `youtube_channel_bios.py`, `youtube_gap_search.py`, `youtube_comments.py`, `tiktok_post_details.py`,
`fetch_images.py`, `ig_profile_check.py`, `gemini_social_search.py`, `verify_social_accounts.py` (without `--skip-fetch`),
`experiments/exp01_youtube.py`, `experiments/exp03_instagram.py`, `experiments/exp05_instagram_full.py` (one talent, full Instagram crawl -> `raw/exp05_instagram_full/`), `experiments/exp06_tiktok_full.py` (one talent, TikTok videos + comments -> `raw/exp06_tiktok_full/`), `experiments/exp07_wbt_batch.py` (WBT priority-1 talents: Instagram profiles -> `collected/ig_profile_checks.csv`, then light EXP-05/06 crawls; batch logs -> `raw/exp07_wbt_batch/`). After any of them, run `build_all.py`.

## Format conventions

| What | Rule |
|---|---|
| Encoding | UTF-8, comma-separated, header row, quoted only when needed |
| Entity reference | `entity_id` = `<type>:<slug>` once a table is downstream of the graph. Source tables keep the name as written in the source (`talent_name`, `brand`): `build_graph.py` resolves identities |
| Names of the same thing | `talent_name`, `brand`, `platform`, `handle`, `url`, `source_url`, `note` |
| Dates | `YYYY-MM-DD` |
| Timestamps | `YYYY-MM-DDTHH:MM:SSZ` (UTC) |
| When we read it | `checked_at` (a date). `fetched_at` only in caches written by fetch scripts |
| When the source says it was true | `as_of`; social content ranges `first_seen` / `last_seen` |
| Booleans | `true` / `false`; empty = unknown |
| Lists inside a cell | `\|`-separated |
| Platforms | lower case: `instagram`, `youtube`, `tiktok`, `facebook` |
| Handles | Instagram / TikTok with `@`; YouTube `@handle` or the `UC...` channel id |
| Provenance | every evidence row has `source_url` (or is marked `analyst`) and `checked_at` |
