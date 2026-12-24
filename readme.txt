= Proxy Cache Purge =
Contributors: Ipstenu, mikeschroder, techpriester, danielbachhuber, dvershinin
Tags: proxy, purge, cache, varnish, nginx
Requires at least: 5.0
Tested up to: 7.2
Stable tag: 5.13.1
Requires PHP: 7.4
License: Apache License 2.0
License URI: https://www.apache.org/licenses/LICENSE-2.0

Automatically empty proxy cached content when your site is modified.

== Description ==

<strong>This plugin <em>does not</em> install nor configure a cache proxy. It acts as an interface with such services.</strong>

One common method of caching content for websites is via the use of reverse proxy caching. Common examples of this are <a href="https://www.varnish-cache.org/">Varnish</a> and <a href="https://www.nginx.org/">NGINX</a>. These systems allow a website to update content and have the visitor's experience cached without the need for complex plugins storing the files locally and using up a user's disk space.

A reverse proxy cache is installed in front of a server and reviews requests. If the page being requested is already cached, it delivers the cached content. Otherwise it generates the page and the cache on demand.

<strong>The Proxy Cache Purge plugin sends a request to delete (aka flush) the cached data of a page or post every time it's modified.</strong>

= How It Works =

When content on a site is updated by WordPress, the plugin reaches out to the proxy cache service with the URL of the page, requesting the cache be deleted.

Not all pages are deleted from the cache on every change. For example, when a post, page, or custom post type is edited, or a new comment is added, <em>only</em> the following pages will purge:

* The front page
* The post/page edited
* Any categories, tags, and/or custom taxonomies associated with the page
* Related feeds
* Associated JSON API pages

In addition, your <em>entire</em> cache will be deleted on the following actions:

* Changing themes
* Pressing the <strong>Empty Cache</strong> button on the toolbar

Plugins can hook into the purge actions as well, to filter their own events to trigger a purge.

On a multisite network using subfolders, only <strong>network admins</strong> can purge the main site.

= Keep Your Cache Warm =

Purging is only half the story. Once Proxy Cache Purge empties a page, the cache for that URL is gone, so the next visitor triggers a full uncached render and waits for it. On busy sites this "cache stampede" shows up as slow pages right after every update.

<a href="https://www.getpagespeed.com/cacheability-pro?ref=vhp-readme">Cacheability Pro</a> is a companion plugin that closes that gap: it automatically re-warms purged URLs in the background so visitors keep hitting fast, cached responses, and it tunes your cache headers so more of your pages stay cacheable in the first place. Proxy Cache Purge handles invalidation; Cacheability Pro handles everything around it.

= Monitor Your Cache =

Proxy Cache Purge keeps your cache fresh, but how often is it actually being hit? If you run your own Varnish or NGINX server, <a href="https://amplify.getpagespeed.com/varnish-monitoring?ref=vhp-amplify-readme">GetPageSpeed Amplify</a> shows your cache hit rate, request volume, and backend health over time, with a free tier. Proxy Cache Purge handles invalidation; Amplify shows you whether the cache is doing its job.

= Development Mode =

If you're working on a site and need to turn off caching in one of two ways:

1. Add `define( 'VHP_DEVMODE', true );` to your `wp-config.php` file
2. Go to Proxy Cache -> Settings and enable Debug Mode for 24 hours at a time

That will break cache on page loads. It is _not_ recommended for production!

= Cache Tags (BETA) =

As of version 5.4.0, Proxy Cache Purge includes an **optional Cache Tags / Surrogate Keys purge mode**. This feature is marked as **BETA** and is disabled by default.

When enabled, the plugin:

* Adds cache-tag headers to WordPress responses (for example, tagging pages by post ID, post type, taxonomy terms, author, and archives).
* Uses tag-based purges instead of individual URL purges when content is updated, which can reduce purge traffic and improve consistency on complex sites.

Requirements:

* A proxy cache that supports Cache Tags / Surrogate Keys and advertises this via standard `Surrogate-Capability` headers (for example, `Surrogate-Capability: vhp="Surrogate/1.0 tags/1"`).

How to enable:

* Go to **Proxy Cache → Settings → Purge Method** and check **“Use Cache Tags (Surrogate Keys)”**. The checkbox is only enabled when your cache tells WordPress it supports tags (or when you explicitly enable it via a define).
* Alternatively, you can force-enable or force-disable detection via `wp-config.php`:

