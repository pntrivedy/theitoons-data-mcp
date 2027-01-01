> **Deprecated — use [TheIToons Brand & Market Intelligence MCP](https://github.com/pntrivedy/theitoons-mcp).**
> This listing was superseded by `io.github.pntrivedy/theitoons-intelligence`. `https://app.theitoons.com/mcp` now serves the packaged research tools (brand brief, content pulse, creator scorecard, social footprint, AI visibility, monitors). The 25 raw data tools documented below now live at `https://anyapi.preraktrivedi.com/mcp`.

# TheIToons Data API MCP Server

[![TheIToons Data API MCP server](https://mcprush.com/badge/theitoons-data-api-mcp/card.svg)](https://mcprush.com/to/theitoons-data-api-mcp?ref=badge)

MCP server for TheIToons Data API. Gives Claude, Cursor and other MCP clients
25 data tools: Instagram profiles, posts, reels, hashtags and comments, YouTube
search, channels, videos, comments and transcripts, Google Maps places and
reviews, Google Search, and web page scraping.

Each tool call goes to the native API at https://anyapi.preraktrivedi.com and is
billed per successful call to your own API key. Prices run from $0.0008 to
$0.0019 per call. Full pricing: https://app.theitoons.com/developers
OpenAPI spec: https://app.theitoons.com/openapi.json

You need a TheIToons Data API key. The server never stores your key. On remote
HTTP it forwards the key from your request header. On stdio it reads it from an
environment variable.

## Option 1: Remote HTTP (no install)

Endpoint: `https://app.theitoons.com/mcp`
Transport: streamable HTTP. Auth header: `X-API-Key: YOUR_KEY`

### Claude Code

```bash
claude mcp add --transport http theitoons-data https://app.theitoons.com/mcp --header "X-API-Key: YOUR_KEY"
```

### Cursor

Add this to `.cursor/mcp.json` in your project, or to your global Cursor MCP config:

```json
{
  "mcpServers": {
    "theitoons-data": {
      "url": "https://app.theitoons.com/mcp",
      "headers": { "X-API-Key": "YOUR_KEY" }
    }
  }
}
```

### Claude Desktop and other clients with mcp-remote

```json
{
  "mcpServers": {
    "theitoons-data": {
      "command": "npx",
      "args": [
        "-y", "mcp-remote",
        "https://app.theitoons.com/mcp",
        "--header", "X-API-Key: YOUR_KEY"
      ]
    }
  }
}
```

## Option 2: Local stdio

Needs Python 3.9 or newer. No third party packages.

```bash
git clone <this repo>
cd mcp-theitoons-data
THEITOONS_API_KEY=YOUR_KEY python3 server.py
```

Claude Desktop / Cursor stdio config:

```json
{
  "mcpServers": {
    "theitoons-data": {
      "command": "python3",
      "args": ["/absolute/path/to/mcp-theitoons-data/server.py"],
      "env": { "THEITOONS_API_KEY": "YOUR_KEY" }
    }
  }
}
```

## Option 3: Self host the HTTP server

```bash
docker build -t mcp-theitoons-data .
docker run -p 8090:8090 mcp-theitoons-data
# endpoint: http://localhost:8090/mcp
```

Or without Docker: `python3 server.py --http --port 8090`

Set `THEITOONS_API_BASE` if you run your own native API deployment.
Default is https://anyapi.preraktrivedi.com (backend data API; public MCP at https://app.theitoons.com/mcp)

## Tools

| Tool | Native endpoint | Price per successful call (USD) |
|---|---|---|
| `google_search` | google.search | $0.001 |
| `instagram_basic_profile` | instagram.basic_profile | $0.0008 |
| `instagram_post` | instagram.post | $0.0012 |
| `instagram_post_comments` | instagram.post_comments | $0.0012 |
| `instagram_profile` | instagram.profile | $0.001 |
| `instagram_profile_contact` | instagram.profile_contact | $0.0014 |
| `instagram_reels_search` | instagram.reels_search | $0.0012 |
| `instagram_search_hashtag` | instagram.search_hashtag | $0.0012 |
| `instagram_similar_profiles` | instagram.similar_profiles | $0.001 |
| `instagram_suggested_profiles` | instagram.suggested_profiles | $0.001 |
| `instagram_user_posts` | instagram.user_posts | $0.0012 |
| `instagram_user_reels` | instagram.user_reels | $0.0012 |
| `maps_place` | maps.place | $0.0015 |
| `maps_reviews` | maps.reviews | $0.0015 |
| `maps_search` | maps.search | $0.0012 |
| `web_scrape` | web.scrape | $0.0015 |
| `youtube_channel` | youtube.channel | $0.0009 |
| `youtube_channel_shorts` | youtube.channel_shorts | $0.001 |
| `youtube_channel_videos` | youtube.channel_videos | $0.001 |
| `youtube_search` | youtube.search | $0.0009 |
| `youtube_search_shorts` | youtube.search_shorts | $0.001 |
| `youtube_video` | youtube.video | $0.0009 |
| `youtube_video_comments` | youtube.video_comments | $0.0009 |
| `youtube_video_transcript` | youtube.video_transcript | $0.0016 |
| `youtube_video_transcript_full` | youtube.video_transcript_full | $0.0019 |

Tool inputs match the native API. Examples: `google_search` takes `query`,
`instagram_profile` takes `handle` without the @ sign, `instagram_post` and
`youtube_video` take a full `url`, `maps_search` takes `query` and an optional
`location`. Extra fields are passed through to the native API, so newer native
parameters keep working.

## Quick test

```bash
curl -s https://app.theitoons.com/mcp/health
curl -s -X POST https://app.theitoons.com/mcp \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
curl -s -X POST https://app.theitoons.com/mcp \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: YOUR_KEY' \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"google_search","arguments":{"query":"test"}}}'
```

`tools/list`, `initialize` and `ping` work without a key so clients and
registries can discover the server. `tools/call` needs a valid key.

## How it works

`server.py` is a small standard library only Python program. It speaks MCP
JSON-RPC (`initialize`, `ping`, `tools/list`, `tools/call`) over stdio or
streamable HTTP, and forwards each tool call to `POST /v1/<group>/<name>` on
the native API with your key in the `X-API-Key` header. Tool definitions live
in `tools.json` and come from the native OpenAPI spec.

## License

MIT. See LICENSE.
