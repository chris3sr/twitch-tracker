# Twitch category tracker

Every 15 minutes a GitHub Action asks Twitch who is live in each category and appends one row per
category to `data/snapshots.csv`:

| column | meaning |
|---|---|
| timestamp_utc | when the snapshot was taken |
| category | Twitch category name |
| viewers | total live viewers across all channels |
| channels | number of live channels |
| top5_viewers | viewers held by the 5 biggest channels |
| median_viewers | viewers of the middle channel |

## Setup (about 10 minutes)

1. **Create a Twitch app:** https://dev.twitch.tv/console/apps → Register Your Application.
   Name: anything. OAuth redirect URL: `http://localhost`. Category: Analytics Tool.
   Client type: Confidential. Copy the **Client ID**, then make a **New Secret** and copy it.
2. **Create a GitHub repo** and upload everything in this folder (keep the `.github` folder).
   A **public** repo is recommended: Actions minutes are free and unlimited there. A private repo
   gets 2,000 free minutes a month, and a 15-minute schedule uses about 2,900, so change the cron
   line to `*/30 * * * *` if you go private.
3. **Add the secrets:** repo → Settings → Secrets and variables → Actions → New repository secret.
   Add `TWITCH_CLIENT_ID` and `TWITCH_CLIENT_SECRET`.
4. **Test it:** Actions tab → "Poll Twitch categories" → Run workflow. After about 30 seconds,
   `data/snapshots.csv` should exist with two rows.

## Adding categories

Edit the `CATEGORIES` dictionary in `poll_twitch.py`. The id is in the response of
`https://api.twitch.tv/helix/games?name=<name>`, or on twitchtracker.com/games/<id>.

## Notes

- Plan on 3–4 weeks of data before trusting the patterns; holidays (like late December) skew them.
- GitHub turns off scheduled workflows in repos with no activity for 60 days. If snapshots stop,
  re-enable the workflow from the Actions tab.