<code>
define( 'VHP_VARNISH_TAGS', true );  // Force treat cache as tag-capable
define( 'VHP_VARNISH_TAGS', false ); // Force treat cache as not tag-capable
</code>

Because this feature depends on your cache configuration, it is recommended that you test it carefully in staging before enabling it on production.

= Background Purging with WP-Cron =

On busy sites, sending many PURGE requests directly from admin requests can slow things down. When you define `DISABLE_WP_CRON` as `true` in `wp-config.php` (because you are running a real system cron that calls `wp-cron.php`), Proxy Cache Purge automatically switches to an asynchronous mode:

* Purge requests (both URL-based and tag-based, when Cache Tags are enabled) are collected into a small per-site queue.
* The queue is processed by WP-Cron in the background, keeping your admin and content-editing actions responsive even when many URLs or tags must be invalidated.

Object-cache purges (the "Purge Database Cache" option) remain synchronous and are not affected by this behaviour. The Proxy Cache settings page and Site Health integration expose basic queue status so you can verify that background purging is healthy; if the queue appears large or very old, check that your system cron is correctly invoking WordPress cron.

<strong>Important: Cron Frequency and Cache Freshness</strong>

When using background purging, the frequency of your system cron determines how quickly cache invalidations are processed. The longer the interval between cron runs, the longer visitors may see stale content after updates.

For minimal stale content, run your system cron every minute:

<code>
* * * * * /usr/bin/php /var/www/html/wp-cron.php
</code>

If you can tolerate slightly longer delays, every 2-5 minutes is also acceptable. However, running cron less frequently (e.g., every 15 minutes) means cache purges may be delayed by that amount after content changes.

<strong>Note:</strong> Scheduled posts are handled specially. When a scheduled post is published via WP-Cron, the cache is purged synchronously within the same cron run, ensuring immediate cache invalidation without waiting for the next cron execution.

For detailed instructions on setting up a proper Linux-based WordPress cron, see: <a href="https://www.getpagespeed.com/web-apps/wordpress/wordpress-cron-optimization">WordPress Cron Optimization</a>.

<strong>Disabling Background Purging</strong>

If you have `DISABLE_WP_CRON` defined but do not want background purging (for example, on low-traffic sites where immediate purges are preferred), you can force-disable cron-based purging by adding this to your `wp-config.php`:

<code>
define( 'VHP_DISABLE_CRON_PURGING', true );
</code>

With this constant set, all cache purges will execute immediately during the request, regardless of the `DISABLE_WP_CRON` setting.

== WP-CLI ==

<strong>Purge</strong>

Purge commands let you empty the cache.

* `wp varnish purge` - Flush the entire site cache (equivalent to clicking "Empty Cache" in admin)
* `wp varnish purge --all` - Explicitly flush the entire site cache
* `wp varnish purge <url>` - Flush cache for a specific URL and all content below it (wildcard)
* `wp varnish purge <url> --url-only` - Flush cache for only the exact URL specified (no wildcard)
* `wp varnish purge --tag=<tag>` - Flush cache by tag (requires Cache Tags mode to be enabled)
* `wp varnish purge --sitemaps` - Flush the XML sitemaps only (requires Yoast SEO sitemaps)

Examples:

* `wp varnish purge` - Purge entire site
* `wp varnish purge --all` - Same as above, more explicit
* `wp varnish purge https://example.com/hello-world/` - Purge this URL and everything below it
* `wp varnish purge https://example.com/hello-world/ --url-only` - Purge only this exact URL
* `wp varnish purge https://example.com/wp-content/themes/ --wildcard` - Purge all theme files
* `wp varnish purge --tag=p-123` - Purge all pages tagged with post ID 123
* `wp varnish purge --tag=pt-post` - Purge all cached pages of post type "post"

<strong>Debug</strong>

Debugging can help you figure out why your cache isn't working as well as it could. The default is for your home page, but you can pass any URL on your domain.

* `wp varnish debug [<url>]`

Available parameters:

* `[--include-headers]` --  Include headers in debug check output
* `[--include-grep]` -- Grep active theme and plugin directories for common issues

<strong>DevMode</strong>

Development mode allows you to disable the cache, temporarily.

* `wp varnish devmode [<activate|deactivate|toggle>]` - Change development mode state

<strong>Async purge queue (cron-mode)</strong>

When you define `DISABLE_WP_CRON` as `true` and run a real system cron for WordPress, Proxy Cache Purge can move heavy purge work into a small background queue that is processed by WP‑Cron.

