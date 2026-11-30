<!-- The story page, laid out on the data-storytelling arc (Dykes; lecture 7):
     Setting (frame 1, the hook) -> Rising insights (frames 2-7, one question per frame, each raising the next)
     -> Aha (frame 8, the receipt) -> Next steps (frame 9 and the checklist).
     The sticky arc in the top bar shows where the reader is on that arc. -->
<script lang="ts">
  import { loadDataset } from "./lib/data/load";
  import ArcNav from "./lib/components/ui/ArcNav.svelte";
  import VisCard from "./lib/components/ui/VisCard.svelte";
  import FabricStages from "./lib/components/visuals/FabricStages.svelte";
  import BlendDiverge from "./lib/components/visuals/BlendDiverge.svelte";
  import GrowthLines from "./lib/components/visuals/GrowthLines.svelte";
  import DonationTree from "./lib/components/visuals/DonationTree.svelte";
  import RecyclingSieve from "./lib/components/visuals/RecyclingSieve.svelte";
  import WasteBin from "./lib/components/visuals/WasteBin.svelte";
  import WearItLonger from "./lib/components/visuals/WearItLonger.svelte";
  import { fmtInt, fmtShare, fmtTwo } from "./lib/utils/format";

  const dataset = loadDataset();

  const stages = [
    { id: "top", label: "Setting", short: "Hook" },
    { id: "making", label: "Rising insights", short: "Insights" },
    { id: "aha", label: "Aha", short: "Aha" },
    { id: "act", label: "Next steps", short: "Act" },
  ];
  let binFull = $state(false); // frame 7's title gives the answer away, so it stays blurred until the bin is full
  let binPlaced = $state(0);
  let sieveDone = $state(false); // frame 6's title gives its answer away too: blurred until all four sieves are shaken
  let sieveSifted = $state(0);
</script>

<header class="topnav">
  <a class="brand" href="#top">Fast fashion's hidden cost</a>
  <ArcNav {stages} />
</header>

