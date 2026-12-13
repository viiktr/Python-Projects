# Spotify Top 50 → YouTube Music

Daily synchronisation of Spotify's **Global** and **Bulgaria** daily Top 50 into two YouTube Music playlists. It reads Spotify's official downloadable chart CSVs, searches YouTube Music for each recording, and rewrites only the two configured target playlists in chart order.

## Important

- This uses the unofficial ytmusicapi library to manage your YouTube Music playlists.
- Google OAuth credentials are private. Never commit oauth.json, cookies, browser headers, or tokens to this public repository.
- Matching across services is imperfect. Unmatched tracks are reported, not replaced with guesses.
- A playlist is left unchanged if fewer than 40 of the 50 tracks match.
- The script replaces the contents of the two target playlists. Use dedicated playlists; do not point it at personal playlists.
- A failed chart download stops the run before any playlist is changed.

## One-time setup

### 1. Create the two destination playlists

In YouTube Music, create two empty playlists:

- Spotify Top 50 – Global
- Spotify Top 50 – Bulgaria

Copy each playlist ID from its URL. The ID is the value after list=.

### 2. Create YouTube Music OAuth credentials

Follow the current ytmusicapi OAuth setup guide:
https://ytmusicapi.readthedocs.io/en/stable/setup/index.html

You need a Google Cloud project and OAuth client credentials compatible with the ytmusicapi TV/limited-input-device flow. Generate oauth.json locally with:

    pip install -r requirements.txt
    ytmusicapi oauth --file oauth.json

Keep oauth.json private. Do not upload it to the repository or paste it into chat.

### 3. Add GitHub Actions secrets

In the repository, open **Settings → Secrets and variables → Actions → New repository secret** and add:

- YTM_OAUTH_JSON — the complete contents of your local oauth.json file
- YTM_OAUTH_CLIENT_ID — your Google OAuth client ID
- YTM_OAUTH_CLIENT_SECRET — your Google OAuth client secret

Then open **Settings → Secrets and variables → Actions → Variables** and add:

- YTM_GLOBAL_PLAYLIST_ID — the Global playlist ID
- YTM_BULGARIA_PLAYLIST_ID — the Bulgaria playlist ID

Never add these values to source files, commits, issues, or pull requests.

### 4. Run

Open **Actions → Spotify Top 50 → YouTube Music → Run workflow**. Inspect the log and verify both playlists in YouTube Music. After successful setup, the workflow runs daily at 06:17 UTC (08:17 Bulgaria time in winter; 09:17 in summer).

## Chart sources

- Global: https://charts.spotify.com/charts/view/regional-global-daily/latest/download
- Bulgaria: https://charts.spotify.com/charts/view/regional-bg-daily/latest/download

## Troubleshooting

- If the chart CSV download fails, check whether Spotify has changed the download endpoint or chart availability.
- If OAuth expires or is revoked, regenerate oauth.json and update the GitHub secret.
- If fewer than 40 songs match, no playlist changes are made. Review the unmatched tracks in the Actions log.
