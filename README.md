# csc316: The True Cost of Fast Fashion

**Live site:** https://rye-06.github.io/csc316/

CSC316 group project (Shaurya Sareen, Aaryan Patel, Kai Tano Bague). A D3 + Svelte 5 (Vite, TypeScript) data story for
young consumers (18 to 30), following the Milestone 6 storyboard: one T-shirt's hidden cost → how it is made → buying
more and wearing less → where clothes end up → what you can do.

**Main message:** much of a garment's footprint is fixed before purchase, and most discarded clothes are still wearable,
so the most effective thing a shopper can do is wear each piece longer.

The page follows the data-storytelling arc (lecture 7): **setting** (the hook) → **rising insights** (one question per
frame, each answer raising the next question) → **aha** → **next steps**. The
sticky bar draws that arc and moves a dot along it as you scroll.

| Arc stage | Question | Frame | Component | Data |
| --- | --- | --- | --- | --- |
| Setting | What does one T-shirt cost? | 1. One T-shirt, 1,400 L (hero) | `src/App.svelte` | Norway (weight), WFN |
| Rising insights | Which factory step makes the carbon? | 2. Making the fabric (stacked bars that build step by step) | `.../FabricStages.svelte` | Carbonfact |
| | Does the fibre mix matter? | 3. 65/35 poly-cotton is worse | `.../BlendDiverge.svelte` | Carbonfact, Norway |
| | Is it getting worse? | 4. Growth since 2000 + EU waste moved home | `.../GrowthLines.svelte` | EMF 2017, EPA, Eurostat |
| | Where do donations go? | 5. Donation tree (100 garments stream down the branches) | `.../DonationTree.svelte` | Sweden |
| | Can recycling fix it? | 6. Recycling sieve (100 garments shaken through four sieves) | `.../RecyclingSieve.svelte` | Norway, EPA |
| | What ends up in Norway's textile waste? | 7. Thrown out, still wearable | `.../WasteBin.svelte` | Norway |
| Aha | So what? | 8. The receipt | `.../SoWhat.svelte` | Carbonfact, WFN, Norway |
| Next steps | What can I do? | 9. Wear it longer + checklist | `.../WearItLonger.svelte` | Carbonfact, WFN, Norway, Barnardo's 2015 |

Animations play when a frame scrolls into view and respect the OS "reduce motion" setting; add `?motion` to the URL to
force them on (e.g. on Windows with "Animation effects" off).

Every number on the page comes from the cleaned data; see `public/data/README.md` (files, columns, every category).

## Run

Website (needs Node.js 22+):

```
npm install
npm run dev        # dev server at http://localhost:5173
npm run build      # static site in dist/ (relative base, works on any static host)
npm run check      # svelte-check / TypeScript
npm run validate   # checks the data against every number the story prints
```

Add `?motion` to the URL to force the animations on when the OS has "reduce motion" turned on.

Rebuild the data (optional: the cleaned files in `public/data/` are committed; needs Python 3):

```
pip install pandas truststore
python -I scripts/pipeline/fetch_all.py
python -I scripts/pipeline/build_data.py data/raw public/data
```

## Libraries

- **Website:** [D3.js](https://d3js.org) 7 (scales, shapes, data loading), [Svelte](https://svelte.dev) 5,
  [Vite](https://vite.dev) 8, TypeScript 6
- **Data pipeline:** [pandas](https://pandas.pydata.org); truststore (optional, lets Python's downloads use the Windows
  certificate store)
- **Data sources:** Carbonfact LCA database v1.1.0; Norway post-consumer garments (Zenodo 20440761); Swedish second-hand
  sorting labels (Zenodo 12518734); Eurostat env_wasgen; published figures from the Ellen MacArthur Foundation (2017),
  US EPA, Mekonnen & Hoekstra (2011) and a 2015 Barnardo's UK survey

## CI/CD

- `.github/workflows/ci.yml`: on every PR and push to `main`, runs `npm ci`, `npm run validate`, `npm run check` and `npm run build`.
- `.github/workflows/no-ai-attribution.yml`: fails a PR whose title, description or commit messages credit an AI assistant.
- `.github/workflows/deploy.yml`: on push to `main`, builds and publishes `dist/` to GitHub Pages. One-time setup: repo Settings > Pages > Source = "GitHub Actions".

## Data pipeline

```
python -I scripts/pipeline/fetch_all.py                       # Carbonfact, Norway, Sweden, Eurostat -> data/raw/
python -I scripts/pipeline/build_data.py data/raw public/data # schema check, clean, calculate, check -> public/data/
npm run validate                                              # re-check every output and story number (also in CI)
```

Needs Python 3 with pandas (`pip install pandas truststore`). `fetch_all.sh` does the same with bash, git and curl.
Raw data is git-ignored; the cleaned outputs in `public/data/` (including `cleaning_log.csv`) are committed. Carbonfact
is pinned to release `v.1.1.0` because later versions withdrew the spinning, knitting and assembly values for
correction; see `scripts/pipeline/README.md` (every cleaning step, how each file is made, caveats).

## Layout

```
index.html                         Vite entry
src/main.ts, App.svelte, app.css   mount, story page (nav, hero, chapters, checklist, footer), global tokens (light + dark)
src/lib/components/visuals/        FabricStages (2), BlendDiverge (3), GrowthLines (4), DonationTree (5), RecyclingSieve (6),
                                   WasteBin (7), SoWhat (8), WearItLonger (9); SieveMark and garments.ts
                                   (garment icons shared by 6 and 7)
src/lib/components/ui/             ArcNav (story-arc progress bar), ChartFrame (responsive svg + margins),
                                   VisCard (frame card: question, message, source), Locked (hides answers until
                                   an interaction is finished), Tooltip, Placeholder (unused)
src/lib/data/types.ts, load.ts     one interface per data file; loads them with d3.csv / d3.json
src/lib/utils/format.ts, inview.ts number formatting; play-on-scroll action and reduced-motion check
public/data/                       cleaned data + README (sources, pipeline, caveats) + cleaning_log.csv
scripts/pipeline/                  fetch_all.py (or .sh), fetch_sweden_labels.py, build_data.py
scripts/validate_data.mjs          output checks (npm run validate)
drafts/                            local only (git-ignored): standalone design drafts; not part of the site
```

## Conventions

- D3 does the maths (scales, axes, shapes, stacks); Svelte owns the DOM. Draw inside `ChartFrame`'s `children` snippet.
- Colours come from CSS tokens in `app.css` (validated colour-blind-safe categorical slots, red/green diverging for worse/better, with blue kept for water).
- Charts should have hover and keyboard access plus a numbers table. Current gaps: the tooltips in frames 2, 3 and 5,
  on frame 4's EU panel, and on the garments (frames 6 and 7) and sieve questions (frame 6) open on pointer events only;
  frame 4's line highlighting is pointer only; frames 8 and 9 have no numbers table.
- Gate every `prefers-reduced-motion` CSS rule with `:global(html:not(.motion))`, and use `reducedMotion()` from
  `inview.ts` in scripts, so `?motion` keeps working.

## Commenting

- Each component and script starts with a header comment: what it shows, which data it reads and how to interact with it.
- Comment the reason for a choice, the units of layout constants, and any string or timing that must match another
  file or rule. Skip comments that restate the code.
- Use `/** ... */` for functions and types. Update comments in the same change as the code they describe.
