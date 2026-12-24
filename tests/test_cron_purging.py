import time
from urllib.parse import urlparse

import requests

from conftest import (
    API_BASE, fresh_post,
    wait_for_cache_miss, assert_cache_miss,
)


def _head(url: str):
    resp = requests.head(url, allow_redirects=False)
    resp.raise_for_status()
    return resp


def _header(resp, name: str) -> str:
    return resp.headers.get(name)


def _enable_tags(enabled: bool):
    r = requests.post(
        f"{API_BASE}/tags-mode",
        json={"enabled": bool(enabled)},
    )
    r.raise_for_status()
    return r.json()


def _set_cron_mode(mode: str):
    """Set cron-mode behaviour inside the test stack.

    mode:
      - "auto"       -> reset to default behaviour.
      - "force_on"   -> always enable cron-mode.
      - "force_off"  -> always disable cron-mode.
    """
    r = requests.post(
        f"{API_BASE}/cron-mode",
        json={"mode": mode},
    )
    r.raise_for_status()
    return r.json()


def _queue_status():
    r = requests.get(f"{API_BASE}/purge-queue")
    r.raise_for_status()
    data = r.json()
    return data["queue"]


def _clear_queue():
    r = requests.post(f"{API_BASE}/purge-queue/clear")
    r.raise_for_status()
    return r.json()


def _run_queue():
    r = requests.post(f"{API_BASE}/run-cron-processor")
    r.raise_for_status()
    return r.json()


def _check_cron_mode():
    r = requests.get(f"{API_BASE}/check-cron-mode")
    r.raise_for_status()
    return r.json()


def _set_cron_purging_option(value):
    r = requests.post(
        f"{API_BASE}/set-cron-purging-option",
        json={"value": value} if value is not None else {},
    )
    r.raise_for_status()
    return r.json()


def test_cron_mode_disabled_by_default_under_disable_wp_cron():
    """5.11.0 default flip: DISABLE_WP_CRON alone must NOT enable cron-mode.

    The test stack defines DISABLE_WP_CRON=true. Prior to 5.11.0 that alone
    flipped is_cron_purging_enabled_static() to true. After the fix, the user
    must opt in explicitly via VHP_ENABLE_CRON_PURGING, the
    vhp_varnish_cron_purging site option, or the vhp_purge_use_cron filter.
    """
    # Reset to default behaviour: no /cron-mode override, no site option.
    _set_cron_mode("auto")
    _set_cron_purging_option(None)
    try:
        state = _check_cron_mode()
        assert state["disable_wp_cron_defined"] is True, (
            "Test stack should have DISABLE_WP_CRON=true defined; got "
            f"{state}"
        )
        assert state["vhp_enable_cron_purging_defined"] is False
        assert state["vhp_disable_cron_purging_defined"] is False
        assert state["site_option"] is False
        assert state["force_cron_mode_option"] == ""
        assert state["enabled"] is False, (
            "Cron-mode is auto-enabled even though no opt-in is present "
            f"(state={state}). This re-introduces the 5.10.0 stuck-queue "
            "fragility on every host running DISABLE_WP_CRON + system cron."
        )
    finally:
        _set_cron_mode("force_off")
        _set_cron_purging_option(None)


def test_cron_mode_enabled_via_site_option():
    """vhp_varnish_cron_purging=1 must opt in even when no constant is set."""
    _set_cron_mode("auto")
    _set_cron_purging_option(True)
    try:
        state = _check_cron_mode()
        assert state["site_option"] is True
        assert state["enabled"] is True
    finally:
        _set_cron_mode("force_off")
        _set_cron_purging_option(None)


def test_cron_mode_enabled_via_filter():
    """The vhp_purge_use_cron filter (driven by /cron-mode force_on) still wins."""
    _set_cron_purging_option(None)
    _set_cron_mode("force_on")
    try:
        state = _check_cron_mode()
        assert state["force_cron_mode_option"] == "on"
        assert state["enabled"] is True
    finally:
        _set_cron_mode("force_off")


