"""MCP server exposing the x_thread engine as tools.

Public posts only: no login, no API key. Built on X's unofficial,
undocumented syndication endpoint plus the public status-page HTML, which
X may change or retire without notice. Deleted or protected posts are
unreadable, and the reply list is a floor (only what the public page
exposes), not a total.
"""

from __future__ import annotations

import fastmcp

from . import engine

mcp = fastmcp.FastMCP("x-thread-mcp")


def _parse_target(url_or_id: str):
    """Return (author_hint, start_id) or None for unparseable input."""
    if not isinstance(url_or_id, str) or not url_or_id.strip():
        return None
    return engine.status_target(url_or_id.strip())


def _bad_target(url_or_id: str) -> dict:
    return {
        "error": "bad_target",
        "target": url_or_id,
        "hint": (
            "pass an x.com/twitter.com status URL (incl. www/mobile/m and "
            "/statuses/), an fxtwitter/vxtwitter mirror URL, a "
            "publish.twitter.com oembed URL, or a bare numeric post ID"
        ),
    }


def _fetch_single(start_id: str):
    """SYND.fetch wrapper that never raises."""
    try:
        return engine.SYND.fetch(start_id)
    except Exception as e:  # defensive; DIRECT_NETWORK is off
        return {"__status": "exception", "detail": str(e)}


def _post_summary(j: dict) -> dict:
    p = engine.to_tweet(j)
    out = {
        "id": p["id"],
        "author": p["author"],
        "created_at": p["created_at"],
        "text": engine.post_text(p),
        "is_note": p["is_note"],
        "is_article": p["is_article"],
        "article_title": p["article_title"],
        "parent": p["parent"],
        "url": f"https://x.com/{p['author']}/status/{p['id']}",
    }
    if isinstance(p.get("favorite_count"), int):
        out["favorite_count"] = p["favorite_count"]
    return out


@mcp.tool
def get_post(url_or_id: str) -> dict:
    """Call this when the user shares an X/Twitter status URL and asks what
    it says, wants a summary of a single post, or wants to read just that
    one post (not the whole thread). Fast: one syndication request, no page
    fetch. Accepts x.com/twitter.com status URLs (incl. www/mobile/m and
    /statuses/), fxtwitter/vxtwitter mirror URLs, publish.twitter.com
    oembed URLs, or a bare numeric post ID. Public posts only — deleted or
    protected posts return an error. Note tweets and X Articles may be
    truncated here; use get_thread or get_article for their full text."""
    target = _parse_target(url_or_id)
    if target is None:
        return _bad_target(url_or_id)
    _author_hint, start_id = target
    j = _fetch_single(start_id)
    if not j or "__status" in j:
        return {"error": engine.classify_failure(j), "start_id": start_id}
    try:
        return _post_summary(j)
    except Exception as e:
        return {"error": {"kind": "transport_error", "detail": str(e)}, "start_id": start_id}


@mcp.tool
def get_thread(url_or_id: str) -> dict:
    """Call this when the user shares an X/Twitter status URL and asks to
    read the whole thread, wants the full context around a post, asks what
    came before or after it, or the post is part of a multi-post thread.
    Walks up to the thread root, extends down the author's self-reply
    chain, separates replies by others and quoted posts, and completes note
    tweets and X Articles. Returns {start_id, root_id, author, posts,
    ancestors, replies, quoted, excluded, diagnostics}. Slower than
    get_post (several requests). Public posts only, no login needed; built
    on X's unofficial syndication endpoint plus public status-page HTML,
    which X may change or retire without notice. Deleted/protected posts
    are unreadable; the replies list is a floor (only what the public page
    exposes), not a total."""
    target = _parse_target(url_or_id)
    if target is None:
        return _bad_target(url_or_id)
    _author_hint, start_id = target
    try:
        t = engine.build(start_id)
    except engine.Unavailable as e:
        return {"error": e.failure, "start_id": start_id}
    except Exception as e:
        return {"error": {"kind": "transport_error", "detail": str(e)}, "start_id": start_id}
    return engine.to_json(t)


@mcp.tool
def get_article(url_or_id: str) -> dict:
    """Call this when the user shares an X/Twitter status URL that is (or
    may be) an X Article / long-form post and asks for the full article
    text, or when get_post/get_thread returned is_article=true but the
    text looks truncated. Returns {id, author, title, full_text (Markdown),
    url}. If the post is not an article, returns {"error":
    "not_an_article", ...} with the post's basic fields and a hint to use
    get_post or get_thread instead. Public posts only, no login needed;
    built on X's unofficial syndication endpoint plus public status-page
    HTML, which X may change or retire without notice. Deleted/protected
    articles are unreadable."""
    target = _parse_target(url_or_id)
    if target is None:
        return _bad_target(url_or_id)
    _author_hint, start_id = target
    j = _fetch_single(start_id)
    if not j or "__status" in j:
        return {"error": engine.classify_failure(j), "start_id": start_id}
    try:
        p = engine.to_tweet(j)
    except Exception as e:
        return {"error": {"kind": "transport_error", "detail": str(e)}, "start_id": start_id}
    base = {
        "id": p["id"],
        "author": p["author"],
        "title": p.get("article_title"),
        "url": f"https://x.com/{p['author']}/status/{p['id']}",
    }
    if not p.get("is_article"):
        return {
            **base,
            "error": "not_an_article",
            "is_note": p["is_note"],
            "hint": "this post is not an X Article; use get_post for a single post or get_thread for the full thread",
        }
    full_text = None
    try:
        page_html = engine.fetch_page(p["id"], p["author"])
        if page_html:
            full_text = engine.article_full_text(
                page_html, p.get("article_title"), p.get("article_preview")
            )
    except Exception:
        full_text = None
    out = dict(base)
    out["full_text"] = full_text if full_text is not None else (p.get("article_preview") or "")
    if full_text is None:
        out["note"] = "article body could not be recovered from the public page; only the preview is available"
    return out


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
