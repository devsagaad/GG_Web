# Grid and Glint

The studio site. `grid-and-glint-website/` is the static reference build; it is
mirrored into Webflow (site `grid-and-glint-c5e174`, staging at
`grid-and-glint-c5e174.webflow.io`).

## Build rule

**Always check whether Webflow can reproduce something natively before reaching
for custom code.** Native elements, classes, pseudo-states and interactions
first. An HTML Embed is the fallback, used only once Webflow has been shown not
to express the thing — as with the WebGL hero, which needs a canvas and a
shader. When an embed is unavoidable, its opening comment says why Webflow
could not do it, so the decision can be revisited when Webflow gains the
feature.

Prefer native even when the embed would be quicker: content in embeds cannot be
edited in the Designer or the Editor, which is most of the reason to be on
Webflow at all.

## Shared assets, one source

`assets/glint.css` and `assets/glint-hero.js` are linked by both the static page
and the Webflow build, pinned to immutable jsDelivr commit URLs:

```
https://cdn.jsdelivr.net/gh/devsagaad/GG_Web@<commit-sha>/grid-and-glint-website/assets/<file>
```

Never paste either file's contents into Webflow — that is the drift the split
was meant to prevent. Change the file, commit, re-pin the SHA. Pin to a commit,
never a branch: a branch URL lets any push silently rewrite the live site, and
jsDelivr caches it hard.

`assets/glint-mark.json` is the source mesh, compiled into `glint-hero.js` at
build time by `tools/build-hero.py`; it is not fetched at runtime.

`tools/embed-harness.html` renders the hero in a host with no CSS variables, no
`.hero` ancestor and no `.stage` rule — i.e. Webflow's conditions. Check changes
to the hero against it.

**The hero's main-thread budget (1.2.0, commit `f40f0b3`).** Lighthouse renders
with a software GPU, where each animated frame of the hero cost about 370 ms;
PageSpeed scored the home page 60 on mobile with 29 s of blocking time. Since
1.2.0 a software GPU (or `motion: 'still'`) gets one still frame, frame times
over 24 ms step the drawing buffer down (DPR 2, 1.5, 1, 0.75, then 30 fps), and
setup waits for load plus an idle moment. The score went to 88 (blocking 250 ms).
Keep those three when changing the hero, and re-run PageSpeed after.
`tools/build-hero.py` is the one-time extraction record; `glint-hero.js` is the
source and is edited directly.

## Page contract

The footer is a Webflow Component ("Site footer") and the same markup in
`index.html`. It goes last on every page, and nothing in it is page-specific:
every link is an absolute path, never a homepage anchor.

It does rely on one thing from each page: **the top of the page must carry
`id="top"`**, because the footer's back-to-top link targets `#top`. On the
reference page that is `<main id="top">`; in Webflow it is the hero section.
Any new page needs it or the link silently does nothing.

## Pages in the static build

`index.html` is hand-edited and is the **one source for everything shared**: the
head's fonts and stylesheet, the logo `<defs>`, header, menu, footer, cursor,
Ask Glint panel, and the contact details (`<!--@mailbox-->`). Every other page
is generated:

```
grid-and-glint-website/src/pages/<name>.html   ->  <path>/index.html
python3 tools/build-pages.py                     # write
python3 tools/build-pages.py --check             # exit 1 if anything is stale
```

- **Never edit a generated `<path>/index.html`.** Its banner says so; the next
  build overwrites it. Edit the source, or `index.html` for shared chrome.
- After changing anything shared in `index.html`, rebuild and run `--check`
  before committing.
- Page structured data is derived: the FAQPage schema is read out of the page's
  own visible FAQ, so the two cannot disagree. Don't hand-write it.
- A source with `"draft": true` is rendered `noindex` with a DRAFT comment. The
  privacy and terms pages are drafts until a lawyer has read them.

**The journal lives in two places.** Static: one `src/pages/journal-<slug>.html`
per post with an `"article"` block naming its `"author"`; the build counts the
read time, lists posts on `/journal` and fails if the homepage's journal list
disagrees. Webflow: the **Journal** CMS collection (fields mirror the front
matter, `author` references Authors), a template page bound to it, and a
Collection List on `/journal` sorted published-descending then name-ascending,
the same order the generator uses. A new post goes into both. `sitemap.xml` is
generated too.

