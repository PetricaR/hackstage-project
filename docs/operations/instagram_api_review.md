# Instagram Platform – App Review and terms check: draft answers

Pair of [youtube_api_audit_request.md](youtube_api_audit_request.md). App Review is done in the Meta App Dashboard (the app behind `META_APP_ID`), one submission per permission or feature.

**Status: internal prototype.** Do not use the Instagram Radar for decisions about real creators until question 1 under "Open questions" has a written legal answer.

**Fill in before sending:** business verification of the agency in Meta Business Manager, the privacy policy URL, the data deletion URL or callback, and a screencast of the Instagram Radar tab (Descoperă, Pipeline, Ce s-a schimbat, Rosterul nostru) showing each permission in use. Check in the App Dashboard which permissions Business Discovery asks for on this app; Meta changes the list, so it is not copied here.

## API client

- **Name:** WBT Influence Room, Instagram Radar
- **Type:** internal web application, used only by the agency's staff. No public access; no creator signs in.
- **API:** Instagram Graph API (Instagram API with Facebook Login), read-only, through the agency's own Instagram Business account and a long-lived token.
- **Calls:**

  | Call | Use |
  |---|---|
  | `GET /{ig-user-id}?fields=business_discovery.username(...)` | Public profile of one Business or Creator account: name, bio, website, followers, media count, profile picture |
  | `business_discovery{media.limit(50){...}}` | The last 50 posts: caption, type, time, likes, comments, Reels views, permalink |

  No Hashtag Search, no comments, no insights of other accounts, no messaging.

## Use case

A Romanian talent management agency uses the tool to scout creators:

1. **Recruitment:** find Romanian creators who are growing steadily, before they sign with an agency.
2. **Casting:** propose creators outside the agency's roster for a brand brief.

Accounts to read come from Google search results for `site:instagram.com` and from accounts already tagged in data the agency holds. The API reads one named account per call; there is no search.

For each account the tool shows the public figures the API returns, read at a stated time, and a few metrics the agency calculates, each labelled "calculated by WBT, not by Instagram":

- **Steady growth:** median Reels views of the recent posts against the earlier ones, plus posting cadence. Accounts with few Reels are judged on likes + comments.
- **Performance:** Reels views relative to followers, and engagement, compared with accounts of the same size.
- **Ad labelling:** whether brand collaborations in captions carry a clear ad label (Romanian consumer-protection guidance: #publicitate, #ad). The API does not return Instagram's "Paid partnership" label, so an unmarked post is at most a warning to check by hand.
- **Brand safety:** a review of captions, with exact quotes.

The tool does not infer protected attributes. It reads no audience demographics, no comments and no private accounts.

## Storage and refresh

- API responses are cached for 7 days and deleted after 30 (`InstagramClient.purge()`).
- Follower snapshots, used for the growth trend, are kept for at most 30 days.
- The agency's own pipeline data (status, notes) is kept. Name, handle and picture are refreshed weekly while an account is followed.
- **To build before review:** a data deletion request that removes the account's cache, snapshots and pipeline file (`ig_<handle>.json`). It does not exist yet.

## Rate limit

Business Discovery counts against the app's hourly limit (`X-App-Usage`). In tests about 60 accounts could be read in an hour, and the limit is shared with the Cloud job `instagram-api`. The Radar stops at 95% and returns a partial list.

## Open questions (for legal, before App Review)

1. **Platform Terms 3.a.** The [Meta Platform Terms](https://developers.facebook.com/terms/dfc_platform_terms/) forbid using platform data to make eligibility decisions, employment included, and to build user profiles without consent. A recruitment score for a creator may fall under this. We cannot confirm it is allowed.
2. **Consent route.** If 3.a applies, the alternative is to read only creators who agreed: through Instagram Login on the creator's side, or a form before the first contact.
3. **Casting use.** Proposing a creator to a brand is not a hiring decision by the agency, but legal should confirm the distinction holds.

## Display

Every figure carries its read time. Calculated values are labelled "calculated by WBT, not by Instagram". Each account and post links to its Instagram page.
