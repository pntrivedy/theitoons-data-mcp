# Listing copy: TheIToons Data API MCP Server

## Name
TheIToons Data API

## Short description (one line)
25 MCP tools for Instagram, YouTube, Google Maps, Google Search and web scraping, billed per call from $0.0008.

## Long description
Give your AI agent live social and web data. TheIToons Data API MCP Server wraps
25 production data endpoints as MCP tools: Instagram profiles, contact details,
posts, reels, hashtag search, similar and suggested profiles and comments;
YouTube search, shorts, channels, videos, comments and full transcripts; Google
Maps place search, place details and reviews; Google Search results; and clean
web page scraping.

Connect in one line over remote streamable HTTP, or run it locally over stdio.
Bring your own TheIToons Data API key. The server forwards your key per call
and never stores it. Billing is per successful call only, from $0.0008 to
$0.0019, so failed lookups cost nothing.

Good for lead research, creator and competitor checks, local business research,
content research, and agents that need fresh public data instead of stale
training knowledge.

## Tags
instagram, youtube, google-maps, google-search, web-scraping, social-media,
lead-research, data-api, transcripts, reviews

## Endpoint
https://anyapi.preraktrivedi.com/mcp (streamable HTTP, X-API-Key header)

## Pricing note
Per successful call, USD. See https://anyapi.preraktrivedi.com/pricing
Tools: google_search, instagram_basic_profile, instagram_post, instagram_post_comments, instagram_profile, instagram_profile_contact, instagram_reels_search, instagram_search_hashtag, instagram_similar_profiles, instagram_suggested_profiles, instagram_user_posts, instagram_user_reels, maps_place, maps_reviews, maps_search, web_scrape, youtube_channel, youtube_channel_shorts, youtube_channel_videos, youtube_search, youtube_search_shorts, youtube_video, youtube_video_comments, youtube_video_transcript, youtube_video_transcript_full.

## Install snippet (Cursor)
```json
{
  "mcpServers": {
    "theitoons-data": {
      "url": "https://anyapi.preraktrivedi.com/mcp",
      "headers": { "X-API-Key": "YOUR_KEY" }
    }
  }
}
```