- **Unpublished posts.** `"unpublished": true` keeps a source but builds,
  lists and maps nothing, the twin of a draft CMS item. The three current posts
  are unpublished at the user's request; they are credited to Mark Sagaad.
  While none is published, `/journal` shows its empty state and the homepage
  journal section is off (removed in `index.html`, visibility off in Webflow).
  Republishing: drop the flag, flip the CMS items to published, put the
  homepage section back in `index.html` and make it visible in Webflow. The
  static drafts link to the root service paths since 2026-11-19; the Webflow
  Journal CMS items' bodies and `related-service-link` may still say
  `/services/...`, so check them before publishing.
- **Authors.** `src/authors.json` is the twin of the Webflow **Authors**
  collection; each author has a page at `/authors/<slug>`. The Person `@id` is
  `https://www.gridandglint.com/authors/<slug>#person` everywhere it appears.
- **Post and author pages carry microdata** in both builds. Since 2026-11-19 the
  Webflow **Work**, **Authors** and (since 2026-12-14) **Journal** templates also carry JSON-LD in their page
  head custom code, filled from CMS fields (see the gotchas); the static build
  does not emit those two blocks yet. The microdata has no `itemid`, so the two
  never disagree about an `@id`.

**The team.** The studio has a team, but only the founder, Mark Sagaad, is named
on the site, by the user's choice. Do not add team cards or placeholders for
the others.

`assets/glint-ui.js` holds the page behaviour for the static pages. Each
page-specific block is guarded on its element, so one missing element cannot
throw and take every later feature down. The Webflow build does not load it.

## One form until the chatbot launches

The site is for marketing, search and answer engines. Enquiries will be taken
by a separate AI chatbot the user is building, integrated later. Until it
launches, the contact page carries **one native Webflow form** (name, email,
phone, the services wanted, website, message) beside the studio's direct
details, each shown once. Build no other forms. "Start a project" links go to
`/contact?service=<slug>`; the static page uses the parameter to tick a service
chip, and it stays for the chatbot to read. The privacy policy says what the
form collects; when the chatbot launches it must also say what that collects
and that AI processes it. Free Webflow plans cap form submissions, so check the
form's notification address and the plan's limit.

The static form is markup only (no backend; a submit shows the fail message);
Webflow's is the one that sends.

## The assistant and the gateway

The chatbot that will take enquiries, and the AI gateway it runs through (also
offered to clients and billed per use), are specified in
`docs/glint-assistant.md`. They are built from scratch: the user designed a
similar system at their day job, and none of that employer's code, prompts,
names or configuration may come into this repo.

## The offer

Prices and terms come from the user's approved Offer and Client Routes pages
(5 November 2026). Three services and two bundles:

| Offer | From | Timeline |
|---|---|---|
| Brand experience (`/brand-experience`; packaging, print, signage, sensory add-ons quoted per piece) | ₱44,760 | 4 to 6 weeks for the core |
| Webflow website | ₱64,880, client pays Webflow hosting (Premium plan: about ₱1,800 a month billed yearly or ₱2,800 monthly, with VAT; checked 2026-12-14 at ₱64.05/USD) | 6 to 10 weeks |
| Launch (brand + website) | ₱94,760 | about 12 weeks |
| Custom Systems (`/systems`) | ₱348,960 + server | set in the Product Spec |
| Full Build (Launch + one Custom System) | ₱443,720 + server | Launch + Product Spec |
| Monthly support / Custom Systems care | ₱7,840–14,760 a month / from ₱14,880 a month | 3-month minimum |

- **Custom Systems** is one service; booking, RSVP, staff records, a site
  assistant and lead triage are examples only. Do not name HRIS or LMS until
  the user has checked their employment contract. It runs on the client's own
  server, works offline on the local network, and the site states the limits.
- **AI is optional** and runs at an outside provider the client approves,
  **never on the client's server**. The site never says the studio is "not
  reliant on third parties" for AI.
- One six-stage process for every service: Onboarding, Strategy, Development,
  Review, Handover, Support. Payment is 50% to start, 30% when review (or user
  testing) starts, 20% before handover; files, code and access are released
  once the final payment clears, never "from day one". Custom Systems servers
  are paid in full before they are ordered.
- Every CTA is "Start a project". Copy says: reply within two working days, a
  call, a written proposal within 48 hours of it. No booking link.
- The **free Teardown**: a short written review of a site and brand, with the
  three fixes we would make first, within three working days. Offered on the
  contact page and the homepage, and as a form option.