{#await dataset}
  <p class="loading">Loading data…</p>
{:then data}
  {@const f = data.facts}
  <!-- Setting: the hook -->
  <header id="top" class="hero">
    <div class="hero-text">
      <p class="eyebrow">A data story about one cotton T-shirt</p>
      <h1>One T-shirt.<br /><span>{fmtInt(f.tshirt_water_litres)} litres</span> of water.</h1>
      <p class="lede">
        That's the water footprint of the cotton in one {Math.round(f.tshirt_weight_kg * 1000)} g T-shirt. Most of it is rain on the fields.
        About {fmtInt(Math.round(f.tshirt_blue_water_litres / 10) * 10)} L comes from rivers and aquifers: over
        {Math.floor(f.tshirt_blue_water_litres / 2 / (365 / 12))} months of drinking water at 2 L a day. The price tag doesn't show it.
      </p>
      <a class="cue" href="#f2">So where does a T-shirt's footprint come from? ↓</a>
    </div>
    <figure class="hero-fig">
    <svg class="hero-shirt" viewBox="0 0 200 222" aria-hidden="true">
      <defs><clipPath id="hero-shirt-clip"><path d="M62,12 L84,4 Q100,22 116,4 L138,12 L192,46 L170,84 L150,72 L150,214 L50,214 L50,72 L30,84 L8,46 Z" /></clipPath></defs>
      <path class="outline" d="M62,12 L84,4 Q100,22 116,4 L138,12 L192,46 L170,84 L150,72 L150,214 L50,214 L50,72 L30,84 L8,46 Z" />
      <!-- the whole shirt = the water footprint; it fills to the share taken from rivers and aquifers (33% of its area) -->
      <g clip-path="url(#hero-shirt-clip)"><rect class="fillwater" x="0" y="0" width="200" height="222" /></g>
      <path class="drop" d="M100,64 C112,84 120,96 120,108 A20,20 0 0 1 80,108 C80,96 88,84 100,64 Z" />
    </svg>
    <figcaption>Whole shirt = {fmtInt(f.tshirt_water_litres)} L. Filled {fmtShare(f.tshirt_blue_water_share)}: taken from rivers and aquifers. The rest: rain, and water to dilute pollution.</figcaption>
    </figure>
  </header>

  <main>
    <!-- Rising insights -->
    <section id="making" class="chapter c1">
      <header class="chapter-head">
        <p class="num">Rising insights · I · Made</p>
        <h2><span>The carbon is set in the factory</span></h2>
      </header>

      <VisCard frame={2} id="f2" question="Which factory step makes the carbon?" title="Making the fabric, not sewing it"
        source="Carbonfact LCA (v1.1.0); T-shirt weight from the Norway garments">
        <FabricStages data={data.tshirtStages} facts={f} />
      </VisCard>

      <VisCard frame={3} id="f3" question="Does the fibre mix matter?" title="At the factory, 65/35 poly-cotton is worse than either pure fibre"
        source="Carbonfact LCA (v1.1.0); fibre labels from the Norway garments">
        <BlendDiverge data={data.blends} steps={data.blendSteps} />
      </VisCard>
    </section>

    <section id="scale" class="chapter c2">
      <header class="chapter-head">
        <p class="num">Rising insights · II · Bought</p>
        <h2><span>We buy more and wear it less</span></h2>
      </header>
      <VisCard frame={4} id="f4" question="Is it getting worse?" title="We buy more, wear it less and throw more out"
        source="Ellen MacArthur Foundation, A New Textiles Economy (2017); US EPA, Textiles: Material-Specific Data; Eurostat env_wasgen">
        <GrowthLines data={data.growth} eu={data.euWaste} />
      </VisCard>
    </section>

    <section id="after" class="chapter c3">
      <header class="chapter-head">
        <p class="num">Rising insights · III · Binned</p>
        <h2><span>Donating and recycling help less than you think</span></h2>
      </header>

      <VisCard frame={5} id="f5" question="Where do donations go?" title="{Math.round(f.sweden_export_share * 10)} in 10 garments at one Swedish sorting plant are sorted for export"
        source="Swedish second-hand sorting (Zenodo 12518734), {fmtInt(f.sweden_items)} garments">
        <DonationTree data={data.donations} items={f.sweden_items} />
      </VisCard>

      <VisCard frame={6} id="f6" question="Can recycling fix it?" title="Most clothes are too complex to become new clothes" blurTitle={!sieveDone}
        lock={{ text: "Shake all four sieves to reveal", done: sieveSifted, total: 4 }}
        source="Norway post-consumer garments (Zenodo 20440761), {fmtInt(f.recycling_funnel_garments)} of {fmtInt(f.norway_garments)} garments (those with fibre and layer counts); US figures: EPA">
        <RecyclingSieve data={data.funnel} icons={data.funnelIcons} facts={f} bind:done={sieveDone} bind:sifted={sieveSifted} />
      </VisCard>

      <VisCard frame={7} id="f7" question="What ends up in Norway's textile waste?" title="Thrown out, still wearable" blurTitle={!binFull}
        lock={{ text: "Bin all the clothes to reveal", done: binPlaced, total: data.wasteIcons.reduce((s, r) => s + r.count, 0) }}
        source="Norway post-consumer garments (Zenodo 20440761), textile-waste stream">
        <WasteBin icons={data.wasteIcons} condition={data.wasteCondition} facts={f} bind:done={binFull} bind:placed={binPlaced} />
      </VisCard>
    </section>

    <!-- Aha -->
    <section id="aha" class="chapter c4">
      <header class="chapter-head">
        <p class="num">Aha · Frame 8</p>
        <h2><span>You paid for it before you wore it</span></h2>
      </header>
      <div class="sowhat">
        <div class="receipt" aria-label="Receipt for one cotton T-shirt">
          <p class="r-title">Receipt: 1 cotton T-shirt</p>
          <dl>
            <div><dt>Water footprint, mostly growing cotton</dt><dd>{fmtInt(f.tshirt_water_litres)} L</dd></div>
            <div><dt>Factory carbon</dt><dd>{fmtTwo(f.tshirt_factory_co2_kg)} kg CO₂e</dd></div>
          </dl>
          <p class="paid">PAID<span>before the first wear</span></p>
        </div>
        <div class="sowhat-text">
          <p><strong>Making it costs the same however long you wear it.</strong> The water, mostly used to grow the cotton, and the factory carbon are spent before the first wear. Washing and drying add more, and aren't counted here. The carbon is factory steps only, and provisional (see frame 2).</p>
          <p><strong>Most of that textile waste still works.</strong> {fmtShare(f.waste_wearable_share)} of the graded garments in Norway's “textile waste, not for reuse” stream were wearable: minor signs of use, or looking new.</p>
          <p class="so">So the best move is the simplest: wear what you own for longer.</p>
        </div>
      </div>
    </section>

    <!-- Next steps -->
    <section id="act" class="chapter c4">
      <header class="chapter-head">
        <p class="num">Next steps</p>
        <h2><span>Every extra wear shrinks the footprint per wear</span></h2>
      </header>

      <VisCard frame={9} question="What can I do?" title="Wearing a T-shirt twice as often halves its footprint per wear" id="wear"
        source="Carbonfact LCA (v1.1.0); water: Mekonnen & Hoekstra (2011); T-shirt weight: Norway garments; 7 wears: Barnardo's UK survey (2015), as reported in the press">
        <WearItLonger facts={f} />
      </VisCard>

      <div class="checklist">
        <h3>Four moves the data backs</h3>
        <ul>
          <li><span>✓</span><div><strong>Wear it longer.</strong> {fmtShare(f.waste_wearable_share)} of garments in Norway's “textile waste, not for reuse” stream were wearable (minor signs of use or better). <a href="#f7">Frame 7</a></div></li>
          <li><span>✓</span><div><strong>Buy second-hand first.</strong> Its footprint is already paid. <a href="#aha">Frame 8</a></div></li>
          <li><span>✓</span><div><strong>Pass it on yourself.</strong> About {Math.round(f.sweden_export_share * 10)} in 10 garments at one Swedish sorting plant were sorted for export. <a href="#f5">Frame 5</a></div></li>
          <li><span>✓</span><div><strong>Don't count on recycling.</strong> Only {Math.round(f.recyclable_share * 100)} in 100 garments sampled in Norway were simple enough to become new fibre. <a href="#f6">Frame 6</a></div></li>
        </ul>
      </div>
    </section>
  </main>

  <footer class="footer">
    <h2>Where the numbers come from</h2>
    <ul>
      <li><strong>Carbonfact open LCA database</strong> (release v1.1.0): CO₂e and water scarcity per kg for spinning, weaving, knitting, dyeing, finishing and assembly. World averages, factory steps only, with material losses. <em>Carbonfact has since taken its spinning, knitting and assembly values offline for correction; frames 2, 3, 8 and 9 use v1.1.0 and may change when the corrected values are published.</em></li>
      <li><strong>Norway post-consumer garments</strong> (Zenodo 20440761): {fmtInt(f.norway_garments)} garments from donation and waste streams; fibres, layers, trims, condition, price tags. Six cities, summer 2025, not a national sample.</li>
      <li><strong>Swedish second-hand sorting</strong> (Zenodo 12518734): {fmtInt(f.sweden_items)} garments labelled at one plant, Wargön Innovation's, for an AI project. Labels are where sorters meant each garment to go, not where it ended up (Myrorna's shop stock is left out).</li>
      <li><strong>Eurostat env_wasgen</strong>: EU27 textile waste (W076), households and textile, clothing and leather manufacturing (NACE C13–C15), {f.eu_years[0]}–{f.eu_years[1]}. The {f.eu_years[1]} values are flagged as imputed; the industry classification changed in 2008.</li>
      <li><strong>Ellen MacArthur Foundation</strong>, <em>A New Textiles Economy</em> (2017): about 50 billion garments sold in 2000, over 100 billion in 2015; garments worn 36% fewer times than 15 years before. Estimates of world clothing volume vary widely between sources.</li>
      <li><strong>US EPA</strong>, <em>Textiles: Material-Specific Data</em>: textile waste generated, recycled and landfilled, in US short tons. {f.us_textile_year} is the latest year used.</li>
      <li><strong>Barnardo's</strong> survey of UK women (2015), as reported in the press: the average purchase worn at most {f.wears_reference} times. A reference point, not a world average.</li>
      <li><strong>Water footprint</strong> (Mekonnen &amp; Hoekstra 2011, Table 3): 9,982 L per kg of cotton fabric, rounded to 10,000: 54% rain, 33% rivers and aquifers, 13% to dilute pollution. Applied to {fmtInt(f.tshirt_weight_kg * 1000)} g, the median of all {fmtInt(f.tshirt_count)} T-shirts in the Norway data (every size and fibre). Adult all-cotton T-shirts there weigh {fmtInt(f.tshirt_adult_cotton_weight_kg * 1000)} g, which would raise the water and carbon by {Math.round((f.tshirt_adult_cotton_weight_kg / f.tshirt_weight_kg - 1) * 100)}%.</li>
    </ul>
    <details class="table">
      <summary>How the data was cleaned ({data.cleaningLog.length} steps)</summary>
      <table>
        <thead><tr><th>Dataset</th><th>Step</th><th>Rows before</th><th>Rows after</th><th>Note</th></tr></thead>
        <tbody>
          {#each data.cleaningLog as r, i (i)}
            <tr><td>{r.dataset}</td><td>{r.step}</td><td>{fmtInt(r.rows_before)}</td><td>{fmtInt(r.rows_after)}</td><td>{r.note ?? ""}</td></tr>
          {/each}
        </tbody>
      </table>
    </details>
    <p>Pipeline: <code>scripts/pipeline/</code> (fetch, clean, check); <code>npm run validate</code> re-checks the cleaned data and the headline numbers. CSC316 project by Shaurya Sareen, Aaryan Patel and Kai Tano Bague.</p>
  </footer>
{:catch err}
  <p class="loading error">Could not load data: {err.message}</p>
{/await}

<style>
  .topnav {
    position: sticky; top: 0; z-index: 5; display: flex; flex-wrap: wrap; align-items: center; gap: 4px 16px; padding: 10px 20px;
    background: var(--card); border-bottom: 1px solid var(--axis);
  }
  .brand { font-weight: 600; color: var(--ink); text-decoration: none; white-space: nowrap; font-size: var(--t-title); }
  /* narrow: the title gets its own row above the nav, so sections need more room when jumped to */
  @media (max-width: 860px) {
    .topnav { padding: 8px 16px; }
    .brand { width: 100%; font-size: var(--t-body); }
    :global(.chapter), :global(article[data-frame]), #aha { scroll-margin-top: 104px !important; }
  }

  .loading { max-width: 960px; margin: 80px auto; padding: 0 20px; color: var(--muted); }
  .error { color: var(--worse); }

  .hero {
    max-width: 1040px; margin: 0 auto; padding: clamp(48px, 10vh, 120px) 20px clamp(40px, 8vh, 96px);
    display: grid; grid-template-columns: minmax(0, 1fr); gap: 24px; align-items: center; scroll-margin-top: 60px;
  }
  @media (min-width: 780px) { .hero { grid-template-columns: minmax(0, 3fr) minmax(200px, 2fr); } }
  .eyebrow { margin: 0 0 12px; font-size: var(--t-label); color: var(--acc-4); font-weight: 600; }
  h1 { margin: 0; font-weight: 600; font-size: clamp(2.4rem, 7vw, 4.4rem); line-height: 1.02; letter-spacing: -0.02em; }
  h1 span { color: var(--acc-1); background: linear-gradient(var(--hl-water), var(--hl-water)) 0 88% / 100% 0.32em no-repeat; padding: 0 0.08em; }
  .lede { max-width: 48ch; font-size: var(--t-body); color: var(--muted); margin: 20px 0 24px; }
  .cue { display: inline-block; color: var(--ink); text-decoration: none; border-bottom: 2px solid var(--worse); padding-bottom: 2px; font-weight: 600; }
  .hero-fig { margin: 0; justify-self: center; width: min(100%, 300px); }
  .hero-fig figcaption { margin-top: 10px; font-size: var(--t-label); color: var(--muted); text-align: center; }
  .hero-shirt { width: 100%; display: block; }
  .hero-shirt .outline { fill: var(--card); stroke: var(--ink); stroke-width: 2.5; stroke-linejoin: round; }
  .fillwater { fill: var(--hl-water); transform-box: fill-box; transform: translateY(100%); animation: fillup 3.2s 0.4s cubic-bezier(.3,.6,.3,1) forwards; }
  @keyframes fillup { to { transform: translateY(61.7%); } }
  .hero-shirt .drop { fill: var(--water); animation: drip 3s ease-in-out infinite; transform-origin: 100px 102px; }
  @keyframes drip { 0%, 100% { transform: translateY(0) scale(1); } 50% { transform: translateY(6px) scale(1.06); } }
  @media (prefers-reduced-motion: reduce) {
    :global(html:not(.motion)) .hero-shirt .drop { animation: none; }
    :global(html:not(.motion)) .fillwater { animation: none; transform: translateY(61.7%); }
  }

  main { max-width: 1000px; margin: 0 auto; padding: 0 20px 40px; }
  .chapter { padding-top: 32px; scroll-margin-top: 56px; --acc: var(--acc-1); }
  .c2 { --acc: var(--acc-2); }
  .c3 { --acc: var(--acc-3); }
  .c4 { --acc: var(--acc-4); }
  .chapter-head { max-width: 680px; margin: 24px 0 20px; }
  .chapter-head .num { margin: 0; font-size: var(--t-label); color: var(--acc); font-weight: 600; letter-spacing: 0.02em; }
  .chapter-head h2 { margin: 4px 0 0; font-weight: 600; font-size: clamp(1.6rem, 4vw, 2.2rem); line-height: 1.15; letter-spacing: -0.01em; }
  /* the highlight is on the words (an inline span), so a heading that wraps gets one under each line, only as long as the text */
  .chapter-head h2 span { background: linear-gradient(color-mix(in srgb, var(--acc) 22%, transparent), color-mix(in srgb, var(--acc) 22%, transparent)) 0 85% / 100% 0.3em no-repeat; -webkit-box-decoration-break: clone; box-decoration-break: clone; }

  #aha { scroll-margin-top: 56px; }
  .sowhat { display: grid; grid-template-columns: minmax(0, 1fr); gap: 24px; align-items: center; margin-bottom: 28px; }
  @media (min-width: 720px) { .sowhat { grid-template-columns: minmax(220px, 2fr) minmax(0, 3fr); } }
  .receipt {
    background: var(--card); border: 1px solid var(--rule); padding: 20px 22px 28px; font-variant-numeric: tabular-nums;
    max-width: 300px; justify-self: center; width: 100%; transform: rotate(-1.5deg);
    mask: conic-gradient(from -45deg at bottom, #0000, #000 1deg 89deg, #0000 90deg) bottom / 16px 51% repeat-x, linear-gradient(#000 0 0) top / 100% 50% no-repeat;
  }
  .r-title { margin: 0 0 12px; text-align: center; font-weight: 600; border-bottom: 1px dashed var(--rule); padding-bottom: 10px; }
  .receipt dl { margin: 0; }
  .receipt dl div { display: flex; justify-content: space-between; gap: 12px; padding: 4px 0; }
  .receipt dt { color: var(--muted); }
  .receipt dd { margin: 0; font-weight: 600; color: var(--acc-1); white-space: nowrap; }
  .paid { margin: 16px 0 0; text-align: center; color: var(--worse); font-weight: 600; font-size: var(--t-title); letter-spacing: 0.15em; border-top: 1px dashed var(--rule); padding-top: 12px; }
  .paid span { display: block; font-size: var(--t-body); letter-spacing: 0; font-weight: 400; }
  .sowhat-text p { margin: 0 0 12px; }
  .sowhat-text strong { color: var(--acc-4); }
  .sowhat-text .so { font-size: var(--t-title); font-weight: 600; color: var(--ink); border-left: 3px solid var(--worse); padding-left: 12px; }

  .checklist { background: var(--card); border: 1px solid var(--rule); border-radius: 12px; padding: 24px; }
  .checklist h3 { margin: 0 0 12px; font-size: var(--t-title); font-weight: 600; color: var(--acc-3); }
  .checklist li strong { color: var(--acc-3); }
  .checklist ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 12px; }
  .checklist li { display: flex; gap: 12px; align-items: baseline; }
  .checklist li span { color: var(--better); font-weight: 600; }
  .checklist a { font-size: var(--t-label); color: var(--faint); margin-left: 4px; }

  .footer { max-width: 1000px; margin: 0 auto; padding: 32px 20px 64px; border-top: 1px solid var(--rule); color: var(--muted); font-size: var(--t-label); }
  .footer h2 { font-size: var(--t-body); font-weight: 600; color: var(--acc-1); }
  .footer ul { padding-left: 18px; }
  .footer li { margin-bottom: 6px; }
  .footer td, .footer th { text-align: left !important; }
  code { font-size: 1em; font-weight: 600; }
</style>
