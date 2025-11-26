# Crawl plan for https://baobacninhtv.vn/

## 1. Politeness and access rules
- `robots.txt` allows all paths but specifies `Crawl-delay: 10`, so any custom crawler should keep at least 10 seconds between successive requests per user agent/IP combination.
- The only sitemap entry is `https://baobacninhtv.vn/sitemap1.xml`, but the endpoint currently responds with the normal HTML shell (not XML). Do not rely on it for discovery; use the category API described below instead.
- Static assets sit on `res.baobacninhtv.vn` and `img.baobacninhtv.vn`. Only fetch them if you plan to download media; link harvesting does not require hitting those hosts.

## 2. Site structure highlights
- Pages are rendered by an ASP.NET/Blazor frontend. The initial HTML contains the first batch of posts per category and a `Load more` button that keeps requesting `https://baobacninhtv.vn/api/data/{category}/…` for pagination.
- Article URLs follow the pattern `/some-slug-postid431741.bbg`. The numeric `postid` suffix uniquely identifies content and is useful for deduplication.
- Category landing pages expose an element `<span id="category-code" class="d-none">...</span>` and a `button.news-relates-paginate-btn` with data attributes describing how the JS fetches more rows:
  - `data-page`: last loaded page index (initially `1` for the pre-rendered page).
  - `data-size`: page size (default `27`, but the API accepts larger values such as `60`).
  - `data-skip-id`: (optional) post ID used to prevent the featured story from reappearing in the stream.
  - `data-path`/`data-search`: only present on search result pages; for normal categories they are empty.
- Some microsites under `/bg2/…` (e.g. `bg2/dulichbg`) act as hubs that link to multiple sub-categories. The sub pages (such as `/bg2/dulichbg/mon-ngon`) still expose `#category-code` and the same API behavior.

## 3. Enumerating categories
1. Fetch the homepage (`/`) and scrape the desktop and mobile navigation bars (`.main-menu`, `.extra-menu`, `.main-menu-mobile`) for `<a>` elements whose `href` starts with a slug rather than `javascript:`. Top level slugs observed so far: `moi-nhat`, `chinh-tri`, `kinh-te`, `xa-hoi`, `doi-song`, `phap-luat`, `an-toan-giao-thong`, `van-hoa`, `suc-khoe`, `giao-duc`, `the-thao`, `the-gioi`, `nhip-song-tre`, `multimedia`, `videos`, `photo`, `bacgiang-emagazine`, `Infographics`, `podcast`, `quoc-phong`, `khoa-hoc-cong-nghe`, `bat-dong-san`, `dong-hanh-cung-doanh-nghiep-va-nguoi-lao-dong`, `tam-long-nhan-ai-chap-canh-uoc-mo`, `o-to-xe-may`, `khoa-hoc-cong-nghe`, etc.
2. Follow the `•••` dropdown plus footer blocks (`.bbg-footer-content`) to capture longer-tail categories such as `tu-hao-nguoi-bac-ninh`, `phong-su`, `theo-dong-su-kien`, `van-hoa-tac-gia-tac-pham`, `dat-va-nguoi-bac-ninh`, `sukien`, `mon-ngon`, `phong-tuc-tap-quan`, `tu-lieu-bac-ninh`, `/bg2/hoi-dong-nhan-dan`, `/bg2/cuoc-thi-khoanh-khac-di-san`, etc.
3. For each microsite under `/bg2/...` (example: `/bg2/dulichbg`), fetch the landing page and harvest its internal navigation (desktop + mobile). Treat every child link (e.g. `bg2/dulichbg/mon-ngon`, `bg2/dulichbg/dat-va-nguoi-bac-ninh`) as a category endpoint to crawl with the same API.
4. Optionally, persist the discovered slugs to a seed list so the crawler can be rerun without re-scraping each time. Re-run the discovery step periodically because the newsroom adds temporary sections.