You can inspect and manage that queue via WP‑CLI:

* `wp varnish queue status` – show whether cron-mode is active, if a full purge is queued, counts of queued URLs/tags, and the last queue run time.
* `wp varnish queue process` – process any items currently in the queue (useful to run after deploys or cache‑sensitive operations).
* `wp varnish queue clear` – clear the queue without sending any PURGE requests.

These commands do not replace your normal WordPress cron (you still need a cron entry that calls `wp cron event run --due-now` or hits `wp-cron.php`), but they give you a simple operational handle when using cron‑mode.

= Understanding Purge Behavior =

There are different types of cache purges, and they behave differently:

**Manual Purges (Admin Bar)**

* **"Purge Cache (All Pages)"** – Sends a single regex purge request to invalidate the entire cache. Always executes immediately.
* **"Purge Cache (this page)"** – Purges only the exact URL you're viewing. Always executes immediately.

Manual purges are always immediate, even when background cron-mode is enabled. This is intentional: when you click a button, you expect immediate results.

**Automatic Purges (Post Save/Update)**

When you save or update a post, the plugin automatically purges:

* The post's URL
* The homepage
* Category archive pages
* Tag archive pages
* Author archive page
* Date-based archives
* RSS feeds
* Related REST API endpoints

This can be 20-50+ URLs depending on your site structure. When cron-mode is enabled, these automatic purges are queued and processed in the background to avoid slowing down the post editor.

**Key Difference**

| Action | URLs Purged | Uses Cron Queue? |
|--------|-------------|------------------|
| "Purge Cache (All Pages)" | 1 (regex) | No – always immediate |
| "Purge Cache (this page)" | 1 | No – always immediate |
| Post save/update | 20-50+ | Yes (if cron-mode enabled) |

If you need to immediately purge all URLs related to a specific post (not just the post URL), save the post – the automatic purge will handle all related URLs.

== Installation ==

No special instructions apply.

If you have a 3rd party proxy service (such as Sucuri or Cloudflare) you will need to add an IP address on the <em>Proxy Cache -> Settings</em> page. Alternatively you can add a define to your `wp-config.php` file: `define('VHP_VARNISH_IP','123.45.67.89');`

When using NGINX based proxies, your IP will likely be `localhost`.

= Requirements =

* Pretty Permalinks enabled
* A server based proxy cache service (such as Varnish or NGINX)

== Frequently Asked Questions ==