- **Write as the company** ("Grid and Glint", "we"), never as a solo founder:
  a co-developer sometimes works on projects. Mark is named on his profile card
  and as the founder in the structured data only.
- Clients get a portal (progress, files, chat, support) and a Brand Hub; the
  site presents these as available now, at the user's request. The AI policy's
  data-handling paragraph and the privacy policy's form paragraph go to the
  lawyer with the terms.
- Lunamoury is live (lunamoury.com) and on the site as a case study since 2026-12-02, presented as a project. It is not in the homepage "Trusted by" logo strip.
- **Two rounds of revisions** per stage are included; each extra round is
  ₱2,940.
- The studio is a **"brand, web and AI studio"** in running copy. The hero tag
  reads "Brand, Webflow & AI studio in Quezon City" and the home title is
  "Grid and Glint: Brand, Webflow & AI Studio in Quezon City" (SEO, approved
  2026-11-19), so search sees the place and the platform.
- **Audience: Quezon City and Metro Manila, for now.** No overseas or worldwide
  claims; `areaServed` is Quezon City (City) and Metro Manila
  (AdministrativeArea), in `index.html` and `tools/build-pages.py`.
- **The Journal is the blog**, where SEO and AEO content lives. Keep it in the
  menu; publish posts as they are written (see "Unpublished posts" above).
- Open, not urgent: Mark's photo and credentials, the DTI number, and how
  prominent AI visibility is on the site.

## Proof and claims

**Real work only.** The site runs ads, and Google Ads' misrepresentation policy
covers invented clients and case studies. Three fictional case studies were
removed for that reason. The projects on the site are Umbrella Dental Clinic
(brand identity and Webflow website) and, since 2026-12-02, Lunamoury (brand
identity, Webflow website and its celebrations app as a Custom System; the app
is a hosted web app, so the case study doesn't claim on-premises). Nothing goes in the work
section, a testimonial or a result line without the user confirming it.

**Case studies live in two places**, like the journal. Static: a source per
project, `src/pages/work-<slug>.html` (`"microdata": true`), images in
`assets/work/`. Webflow: the **Work** CMS collection, whose template serves
`/work/<slug>`; the body is Rich Text, an H3 per decision with full-width
figures. The Umbrella case study is drawn from the clinic's brand guidelines in
the studio's Figma (file `42b7iYEm9BViV7ZFlSW4Yg`, page "BRAND GUIDELINES").
That file also holds the proposal, contract and invoice; never publish from
those pages, and use no photos of people from it.

**The record of what we did drives every work list.** Each project says which
services it delivered and whether it is featured, and the lists follow:

- Static: the source's `"work"` block (`client`, `year`, `summary`, `tag`,
  `tile`, `featured`, `services` from `brand-identity`, `webflow-websites`,
  `systems`). `<!--@work-->` renders every project, `<!--@work:<service>-->`
  only that service's. The homepage list is pasted, not included, and the build
  fails if it is not exactly the featured projects.
- Webflow: Switch fields `brand-identity`, `webflow-website` (singular),
  `ai-integration` (labelled "Systems"; the API cannot rename a slug) and
  `featured` on the Work item. Collection Lists on `/`
  (filter `featured`), `/work` (none) and each service page (its switch), all
  sorted year-descending then name-ascending, like the generator.
- A service with no projects has no work section. Systems got its first project (Lunamoury) on 2026-12-02: the static `/systems` has its work section, but in Webflow the Collection List's `ai-integration` filter was refused by the API (MPS Conflict, three tries) and the unfiltered list showed Umbrella, so it was removed. Rebuild it in the Designer: copy the work section from `/webflow-websites`, paste it before the FAQ on `/systems`, change the heading to "Systems we've built" and the filter to Systems is On.
- Tile images are 800x600, `assets/work/<slug>-tile.svg` statically and the
  `tile` Image field in Webflow. The tile links by the `case-link` stopgap; see
  the gotchas.

## Webflow API gotchas

Learned the hard way; each one cost a failed call.

- **A list of class names is a combo chain, not independent classes.**
  `["hero","wrap"]` means `.hero.wrap`, and fails unless that combo exists.
  Create combos with `create_style(name, parent_style_names=[...])`. Every
  multi-class element in the reference markup needs its combo created first —
  `.sec.wrap`, `.lbl.a`, `.btn.mag`, `.flow.rv` and so on. This is the single
  cause of nearly every "styles not found" error; `set_style` works fine on an
  existing element once the combo exists.
