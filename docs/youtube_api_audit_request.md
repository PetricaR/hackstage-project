# YouTube API Services – Audit and Quota Extension Form: draft answers

Form: https://support.google.com/youtube/contact/yt_api_form

**Fill in before sending:** organization legal name and address, contact email, GCP project number (the project that owns `YOUTUBE_API_KEY`), and a screenshot or short video of the Radar tab (Search, Roster, Changes, Pipeline).

## API client

- **Name:** WBT Influence Room, YouTube Radar
- **Type:** internal web application, used only by the agency's staff (no public access, no end-user sign-in to YouTube).
- **APIs:** YouTube Data API v3, read-only, API key only (no OAuth, no Authorized Data).
- **Methods:**

  | Method | Use |
  |---|---|
  | `search.list` | Recent Romanian videos for a topic |
  | `channels.list` | Channel snippet, statistics, topicDetails and brandingSettings |
  | `playlistItems.list` | Recent uploads |
  | `videos.list` | snippet, statistics, contentDetails and paidProductPlacementDetails |
  | `commentThreads.list` | A sample of comments on three recent videos |
  | `channelSections.list` | Featured channels |

## Use case

A Romanian talent management agency uses the tool to scout creators, which covers two jobs:

1. **Recruitment:** find Romanian YouTube creators who are growing steadily, before they sign with an agency.
2. **Casting:** propose creators outside the agency's roster for a brand brief.

For each channel the tool shows the public figures the API returns, read at a stated time. It also shows a few metrics the agency calculates, each labelled "calculated by WBT, not by YouTube":

- **Steady growth:** median views of the last 10 uploads against the 10 before them, plus upload cadence.
- **Performance:** median views relative to subscribers, and engagement ((likes + comments) / views).
- **Brand suitability:** whether brand collaborations in titles and descriptions carry a clear ad label (Romanian consumer-protection guidance: #publicitate, #ad), and a brand-safety review of titles, descriptions and a comment sample, with exact quotes.
- **Audience authenticity estimate:** engagement against creators of the same size, and the share of generic or duplicate comments in the sample.

These metrics serve analytics and planning (influencer vetting), the use the Derived Metrics Policy describes. The tool does not infer protected attributes of creators or viewers. It does not present any estimate as YouTube data, and it does not replace YouTube categories.

## Derived metrics

**Yes.** We request permission to create the derived metrics listed above. We also request permission to store channel statistics (subscriber count, total views) for longer than 30 days, to show growth over time for channels the agency follows.

## Storage and refresh

- API responses are cached for 7 days and deleted after 30.
- Statistic snapshots are kept for at most 30 days until the derived-metrics permission is granted.
- The agency's own pipeline data (status, notes) is kept. Channel name, handle and avatar are refreshed weekly while a channel is followed, and removed once they are 30 days old.

## Quota

| Item | Estimate |
|---|---|
| One scouting run | ~1,100 units (5 searches + about 200 channel reads) |
| Weekly re-read of followed channels | ~300 units |
| Expected use | 5–8 runs per working day |

**Request:** 20,000 units a day.

## Display

Every figure carries its read time. Calculated values are labelled "calculated by WBT, not by YouTube". Each channel links to its YouTube page.