**Please report all issues in the [support forums](https://wordpress.org/support/plugin/varnish-http-purge)**

If you have code patches, [pull requests are welcome](https://github.com/dvershinin/varnish-http-purge).

= Don't you work at DreamHost? Is this Official or DreamHost only? =

This plugin was originally adopted and updated for DreamHost's DreamPress server, however it is not (and never has been) for DreamHost _only_.

I worked at DreamHost from 2012 to 2022, and have maintained the plugin since around 2014 or so.

As of October 2023, this plugin is _NO LONGER_ installed by default on DreamPress.

Today, the plugin is maintained by [GetPageSpeed](https://www.getpagespeed.com/), with a focus on advanced NGINX and proxy caching deployments and strong compatibility with the [NGINX cache-purge module](https://nginx-extras.getpagespeed.com/modules/cache-purge/) from the [NGINX Extras](https://nginx-extras.getpagespeed.com/) collection.

= Is this plugin caching my data? =

No. This plugin tells your cache system when content is updated, and to delete the cached data at that time.

= Why doesn't the plugin automatically delete the whole cache? =

Speed and stability. Emptying too much of a cache on every change can slow a server down. This plugin does its best to determine what needs to be deleted and when, while providing hooks for developers to use as necessary.

= How many cached files are deleted when a post is updated? =

It depends on the post, but in general the tool will delete cached content for:

1. The post name
2. The front page of the site
3. All first pages of related tags/categories
4. The JSON API pages
5. All related RSS feeds
6. The XML sitemaps that list the post (when Yoast SEO serves your sitemaps)

= Are my XML sitemaps purged too? =

Yes, when Yoast SEO serves them. Publishing, updating, unpublishing or deleting a published post purges the sitemap index, the sitemap of that post type and the sitemaps of the taxonomies the post belongs to. Editing a category or tag purges its taxonomy sitemap, and user changes purge the author sitemap. Saving a draft purges nothing, because drafts are not listed in sitemaps.

This means you can let your proxy cache sitemaps for a long time (a day or more) without search engines seeing a stale list. Sitemap purges are separate from the 50 URL limit described below, and they follow Background Purging when it is enabled.

Developers: turn the feature off with `define( 'VHP_DISABLE_SITEMAP_PURGE', true );` or the `vhp_purge_sitemaps` filter, and add or remove sitemap URLs with the `vhp_sitemap_purge_urls` filter. A sitemap plugin that uses the same URLs as Yoast SEO (`sitemap_index.xml`, `post-sitemap.xml`) can opt in by returning true from `vhp_purge_sitemaps`.

= Is there a limit to how many pages I can purge at once? =

Not really, but in order to prevent your site from crashing by running the same checks over and over, if you try to purge more than 50 URLs at once, the plugin will do a full purge. With Background (cron) purging the URLs are queued instead, and only the queue's own cap (1,000 URLs) leads to a full purge. Normally this never happens, but there are some plugins that hook into the options to add more pages to purge on an update.

You can change this value in your settings, or via the define VHP_VARNISH_MAXPOSTS in your `wp-config.php` file.

Keep in mind, the count of 50 <em>does not</em> include category/tags, API, or RSS pages. It's just the sheer number of individual posts/pages you're trying to purge at once.

= Can I prevent purges for drafts or other post statuses? =

Yes. If your environment doesn't cache logged-in users and you want to avoid purge noise from autosaves/drafts, you can exclude specific statuses network‑wide via `wp-config.php` (multisite‑friendly).

Add a define to exclude drafts:

<code>
define( 'VHP_EXCLUDED_POST_STATUSES', 'draft' );
</code>

Exclude multiple statuses (comma‑separated):

<code>
define( 'VHP_EXCLUDED_POST_STATUSES', 'draft,pending' );
</code>

Or pass an array:

<code>
define( 'VHP_EXCLUDED_POST_STATUSES', array( 'draft', 'pending' ) );
</code>

Developers can also use a filter to adjust the valid statuses programmatically:

<code>
add_filter( 'varnish_http_purge_valid_post_statuses', function( $statuses, $post_id ) {
    return array_diff( $statuses, array( 'draft' ) );
}, 10, 2 );
</code>

By default, the plugin considers these statuses for purge URL generation: `publish`, `private`, `trash`, `pending`, `draft`.

= Can I delete the entire cache? =

Yes. Click the 'Empty Cache' button on the "Right Now" Dashboard (see the screenshot if you can't find it). There's also an "Empty Cache" button on the admin toolbar.

If you don't see a button, then your account doesn't have the appropriate permissions. Only administrators can empty the entire cache. In the case of a subfolder multisite network, only the <em>network</em> admins can empty the cache for the primary site.

= Will the plugin delete my cache when I edit files on the server? =

No. WordPress can't detect those file changes so it can't tell your cache what to do. You will need to use the Empty Cache buttons when you're done editing your code.

= Does every WordPress plugin and theme work with a proxy cache? =

No. Some of them have behaviours that cause them not to cache, either by accident or design. It's incredibly hard to debug those, since many of the related issues are contextual (like _if_ you save a page with a special setting). I've done my best to flag everything as possible issues with the debugger.

= I'm a developer, can I tell your cache to empty in my plugin/theme? =

Yes. [Full documentation can be found on Custom Filters in the wiki](https://github.com/dvershinin/varnish-http-purge/wiki/Custom-Filters).

= Can I turn off caching? =

Not permanently, and remember that this plugin is not actually caching your content.

You can use development mode to have WordPress attempt to tell your proxy service not to serve cached content, but the content will still be cached by the service.

There are three ways to do this:

1. Choose 'Pause Cache (24hrs)' from the Cache dropdown menu in your toolbar
2. Go to Proxy Cache -> Settings and enable development mode
3. Add `define( 'VHP_DEVMODE', true );` to your `wp-config.php` file.

The first two options will enable development mode for 24 hours. If you're working on long term development, you should use the define.

It is _not_ recommended you use development mode on production sites for extended periods of time, as it _will_ slow your site down and lose all the benefits of caching in the first place.

= Why is the restart cache button missing? =

If you've disabled caching via the define, then you cannot restart cache via the plugin. You would need to change  `define( 'VHP_DEVMODE', true );` to  `define( 'VHP_DEVMODE', false );` in your `wp-config.php` file.

= Why don't I have access to development mode? =

Due to the damage this can cause a site, access is limited to admins only. In the case of a multisite network, only <em>Network Admins</em> can disable caching and they must do so via `wp-config.php` for security.

= Why do I still see cached content in development mode? =

While development mode is on, your server will continue to cache content but the plugin will tell WordPress not to use the cached content. That means files that exist outside of WordPress (like CSS or images) _may_ serve cached content.

The plugin does its best to add a No Cache parameter to javascript and CSS, however if a theme or plugin _doesn't_ use proper WordPress enqueues, then their cached content will be shown.

= Why can I still flush cache while in development mode? =

Because the server is still caching content.

The plugin provides a way to flush the cache for those pages, as well as anything not included in WordPress, for your convenience.

= How can I tell if everything's caching? =

From your WordPress Dashboard, go to <em>Proxy Cache > Check Caching</em>. There, a page will auto-scan your front page and report back any issues found. This includes any known problematic plugins. You can use it to scan any URL on your domain.

= Why is nothing caching when I use PageSpeed? =

PageSpeed likes to put in Caching headers to say <em>not</em> to cache. To fix this, you need to put this in your `.htaccess` section for PageSpeed: `ModPagespeedModifyCachingHeaders off`

If you're using nginx, it's `pagespeed ModifyCachingHeaders off;`

= Why aren't my changes showing when I use CloudFlare or another proxy? =

When you use CloudFlare or any other similar service, you've put a proxy in front of the server's proxy. In general this isn't a bad thing, though it can introduce some network latency (that means your site may run slower because it has to go through multiple layers to get to the content). The problem arises when WordPress tries to send the purge request to your domain name and, with a proxy, that means the proxy service and not your website.

On single-site, you can edit this via the <em>Proxy Cache > Check Caching</em> page. On Multisite, you'll need to add the following to your wp-config.php file: `define('VHP_VARNISH_IP','123.45.67.89');`

Replace `123.45.67.89` with the IP of your <em>Proxy Cache Server</em> (_not_ CloudFlare). **DO NOT** put http in this define. If you're on nginx, you'll want to use `localhost` instead of an IP address.

If you want to use WP-CLI, you can set an option in the database. This will not take precedence over the define, and exists for people who want to use automation tools: `wp option update vhp_varnish_ip 123.45.67.89`

= Why are my posts timing out/not showing when I'm using CloudFlare? =

This is usually related to CloudFlare's APO setup.

I have an open ticket with CloudFlare trying to debug this, but basically whatever they're doing with APO doesn't 'like' the flush command and times out (or crashes).

= Why do I get a 503 or 504 error on every post update? =

Your IP address is incorrect. Check the IP of your server and then the setting for your proxy cache IP. If they're _not_ the same, that's likely why.

= How do I find the right IP address? =

Your proxy IP must be one of the IPs that the service is listening on. If you use multiple IPs, or if you've customized your ACLs, you'll need to pick one that doesn't conflict with your other settings.

For example, if you have a Varnish based cache and it's listening on a public and private IP, you'll want to pick the private. On the other hand, if you told Varnish to listen on 0.0.0.0 (i.e. "listen on every interface you can") you would need to check what IP you set your purge ACL to allow (commonly 127.0.0.1 aka localhost), and use that (i.e. 127.0.0.1).

If your web host set up your service, check their documentation.

= What if I have multiple proxy cache IPs? =

You may enter them, separated by a comma, on the settings page.

= What version of Varnish is supported? =

So far this plugin has been reported to successfully function on Varnish v2 through v6.5.

= Does this work with NGINX caching? =

Yes. Set the cache backend to NGINX via the settings page (<em>Proxy Cache > Settings > Cache Backend</em>) or add this to your wp-config.php:

<code>define( 'VHP_PURGE_BACKEND', 'nginx' );</code>

When set to NGINX, the plugin uses a literal `*` wildcard instead of Varnish's `.*` regex pattern, which is what the NGINX cache-purge module expects. You should also set your Proxy Cache IP to `localhost`.

= What should my cache rules be? =

This is a question beyond the support of this plugin. I do not have the resources available to offer any configuration help. Here are some basic gotchas to be aware of:

* To empty any cached data, the service will need to respect the PURGE command
* Not all cache services set up PURGE by default
* When flushing the whole cache with Varnish backend, the plugin sends a PURGE command of <code>/.*</code> and sets the `X-Purge-Method` header to `regex`
* When using NGINX backend, it sends <code>/*</code> instead (literal wildcard)
* NGINX expects the IP address to be 'localhost'

= How do I pass a Varnish control key or auth header? =

Some providers require a control key, token, or Authorization header to accept PURGE requests. You can set a header name and value via the settings page or via the following constant:
<code>
define( 'VHP_VARNISH_EXTRA_PURGE_HEADER', 'X-Control-Key: YOUR_CONTROL_KEY_HERE' );
</code>

Alternatively, you can inject any required header via a filter.

1. Set where PURGE requests should be sent (host:port, no scheme):

<code>
define( 'VHP_VARNISH_IP', 'varnish.example.com:6081' );
</code>

2. Add your control key/auth header via a small MU plugin so it loads on every request. Create <code>wp-content/mu-plugins/varnish-purge-auth.php</code> with:

<code>
<?php
add_filter( 'varnish_http_purge_headers', function( $headers ) {
    // Example: provider expects a custom key header
    $headers['X-Control-Key'] = 'YOUR_CONTROL_KEY_HERE';

    // Or use Authorization headers:
    // $headers['Authorization'] = 'Basic ' . base64_encode( 'username:password' );
    // $headers['Authorization'] = 'Bearer ' . 'YOUR_TOKEN_HERE';

    return $headers;
} );
</code>

If your provider requires HTTPS for the purge endpoint, force the schema:

<code>
add_filter( 'varnish_http_purge_schema', function() { return 'https://'; } );
</code>

Important: This plugin sends HTTP PURGE requests to your cache service. It does not use the Varnish management interface (varnishadm/secret on port 6082).

= How can I see what the plugin is sending to the cache service? =

Yes _IF_ the service has an interface. Sadly NGINX does not. [Detailed directions can be found on the debugging section on GitHub](https://github.com/dvershinin/varnish-http-purge/wiki). Bear in mind, these interfaces tend to be command-line only.

= Caching is detected but cannot be confirmed. What does that mean? =

It means that somewhere your server's headers aren't returning the data the plugin needs to see, in order to determine if the cache is working. The most common cause is that your server isn't returning the `X-Varnish` header or the `Age` header.

= I have renamed X-Varnish header for security reasons and Site Health Check says no cache service =

You can use <code>varnish_http_purge_x_varnish_header_name</code> filter to customize this header name, like below to resolve this:

<code>
function change_varnish_header( $default_header ) {
    return 'My-Custom-Header'; // Replace with the desired header
}
add_filter( 'varnish_http_purge_x_varnish_header_name', 'change_varnish_header' );
</code>

== Upgrade Notice ==

= 5.13.1 =
Background (cron) purging no longer turns one post save into a full cache purge.

= 5.13.0 =
XML sitemaps from Yoast SEO are now purged when their content changes, so your proxy can cache them for a day or longer. Adds `wp varnish purge --sitemaps`.

= 5.11.1 =
Security fix: the manual per-page purge action now only ever purges URLs on your own site and requires a capability in addition to the nonce. This closes a low-severity, authenticated SSRF (a blind internal-host reachability probe). Recommended for all sites that grant Author-level or multi-author access.

= 5.11.0 =
Cron-mode (async purge queue) is no longer auto-enabled when `DISABLE_WP_CRON` is defined. If your site relied on that behaviour and you want to keep the async queue, add `define( 'VHP_ENABLE_CRON_PURGING', true );` to wp-config.php, or enable the option in the plugin settings. Most sites running system cron will be unaffected — synchronous purges are faster and avoid the stuck-queue class of bugs this release fixes.

== Changelog ==

= 5.13.1 (2026-12) =
* Fix: With Background (cron) purging, saving a post that produced 50 or more URLs queued a full purge, so one edit could empty the whole cache. Queued purges now always keep the individual URLs. The "Maximum Individual URLs before Full Purge" limit applies to purges sent during the request; the queue's own cap (1,000 URLs, `vhp_purge_queue_max_urls` filter) still turns a flood into a full purge.
* Fix: Stray closing tag in the "Maximum Individual URLs before Full Purge" settings help.
* Dev: `make clean` removes only the test stack's own Docker volumes.

= 5.13.0 (2026-11) =
* New: XML sitemaps are purged when the content they list changes (Yoast SEO). Publishing, updating, unpublishing or deleting a published post purges the sitemap index, the post type sitemap and the sitemaps of the post's taxonomies; term and user changes purge the taxonomy and author sitemaps; saving a draft purges nothing. Sitemaps can now be cached for a day or longer without going stale. Paginated sitemaps are purged with one wildcard request. Sitemap purges do not count toward the 50 URL full-purge limit and work in Cache Tags mode and with Background Purging.
* New: `wp varnish purge --sitemaps` purges every XML sitemap.
* New: `vhp_purge_sitemaps`, `vhp_sitemap_purge_urls` and `vhp_sitemap_entries_per_page` filters, and the `VHP_DISABLE_SITEMAP_PURGE` constant.
* New: Every PURGE response is assessed against the `Cache-Purge-Result` contract of nginx-module-cache-purge 2.6.1+. A tag purge counts as confirmed only when the endpoint reports the `tags` operation; a different operation is recorded as a mismatch and surfaced in the debug page and Site Health, because HTTP 200 alone never proves that tagged pages were invalidated.
* New: `vhp_purge_result` action with the assessment of each PURGE response, and `vhp_purge_hosts` filter to add or replace PURGE targets.
* Dev: Docker test harness gained an nginx + nginx-module-cache-purge arm (`tests/nginx`) so the plugin is proven against real nginx tag purges, not only Varnish.

= 5.12.3 (2026-08) =
* Fix: Multipage posts now purge every numbered page. 5.12.1 covered pages 2..N by asking the proxy for a wildcard purge of the post URL, which did not invalidate them on the reporter's setup. The plugin now purges the real page URLs (/your-post/2, /your-post/3, ...) with the same ordinary PURGE requests that already work for page 1, so it no longer depends on the proxy handling wildcards. Reported by @didierjm.

= 5.12.2 (2026-08) =
* Fix: "max-age=0" is no longer a Site Health error when the response proves a shared cache is serving the page. Proxies that consume "s-maxage" and strip it from the response used to make correctly cached sites look broken; cache hit indicators now downgrade the finding to a warning. Reported by @davidkoster89.

= 5.12.1 (2026-07) =
* Fix: Updating multipage posts now purges every numbered page instead of only page 1.

= 5.12.0 (2026-06) =
* Change: The GetPageSpeed Amplify recommendation links (readme + Check Caching results) now point to the dedicated Varnish monitoring landing page for a more relevant first impression.

= 5.11.1 (2026-06) =
* Security: The manual "Purge Cache (This Page)" action (`vhp_flush_do`) now only purges URLs on this site's own host, and requires a capability (filter: `vhp_manual_purge_capability`, default `edit_published_posts`) in addition to the nonce. Previously a low-privileged user could reuse the purge nonce to point the server's outbound PURGE request at an arbitrary host - a blind SSRF reachability oracle. Reported privately by Austin Ginder.

= 5.11.0 (2026-06) =
* Fix: Async purge queue self-heals from the stuck full-queue state where `vhp_process_purge_queue` was silently never re-scheduled. Watchdog re-arms a ghost event when the queue is non-empty and `vhp_varnish_last_queue_run` is older than 5 minutes.
* Fix: `enqueue_urls()` now ensures the cron event is scheduled even when a full purge is already queued.
* Change: Cron-mode default flipped. `DISABLE_WP_CRON` no longer auto-enables async purging — opt in via `VHP_ENABLE_CRON_PURGING`, the `vhp_varnish_cron_purging` site option, or the `vhp_purge_use_cron` filter.
* New: `VHP_ENABLE_CRON_PURGING` constant and `vhp_purge_queue_watchdog_seconds` filter.

= 5.10.0 (2026-05) =
* New: Recommendation for GetPageSpeed Amplify cache monitoring (readme + Check Caching results).

= 5.9.2 (2026-05) =
* Fix: Corrected @param/@return docblock types on purge_post(), purge_url(), and related methods so they match the values actually passed and returned, removing false IDE and static-analysis warnings (reported by Sjoerd Boerrigter). No runtime behavior changes.
* New: CI lints PHPDoc parameter/return types against WordPress function signatures to catch docblock drift automatically.

= 5.9.1 (2026-05) =
* Update: Tested up to WordPress 7.0
* Update: `Requires PHP` bumped from 5.6 to 7.4 to match WordPress 7.0's PHP floor. Sites on PHP < 7.4 will not see this update.

= 5.8.1 (2026-03) =
* New: Regex purge URLs for category, tag, and blog listing pages to properly invalidate paginated archive pages (e.g., /category/news/page/2)

= 5.7.0 (2026-02) =
* New: Detection of "Vary: Accept" header which causes severe cache fragmentation.
* New: Contextual Cacheability Pro recommendations in cache diagnostics, post-purge messages, plugin action links, admin menu, E2E test results, and Site Health.

= 5.6.4 (2026-01) =
* New: Added `VHP_DISABLE_CRON_PURGING` constant to force-disable background purging even when `DISABLE_WP_CRON` is enabled. Useful for low-traffic sites that use external cron but prefer immediate cache purges.

= 5.6.3 (2026-01) =
* Fix: Manual cache purge actions now execute immediately regardless of WP-Cron mode. Previously, "Purge Cache All Pages" and "Purge This Page" were queued when DISABLE_WP_CRON was enabled.

= 5.6.2 (2026-01) =
* Fix: Cacheability Pro recommendation moved to dismissable admin notice

= 5.6.0 (2026-01) =
* New: Added recommendation for Cacheability Pro cache warming plugin on settings page.

= 5.5.3 (2025-12) =
* New: End-to-End Cache Test in "Check Caching" admin page - a comprehensive 7-step test that verifies both caching AND purging work correctly, without relying on header detection heuristics.
* Fix: Header Analysis tab now stays active after running a URL scan.
* Fix: Removed duplicate introductory text in Header Analysis tab.

= 5.5.2 (2025-12) =
* Fix: Removed development files from WordPress.org distribution.
* Fix: Added concurrency control to CI workflows to prevent SVN deploy race conditions.

= 5.5.1 (2025-12) =
* New: WP-CLI `--all` flag for explicit full site cache purge.
* New: WP-CLI `--url-only` flag to purge exact URL without wildcard matching.
* New: WP-CLI `--tag=<tag>` option for tag-based cache purging (requires Cache Tags mode).
* Doc: Fixed WP-CLI documentation – `wp varnish purge` correctly documented as full site purge.
* Doc: Fixed "WP CLI" typo to "WP-CLI".
* Dev: Added PHPCS/PHPStan linting infrastructure and GitHub Actions CI.
* Dev: New pytest coverage for WP-CLI purge command variants.

= 5.5.0 (2025-12) =
* Fix: Scheduled posts now properly purge cache when auto-published via WP-Cron. Previously, purges were queued but not processed until the next cron run, leaving stale content.
* New: Added `transition_post_status` hook to handle future → publish transitions synchronously, ensuring immediate cache invalidation for scheduled posts.
* New: Shortlink URLs (`?p=XXX`) are now purged when scheduled posts publish, clearing any cached 404 responses.
* Doc: Added guidance on cron frequency for background purging mode – recommends every-minute cron for minimal stale content.
* Dev: New pytest coverage for scheduled post publishing via WP-Cron.

= 5.4.0 (2025-12) =
* New (BETA): Optional Cache Tags / Surrogate Key purge mode, controlled via the "Use Cache Tags" setting.
* New (BETA): Tag-mode enablement based on standard Surrogate-Capability headers from surrogates (Edge Architecture spec) or the `VHP_VARNISH_TAGS` wp-config define.
* New: Admin UI improvements – properly associated labels for checkboxes and clearer explanatory copy.
* Dev: Test VCL and pytest stack updated to cover tag-based purging behaviour.

= 5.3.0 (2025-09) =
* New: `VHP_EXCLUDED_POST_STATUSES` define to exclude statuses (e.g. drafts) from purge triggers.
* New: `varnish_http_purge_valid_post_statuses` filter to customize statuses programmatically.
* Fix: REST URL generation for tags and custom taxonomies; respect `rest_base` and use term IDs.
* Fix: Avoid booleans in generated URL lists for REST entries.
* Fix: Correct WP version check (pre-4.7 only) for deactivation logic.
* Fix: Correct per-host IP loop in purge header filtering.
* Fix: Properly strip query strings when deduplicating purge URLs.
* Fix: Debugger `wp_remote_get` args and header checks (Via header scalar/array).
* Polish: Typo fix in DevMode settings message.

= 5.2.2 (2024-08) =
* Fix: Warning / Notices resolved.

= 5.2.1 (2024-01) =
* New: Allow custom X-Varnish header name.

= 5.2.0 (2023-07) =
* Fix: Debug if Via headers are an array.

== Screenshots ==

1. Purge button on Right Now (Dashboard Admin)
2. Toolbar menu (with cache enabled)
3. Toolbar menu (with cache disabled)
4. Scanner results
5. Change Proxy IP address
6. Activate Dev Mode
7. Dev Mode Warning (24 hour notice)