- **A style with no properties is registered but not materialised** — it lists
  in `get_styles` yet cannot be applied. Give every class one real declaration.
- `set_text` takes `{"text": "..."}`, not a bare string.
- **Share the logomark as a `<g>` in `<defs>`, never a `<symbol>`.** A `<use>`
  on a symbol creates a new viewport at 0,0 sized to the `<use>`, which shifts
  this artwork by 48.3 units and clips it — its paths are authored in the
  space `48.3 48.3 160 160` that each referencing `<svg>` declares as its
  viewBox. A `<use>` on a group clones into the current user space and lands
  correctly. Symptom: the mark looks cropped at small sizes.
- Embeds do not execute in the Designer canvas, so the canvas shows unstyled
  structure. Preview on the staging URL.
- **Interactions are how shared CSS drives Webflow.** An IX3 click trigger with
  a `toggleClass` action flips a class; `glint.css` then draws every frame, so
  the motion is authored once and both builds play it identically. Reach for
  this before an embed whenever the behaviour is "a class goes on and comes
  off". A `wf:class` target takes a bare class slug — no style-block id lookup
  — but `selectors` on the class property needs the id.
- **An interaction cannot write an attribute.** So key any CSS a Webflow
  interaction must drive off a class, never off `[aria-*]`, and leave the
  attribute to a script that *watches* the class. The watcher must not also
  handle the click, or it fights the interaction for the open state.
- **`data_whtml_builder` turns `<button>` into a Link**, i.e. an `<a>` with no
  href. For a real button, build a `DOM` element and `set_tag` it to `button`.
  Everything else it produces — nested tags, classes, attributes — is faithful.
- **`data_element_builder` ignores `tag`, `styles` and `attributes` in
  `element_schema`.** Its own `set_style` key does work on children, but
  `set_text` on child Text Blocks does not; set text and attributes afterwards
  in their own calls.
- **Webflow's base stylesheet styles some tags.** `blockquote` gets padding
  and a 5px left border, `figcaption` a top margin and centring, headings
  margins. When a Webflow section comes out taller than the reference, look
  for a tag default and reset it in `glint.css`, never in a Webflow class.
- **Images need a managed asset.** whtml inserts an `<img>` with an outside
  `src` as an unmanaged image. Create the asset with `data_assets_tool
  create_asset`, POST the bytes to the returned S3 form, then
  `set_image_asset` on the element.
- **`set_dom_id` fails on a whtml-inserted element** — "could not be applied to
  the component map", permanently, while `set_attributes` on the same element
  succeeds and `id` is refused there as reserved. Have the page script assign
  the id at runtime if something needs to point at it.
- **whtml's `css` must not redeclare an existing class.** If `.n` already
  exists with different properties, the import makes a second class `n-1` and
  puts the new elements on it. Query the classes first and declare only new
  ones, each with a property that matches `glint.css`.
- **A bare boolean attribute is dropped on publish.** `<details open>` shows
  `open: ""` in the Designer but publishes without it; write `open="open"`.
- **Forms: the API builds a Form Block but cannot set a select's options, a
  radio's shared `name`, or an input's placeholder.** `data_element_builder`
  type `Form` makes the block; add `FormTextInput`, `FormTextarea` and
  `FormCheckboxInput` children and set `name`, `type`, `required`, `domId` with
  `set_settings` (`placeholder` and `rows` are refused, as attributes too). A
  whtml `<select>` becomes a FormSelect but publishes with no options, and
  radios publish as separate groups, so choices are checkbox chips. Every new
  field shows "Example Text"; `glint.css` makes form placeholders transparent.
  Labels take `for` through `attributes`. Pages loading a form also load
  Cloudflare Turnstile, so headless checks must not wait for network idle.
- **Never remove a Collection List's empty state.** Deleting the
  `DynamoEmpty` child deletes the whole list.
- CMS binding keys: `text` on Heading, Paragraph and Text Block (not on a
  whtml `<span>`; use a Text Block), `richText` on Rich Text, `link` on links.
  Collection List config is `source` = `{"collectionId"}` and `sort` =
  `[{"fieldSlug","direction":"descending"}]`.
- **Collection List filters**: `filters` = `[{"fieldSlug":"featured",
  "operator":"isOn"}]` for a Switch (`equals` is refused). It fails with an
  MPS "Conflict" while the list's item is empty, so build the row first. **Read
  `filters` back after setting it**: a filter set during the build was later
  found empty on all three lists, and nothing failed. Prove a filter by
  switching a field off, publishing and checking the page.