def test_cron_mode_url_purge_queue_and_process(fresh_post):
    # Force cron-mode on and start with a clean queue.
    _set_cron_mode("force_on")
    _clear_queue()

    post_id, url = fresh_post

    # Warm cache: expect MISS then HIT.
    r0 = _head(url)
    assert _header(r0, "X-Cache") == "MISS"
    r1 = _head(url)
    assert _header(r1, "X-Cache") == "HIT"

    # Update the post to trigger URL-based purge (tags mode disabled).
    rq = requests.put(
        f"{API_BASE}/post/{post_id}",
        json={"content": f"Updated via cron-mode {time.time()}"},
    )
    rq.raise_for_status()

    # Inspect the queue; the exact internal representation is an implementation
    # detail, but there should be some work queued rather than an immediate
    # synchronous purge.
    queue = _queue_status()
    assert isinstance(queue, dict)

    # Process the queue via the helper endpoint.
    run = _run_queue()
    assert run["ok"] is True

    # After processing, the queue should no longer block the purge; we don't
    # assert on exact queue internals here, only on the externally observable
    # cache behaviour below.

    # We should eventually observe a cache MISS again due to the queued purge.
    assert_cache_miss(url)

    # Reset cron-mode and queue so other tests see default synchronous behaviour.
    _set_cron_mode("force_off")
    _clear_queue()


def _set_purge_all_limit(value):
    """Set how many URLs one request may purge before it purges everything.

    Args:
        value (int): New value of vhp_varnish_max_posts_before_all.

    Returns:
        dict: The test API's answer, with the stored value.
    """
    r = requests.post(
        f"{API_BASE}/option",
        json={"name": "vhp_varnish_max_posts_before_all", "value": value},
    )
    r.raise_for_status()
    return r.json()


def test_cron_mode_queues_urls_past_the_synchronous_limit(fresh_post):
    """Check that cron-mode queues a save's URLs even past the purge-all limit.

    The limit bounds the PURGE requests one page load sends. A queued purge
    sends nothing during the page load, so the URLs go to the queue however
    many they are, and the queue's own cap (vhp_purge_queue_max_urls) is what
    turns a flood into a full purge.

    Args:
        fresh_post (tuple[int, str]): ID and URL of a newly published post.
    """
    _set_cron_mode("force_on")
    _clear_queue()
    # Any post save produces more than two URLs (permalink, feeds, REST...).
    _set_purge_all_limit(2)

    try:
        post_id, url = fresh_post

        rq = requests.put(
            f"{API_BASE}/post/{post_id}",
            json={"content": f"Past the limit in cron-mode {time.time()}"},
        )
        rq.raise_for_status()

        # The queue is written when the save request shuts down.
        queue = _queue_status()
        for _ in range(12):
            if queue["full"] or queue["urls"]:
                break
            time.sleep(0.5)
            queue = _queue_status()

        assert queue["full"] is False, (
            "cron-mode queued a full purge for one post save: the synchronous "
            "purge-all limit must not apply to queued purges"
        )
        assert len(queue["urls"]) > 2, queue
        post_path = urlparse(url).path.rstrip("/")
        assert any(
            urlparse(u).path.rstrip("/") == post_path for u in queue["urls"]
        ), f"post URL {post_path} missing from the queue: {queue['urls']}"
    finally:
        _set_purge_all_limit(50)
        _set_cron_mode("force_off")
        _clear_queue()


def test_cron_mode_tag_purge_queue_and_process(fresh_post):
    # Enable tag-based purging and cron-mode, and start with a clean queue.
    _set_cron_mode("force_on")
    _clear_queue()
    _enable_tags(True)

    post_id, url = fresh_post

    # Warm cache: MISS then HIT so we can observe invalidation.
    r0 = _head(url)
    assert _header(r0, "X-Cache") == "MISS"
    r1 = _head(url)
    assert _header(r1, "X-Cache") == "HIT"

    # Update the post to trigger tag-based purge (now queued instead of immediate).
    rq = requests.put(
        f"{API_BASE}/post/{post_id}",
        json={"content": f"Updated under tag-mode+cron {time.time()}"},
    )
    rq.raise_for_status()

    # Inspect the queue; when tags mode is enabled, we expect tag-based work
    # to be queued instead of an immediate PURGE, but the exact internal
    # structure is an implementation detail.
    queue = _queue_status()
    assert isinstance(queue, dict)

    # Process the queue and capture headers to ensure tag-based PURGE is used.
    run = _run_queue()
    assert run["ok"] is True
    headers_list = run.get("headers") or []
    assert any(
        isinstance(h, dict) and h.get("X-Purge-Method") == "tags" for h in headers_list
    ), "Expected at least one tag-based PURGE request when processing the queue"

    # Eventually the cached object should be invalidated and we see a MISS again.
    assert_cache_miss(url)

    # Reset environment for other tests.
    _enable_tags(False)
    _set_cron_mode("force_off")
    _clear_queue()
