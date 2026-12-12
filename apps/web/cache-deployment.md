# Website cache deployment

Apache serves canonical public HTML with `Cache-Control: public, max-age=60, s-maxage=300`. Generated bundles and transformed images under `/_astro/` use `public, max-age=31536000, immutable`. The Docker build reserves `/_astro/` for generated output. Configure mutable files such as `robots.txt`, `favicon.svg` and the sitemap separately if needed. Apache serves gzip for HTML and other text assets when the client supports it.

## Cloudflare rule

Create the rule in the staging zone or on the staging hostname first. Use its actual proxied hostname in the expression. This is the production expression.

```text
(http.host eq "jurica-montel.cz" and
 http.request.uri.path in {"/" "/alternator/" "/autoservis/" "/babybox/" "/cerpadla/" "/doprava/" "/fotovoltaika/" "/kamery/" "/kontakt/" "/plosiny/" "/zabezpeceni/"} and
 http.request.uri.query eq "" and
 (http.request.method eq "PURGE" or
  (http.request.method in {"GET" "HEAD"} and
   not any(http.request.headers.names[*] eq "authorization") and
   not any(http.request.headers.names[*] eq "cookie"))))
```

- Set **Cache eligibility** to **Eligible for cache**. The `PURGE` clause lets Cloudflare match its internal purge request. The anonymous `GET` and `HEAD` clause excludes credentials, and the exact path list excludes admin and API paths.
- Set **Edge TTL** to **Use cache-control header if present, bypass cache if not**, and **Browser TTL** to **Respect origin**. This uses the origin's 300-second shared lifetime even if the zone's fixed TTL override has a higher minimum. Leave status-code TTL overrides unset. Confirm Origin Cache Control is enabled and responses carrying `Set-Cookie` bypass the cache. Check that no later Cache Rule, Cache Response Rule, Worker, or zone/browser TTL setting overrides these policies. Check that generated assets pass through their origin `Cache-Control` header. [Cloudflare settings](https://developers.cloudflare.com/cache/how-to/cache-rules/settings/) · [Origin Cache Control](https://developers.cloudflare.com/cache/concepts/cache-control/)
- Use the default cache key and disable serving stale while revalidating for this rule. Review URL normalization, redirects, rewrites, and any other stale-serving features. Confirm HTTPS and the listed trailing-slash URLs are canonical. Keep slashless redirects and explicit `index.html` URLs outside the rule. Verify whether traffic populates variants of the default key, for example through `Origin`, forwarded headers, or method-override headers. Purge populated header variants through the API with the matching headers. [Cache keys](https://developers.cloudflare.com/cache/how-to/cache-keys/) · [Purge by URL](https://developers.cloudflare.com/cache/how-to/purge-cache/purge-by-single-file/)

## Release and rollback

1. Keep the previous release image and archive its `/_astro/` files. Include assets from every release still within the HTML freshness, stale-serving, or rollback window in the next deployment's `/_astro/` directory. For the Apache image, a release job can copy retained files out of the previous images with `docker cp` and build a derived image that overlays the merged asset directory at `/usr/local/apache2/htdocs/_astro/`. If an incoming filename already exists, compare the bytes before merging. Investigate any differing bytes at the same URL before publishing. Keep retained files through the longest applicable window, measured from retirement of the old HTML, and through any rollback that serves that HTML again.
2. Publish the combined assets before or atomically with the new HTML. During a rolling deployment, make the combined asset set available on every serving instance before switching any HTML. Request the new and previous asset URLs at origin and confirm both return 200. Wait until every origin serves the new release before purging.
3. Purge by exact URL for the canonical HTML paths in the rule, including the root and trailing slashes. Leave hashed assets in cache. Record the purge ID or dashboard event and verify the returned HTML and its asset references.
4. To roll back the cache policy, disable the rule, purge the same HTML URLs, and check that requests stop hitting the HTML cache. To roll back the release, restore the previous HTML while continuing to serve both asset sets, then purge the HTML URLs and verify the restored references. Retain assets from the withdrawn release while its HTML could still be open or cached.

## Validation

Run the probe from the repository root with Python 3 and curl. It uses anonymous GETs and reports status, content type, encoding, cache directives, Cloudflare status, Age, point of presence, and TTFB.

```sh
docker compose up --build -d
python measure-cache.py http://localhost:8080 --origin --check
python measure-cache.py https://STAGING_HOST > cache-before.jsonl
# Deploy and purge using the release steps above, then run:
python measure-cache.py https://STAGING_HOST --check > cache-after.jsonl
```

In staging, make a release that changes a generated asset and record one old URL from cached HTML. After the release and purge, save the new HTML reference and the 200 status for both asset URLs, including a direct-origin check for the old asset. Verify a cold GET after purge and subsequent hits for all four probed pages. Check a late hit or expiry against the 300-second edge policy. With a warm cache, repeat staging requests with `Cookie` and `Authorization` separately and verify neither hits the anonymous cache. Also check a slashless redirect, a query-string variant, a missing URL, and any route that issues a session cookie. Save the deployed rule settings with the results. Once staging passes, repeat against production and take several samples before and after a purge from the same client and Cloudflare location. Curl timings include connection setup, so use headers to establish cache behavior.

### Production baseline

Sampled on 2026-12-12 at Cloudflare ZRH. Each page had three GETs, all `DYNAMIC`, with no `Age` or `Cache-Control` and with gzip. TTFB in milliseconds was 138.3–199.6 for `/`, 102.2–117.8 for `/babybox/`, 95.3–126.2 for `/autoservis/`, and 85.6–122.9 for `/fotovoltaika/`. The sampled CSS and WebP were `HIT` at 76.9 and 104.5 ms, and the JavaScript was `REVALIDATED` at 168.0 ms. All three had `max-age=86400` and no `Age` header.