- **A list row cannot link to "Current item" through the API**: `page` and
  `collectionPage` modes publish a fixed href. The Journal row binds a stopgap
  `post-link` field instead; switch it to "Current Journal" in the Designer and
  delete the field. The post byline likewise binds the Authors `profile-link`
  stopgap; link it to the Author in the Designer and delete that field. Work
  tiles bind the Work `case-link` stopgap the same way; link them to "Current
  Work" and delete it.
- **Reference fields bind like their own**: field id
  `"<referenceFieldId>:::<fieldIdInTheOtherCollection>"`, e.g. the post's
  author name.
- Template **SEO title and description** take field tokens:
  `{{wf {&quot;path&quot;:&quot;seo-title&quot;,&quot;type&quot;:&quot;PlainText&quot;\} }}`.
- **CMS field tokens in JSON-LD on a collection template: only through the
  page's head custom code.** Tested October 2026: the page-level JSON-LD
  setting published every token empty, and `bulk_update_pages_schema_markup`
  now refuses them outright ("must be valid JSON"); tokens written into an HTML
  Embed's code through the API publish as literal text. What works (2026-11-19):
  `set_page_freeform_code` on the template page, location `head`, with a
  `<script type="application/ld+json">` whose values are tokens in the
  `&quot;` form above (Link fields use `"type":"Link"`). The Work and Authors
  templates use this; check the published JSON parses. The older route, still
  on the post and author pages, is **schema.org microdata**: `itemscope`/`itemtype`/`itemprop` attributes on
  the visible elements (write `itemscope="itemscope"`, see the boolean rule),
  plus hidden `<link>`/`<meta>` DOM elements whose `href`/`content` attribute
  is bound to a field with `set_settings` `attributes` + `value_binding`.
  Create those DOM elements with `data_element_builder` first, with no
  settings; inserting `<meta>`/`<link>` through whtml timed out.
- **A Date field bound to an attribute publishes as "October 21, 2026"**, not
  ISO 8601, so it cannot fill `datePublished`. The Webflow post microdata has
  no date; the static build's does.
- **Conditional visibility cannot be set through the API on a template page**
  ("not inside a CMS context"). An empty Rich Text binding is still published,
  as an empty `w-dyn-bind-empty` element.
- **A Block's text cannot be set** ("doesn't support text"): remove the Block
  and insert a new one with the text.
- **`set_text` on a link replaces all its children**, so a button whose label
  is a text node beside `<span class="arr">` loses the arrow span. Insert the
  new button with whtml next to it, then remove the old one.
- **`set_attributes` with `id` fails** ("internal error") on an element whose
  id is a custom attribute; `set_dom_id` on the same element works.
- **Page JSON-LD on static pages is a copy of the static build's.** After a
  rebuild, read the `ld+json` block out of each built page and write it with
  `bulk_update_pages_schema_markup`; never retype it.
- **Check every changed page after a publish, with a cache-busting query.**
  One publish served a page's previous version while the Designer held the
  new one; a second publish fixed it.
- **301 redirects are not in the API.** Old paths (`/ai-integration` →
  `/systems`) go in Site settings → Publishing → 301 redirects, by hand.
- A static page may share its slug with a collection (`/journal` page and
  `/journal/<slug>` items coexist).
- **Link pages by reference, not by path.** `set_link` with `linkType: "page"`
  and the page id publishes the page's current URL and follows it if the page
  moves. Remove the `href` attribute whtml left behind, or it wins.
- **Service pages live at the root** (`/brand-identity`, `/webflow-websites`,
  `/systems`), decided 2026-11-19 once Google had indexed them there. The
  static build, links and schema all use the root paths and
  `https://www.gridandglint.com` (the canonical). Until then the schema said
  `/services/...` on the apex domain, which 404'd and fed Google broken
  breadcrumbs. Moving them into a `/services/` folder later would need
  `create_page_folder` (Designer bridge only) and 301s from the old URLs.
- **Titles stay at 60 characters or fewer.** `build-pages.py` enforces it for
  the static pages; Webflow does not, so set the same title in both.

## Repository

- Work on the branch named in the session brief; never push to `main`.
- This session's GitHub credentials push branches but **not tags** (403), so
  jsDelivr pins use commit SHAs.