## 4. Working with the category API
1. Request: `GET https://baobacninhtv.vn/api/data/{categoryId}/{sub_path?}?pageSize={N}&pageNumber={M}[&skipId={postId}]`
   - `categoryId`: the text inside `#category-code`. This matches the slug in most cases (e.g. `chinh-tri`, `xay-dung-dang`, `mon-ngon`, `moi-nhat`). Do not guess—always read it from the landing page because some hubs reuse the same template with different slugs.
   - `sub_path`: append only if the `Load more` button has a `data-path` value (currently only searches use `find`; categories leave it blank, so the URL becomes `api/data/{categoryId}/?…`).
   - `pageSize`: you can keep the default (`27`) or request a larger page (observed up to `60`). Larger values reduce HTTP calls but might increase the chance of timeouts; stay conservative if the server rate-limits.
   - `pageNumber`: start at `1` to fetch the first page. Increment by 1 until the response comes back empty.
   - `skipId`: replicate the value in `data-skip-id` if the button exposes one. Doing so prevents the featured article (already collected from the hero area) from re-entering the stream.
   - `param`: when `data-path="find"`, supply `&param={search term}` gathered from `data-search`.
2. Response: HTML fragment containing multiple `<div class="emagazine-item">…</div>` blocks. Extract `<a href="…">` values either with an HTML parser or regex that looks for `href="/...postid\d+\.bbg"`.
3. The API sometimes emits absolute URLs (e.g. `https://baobacninhtv.vn/...` in banners). Keep only links whose `href` matches the article pattern and whose host is `baobacninhtv.vn`.
4. Continue paging until the body is blank (`""`). The frontend removes the button when that happens; mirror that behavior by breaking the loop.

## 5. End-to-end crawling workflow
1. **Initialize**: log start time, load/resume your queue of category slugs, set up a datastore keyed by `postid`.
2. **Respect robots**: rate-limit all HTTP calls to 1 request / 10 seconds. Parallelization should only be used if you can coordinate the delay per worker.
3. **Discover categories** (weekly or before each run):
   - Fetch `/` and capture nav and footer links.
   - Follow each `/bg2/...` hub and parse its child menus.
   - Optionally include language variants (e.g. `en.baobacninhtv.vn`) if needed, but they may have different policies.
4. **Per-category crawl**:
   - Fetch the landing page to (a) capture hero links manually and (b) read `#category-code`, `data-size`, and `data-skip-id`.
   - Store all hero/featured `<a>` tags that already contain `postid`.
   - Invoke the API loop described in Section 4. Reuse the same `skipId` for the entire loop.
   - Parse each fragment, normalize the URL (`urljoin('https://baobacninhtv.vn', href)`), strip querystrings, and extract the numeric `postid` via `re.search(r'postid(\d+)\.bbg')`. Skip duplicates.
5. **Microsite handling**: For pages such as `bg2/dulichbg`, repeat step 4 on every child slug (`bg2/dulichbg/mon-ngon`, `bg2/dulichbg/phong-tuc-tap-quan`, etc.). These children expose their own `#category-code` (e.g. `mon-ngon`) so the API endpoint is still `api/data/mon-ngon/?…`.
6. **Validation**:
   - Spot-check a few article URLs per category by issuing a HEAD/GET request to ensure they return 200.
   - Log categories whose API returns empty on the first page—this usually signals a bad slug or a retired section.
7. **Output**: deduplicated list of article URLs (optionally with metadata such as publish time extracted from the HTML fragment’s `<p class="date …">` block).

## 6. Edge cases and tips
- Some category pages (e.g. `/bg2/dulichbg`) are purely curated landing pages without `#category-code`. Treat them as containers and crawl the linked child pages instead.
- The API response intermixes promotional banners. Filter anchors that do not contain `postid` or that point to other subdomains.
- When the loader button is missing entirely, fall back to crawling `<a>` tags from the static HTML on that page; it usually means the section only has a fixed set of curated stories.
- Because the API returns HTML, using an HTML parser (BeautifulSoup, lxml, etc.) is safer than regexes for production use. Still, the `postid` suffix provides a simple extraction heuristic.
- Store crawl checkpoints (last page per category, timestamp of newest story) so the next run can resume from the first page and stop as soon as you reach an already-seen `postid`.
- If you need metadata beyond URLs (title, summary, time), parse each card in the API response. The timestamp is wrapped inside `<p class="date datetimes-LastestNews …"><span class="m-r-5">HH:MM</span>|<span class="m-l-5">dd/mm/yyyy</span></p>`.
