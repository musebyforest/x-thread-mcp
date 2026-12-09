# x-thread-mcp

mcp-name: io.github.musebyforest/x-thread-mcp

MCP server that reads public X/Twitter posts, author threads, note tweets
and X Articles — no login, no API key. Built on X's unofficial,
undocumented syndication endpoint plus the public status-page HTML.

## Install / run

```bash
uvx x-thread-mcp
```

Claude Code:

```bash
claude mcp add x-thread -- uvx x-thread-mcp
```

Generic MCP client config (`mcpServers`):

```json
{
  "mcpServers": {
    "x-thread": {
      "command": "uvx",
      "args": ["x-thread-mcp"]
    }
  }
}
```

## Tools

| Tool | When to call | Inputs |
|---|---|---|
| `get_post` | User shares an X/Twitter status URL and asks what it says, wants a one-post summary, or wants just that post (not the thread). One syndication request, fast. | `url_or_id: str` — status URL (x.com/twitter.com incl. www/mobile/m, `/statuses/`), fxtwitter/vxtwitter mirror URL, publish.twitter.com oembed URL, or bare numeric post ID |
| `get_thread` | User wants the whole thread / full context around a post — walks to the root, extends the author's self-reply chain, separates other-author replies and quoted posts, completes notes and articles. Slower. | same as `get_post` |
| `get_article` | Post is (or may be) an X Article / long-form post and the user wants the full article text as Markdown. | same as `get_post` |

## Example

`get_post("https://x.com/shibanyan_1/status/2082663972772479395")` returns
something like:

```json
{
  "id": "2082663972772479395",
  "author": "shibanyan_1",
  "created_at": "Tue Aug 04 ...",
  "text": "...post text...",
  "is_note": false,
  "is_article": false,
  "article_title": null,
  "parent": null,
  "url": "https://x.com/shibanyan_1/status/2082663972772479395",
  "favorite_count": 123
}
```

`get_thread` on the same URL returns the engine shape:

```json
{
  "start_id": "2082663972772479395",
  "root_id": "2082663972772479395",
  "author": "shibanyan_1",
  "posts": [ { "id": "...", "author": "...", "text": "...", "url": "..." } ],
  "ancestors": [],
  "replies": [ { "id": "...", "author": "...", "text": "..." } ],
  "quoted": [],
  "excluded": 0,
  "diagnostics": { "chain_ok": true, "start_included": true, ... }
}
```

`get_article` on a non-article returns:

```json
{ "id": "...", "author": "...", "title": null, "url": "...",
  "error": "not_an_article", "is_note": false,
  "hint": "this post is not an X Article; use get_post ... or get_thread ..." }
```

## Limitations

- **Public posts only.** No login, cookies, or API key are used — and none
  are accepted. Protected accounts and deleted posts are unreadable; the
  tools return an `error` object instead.
- **Unofficial endpoint.** Built on X's undocumented syndication endpoint
  (`cdn.syndication.twimg.com/tweet-result`) and public status-page HTML.
  X may change or retire these without notice; tools can break at any time.
- **Replies are a floor.** Only what the unauthenticated public page
  exposes is returned — not a complete reply count.
- **Note tweets / X Articles** may arrive truncated via syndication;
  `get_thread` and `get_article` recover the full text from the public
  page HTML, but that recovery can also fail (the result then notes it).
- **Media is never downloaded** — photo URLs in the payload are metadata
  only.

## License

MIT — see [LICENSE](LICENSE).
