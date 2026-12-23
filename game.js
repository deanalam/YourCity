/* The rules of the game: every number, choice and explanation lives here.
   metrics: r = typical rent ($/mo), c = commute (min), j = jobs (thousands),
            l = money left after rent for the poorest fifth ($/mo)
   A choice has: cost ($M once), run ($M a year, negative = raises money), pop (approval jolt, fades),
   now = effect straight away, later = extra effect that arrives over `lag` years. */
const START = { r: 1900, c: 38, j: 210, l: 640 };
const CASH0 = 100, YEARLY = 20, LONG = 15;
const LEASE_ODDS = 0.6, FLOOD_ODDS = 0.4;

const PROBLEMS = [
{ id: 'housing', name: 'Housing', title: 'Rents are up 30% in five years',
  brief: 'Port Margin has added 9,000 jobs and only 2,000 homes. Tenants are packing city hall, and they vote.',
  ask: 'Ask of each choice: does it create more homes, or decide who gets the homes we already have?',
  choices: [
  { id: 'cap', name: 'Cap rent rises at 2% a year', cost: 2, run: 1, pop: 7, now: { r: -60, l: 35 }, later: { r: 120, l: -25, j: -1 }, lag: 8,
    how: 'Today’s tenants get certainty. Landlords still decide whether to keep renting.',
    out: 'Tenants who already have a lease are safer. Over the years some landlords sell or convert, so fewer rentals are left for newcomers.',
    win: 'Sitting tenants', pay: 'Future renters, landlords' },
  { id: 'zone', name: 'Allow apartments near stations', cost: 4, run: 0, pop: -10, now: { j: 1 }, later: { r: -125, l: 30, j: 4, c: -1 }, lag: 10,
    how: 'Legalize six-story buildings. Builders pay, but homes take years.',
    out: 'The neighbors are furious and the cranes are slow. Rents barely move in your term, then ease as homes open.',
    win: 'Future renters, builders', pay: 'Neighbors who liked it quiet' },
  { id: 'build', name: 'Fund 600 low-rent city homes', cost: 55, run: 1, pop: 4, now: { j: 0.5 }, later: { r: -30, l: 45 }, lag: 4,
    how: 'The city puts in about $90,000 a home. Modest rents repay the rest.',
    out: 'Six hundred households get a stable home, and the wider market gets a little slack. It uses a big share of your cash.',
    win: 'Lower-income households', pay: 'Taxpayers, and whatever else $55M could buy' },
  { id: 'vouch', name: 'Rent vouchers for 5,000 families', cost: 0, run: 14, pop: 3, now: { r: 20, l: 70 }, later: {}, lag: 1,
    how: 'About $230 a month each. Helps at once, and the bill comes every year.',
    out: 'The families who need it most feel it right away. More money is now chasing the same homes, so everyone else’s rent edges up.',
    win: 'Voucher families', pay: 'Taxpayers, renters without a voucher' } ],
  idea: ['Supply and demand', 'When homes are scarce, helping one renter outbid another does not end the shortage. More homes do, slowly. Quick relief and lasting relief are different tools.'],
  real: [['A 1994 rent control expansion in San Francisco made tenants nearly 20% likelier to stay put, but affected landlords cut rental supply by 15%, which raised rents citywide by 5.1%.', 'Diamond, McQuade and Qian', 'https://nber.org/papers/w24181'],
         ['Six years after Auckland allowed denser housing, one study estimates rents would have been about 28% higher without the change.', 'Greenaway-McGrevy', 'https://ideas.repec.org/p/cyc/wpaper/016.html']] },

{ id: 'traffic', name: 'Traffic', title: 'Downtown is stuck in traffic',
  brief: 'The average commute is up to 38 minutes. Every driver who joins the queue slows everyone behind, and nobody sends them a bill for it.',
  ask: 'Ask: once the road moves faster, who shows up to use it?',
  choices: [
  { id: 'road', name: 'Add two lanes to the ring road', cost: 60, run: 1, pop: 5, now: { c: -3, j: 1 }, later: { c: 3, j: 1 }, lag: 5,
    how: 'More room for cars. Fast relief and a ribbon to cut.',
    out: 'The first year is glorious. Then people who used to avoid rush hour come back to it, and the new lanes fill. More trips happen, but not faster ones.',
    win: 'Drivers at first, firms on the ring road', pay: 'Taxpayers, homes beside the road' },
  { id: 'toll', name: 'Charge $6 to drive downtown at rush hour', cost: 10, run: -12, pop: -10, now: { c: -3.5, l: -8 }, later: { c: -0.5 }, lag: 2,
    how: 'Puts a price on the delay each driver causes. Raises $12M a year.',
    out: 'Trips that could wait do wait, so the road moves. Talk radio calls for your resignation, and drivers with no alternative simply pay.',
    win: 'Bus riders, delivery firms, drivers in a hurry', pay: 'Drivers with fixed hours' },
  { id: 'bus', name: 'Bus lanes, and a bus every 6 minutes', cost: 18, run: 7, pop: 1, now: { c: -1, l: 18 }, later: { c: -1.5, j: 1, l: 7 }, lag: 2,
    how: 'A real alternative to the car. Drivers and wages cost money every year.',
    out: 'Riders save time within weeks, and most of the gain is theirs. Drivers grumble about the lost lane until the buses start to fill.',
    win: 'Bus riders, people without a car', pay: 'Taxpayers, drivers who lose a lane' },
  { id: 'free', name: 'Make every bus free', cost: 0, run: 10, pop: 6, now: { c: -0.2, l: 28 }, later: {}, lag: 1,
    how: 'Everyone likes free. The city gives up $10M a year in fares.',
    out: 'It is a real saving for people who already ride. Few drivers switch, because the fare was not what kept them in the car.',
    win: 'Existing bus riders', pay: 'Taxpayers' } ],
  idea: ['Externalities and induced demand', 'A free road is rationed by queueing. Add space and new trips fill it. A price makes drivers weigh the delay they cause, but it is only fair if there is another way to travel.'],
  real: [['In US cities, driving on interstates rises roughly in proportion to the lanes added. The same study found that more public transit did not cut driving either.', 'Duranton and Turner', 'https://repository.upenn.edu/real-estate_papers/3'],
         ['New York State reports 11% fewer vehicles in the toll zone and over $550M raised in the first year of its congestion charge.', 'Office of the Governor', 'https://www.governor.ny.gov/news/less-traffic-better-transit-its-first-anniversary-governor-hochul-celebrates-transformational']] },

{ id: 'stadium', name: 'Stadium', title: 'The Otters want a stadium, or they leave',
  brief: 'The team’s owner wants $70M by Friday and has photos taken in another city. Refuse both deals and the team goes.',
  ask: 'Ask: if fans did not spend $80 at the game, where would that $80 go?',
  choices: [
  { id: 'pay', name: 'Pay $70M for the stadium', cost: 70, run: 1, pop: 6, now: { j: 0.6 }, later: { j: -0.4 }, lag: 5, not: 'lease',
    how: 'The team stays. The owner keeps the ticket money.',
    out: 'Opening night is magic. Most of the spending has moved over from the city’s own restaurants and cinemas, so few of the jobs are new.',
    win: 'Fans, the owner', pay: 'Taxpayers, bars across town' },
  { id: 'lease', name: 'Offer land at a fair rent, no cash', cost: 4, run: -2, pop: 1, now: { j: 0.4 }, later: {}, lag: 1, not: 'pay',
    how: 'You call the bluff, partly. We put the odds the owner takes it at 6 in 10.',
    out: 'The owner sulks for a week, then signs. The team builds its own stadium and pays the city rent.',
    fail: 'The owner walks. The moving vans are on the front page, and fans blame you.',
    win: 'Fans, taxpayers', pay: 'The owner' },
  { id: 'kids', name: 'Fund 2,000 child care places', cost: 8, run: 12, pop: 3, now: { j: 1.2, l: 25 }, later: { j: 3, l: 20 }, lag: 8,
    how: 'Lets parents take work or more hours. $6,000 a place, every year.',
    out: 'Parents go back to work this year. The larger gain comes later, because those extra years of experience raise their pay.',
    win: 'Parents, employers', pay: 'Taxpayers, every year' },
  { id: 'shops', name: 'Cut small-business permits to 10 days', cost: 3, run: 1, pop: -1, now: { j: 0.6 }, later: { j: 1.4 }, lag: 4,
    how: 'Down from 90 days. Cheap and dull, and some neighbors will object.',
    out: 'No ribbon to cut, but a taco place, a bike shop and a nail salon open months sooner than they would have.',
    win: 'New owners, shoppers', pay: 'Neighbors, existing shops facing rivals' } ],
  idea: ['Opportunity cost', 'The true price of a stadium is the best other thing the same money could have done. Jobs you can photograph are easy to count. Jobs that moved from across town are not.'],
  real: [['A review of over 130 studies across 30 years found very limited local economic gains from teams and venues, even after counting civic pride.', 'Bradbury, Coates and Humphreys', 'https://econpapers.repec.org/RePEc:bla:jecsur:v:37:y:2023:i:4:p:1389-1431'],
         ['Quebec’s low-fee child care raised employment by 5 points among mothers of young children, and their earnings by 27% by age 50.', 'Baker, Gruber and Milligan', 'https://www.nber.org/digest/202610/subsidized-childcare-and-mothers-labor-outcomes-quebec']] },

{ id: 'budget', name: 'Budget hole', title: 'A downturn takes $25M a year',
  brief: 'City income falls by $25M a year. Your economist expects about half of it back in three years, and the other half never.',
  ask: 'Ask: is this a bad year or a new normal? And who really ends up paying each tax?',
  choices: [
  { id: 'land', name: 'Raise the tax on land', cost: 0, run: -22, pop: -9, now: { l: -4 }, later: { r: -15, j: 0.5 }, lag: 6,
    how: 'Taxes the plot, not the building. Raises $22M a year.',
    out: 'Nobody can move land to another city to avoid the tax. Owners pay it, loudly, and a few empty lots finally get built on.',
    win: 'Everyone who uses city services', pay: 'Landowners, including some retirees with little cash' },
  { id: 'sales', name: 'Add a cent to the sales tax', cost: 0, run: -22, pop: -4, now: { l: -28, j: -1 }, later: {}, lag: 1,
    how: 'A penny on the dollar. Hardly noticed, and raises $22M a year.',
    out: 'It passes quietly. Families who spend all they earn pay the biggest share of their income, and some shopping moves past the city line.',
    win: 'Landowners, high earners', pay: 'Lower-income shoppers, shops near the border' },
  { id: 'cut', name: 'Cut every department by 5%', cost: 0, run: -22, pop: -5, now: { l: -20, j: -1.3, c: 1 }, later: { j: -0.5, l: -5 }, lag: 4,
    how: 'Sounds even-handed. Saves $22M a year.',
    out: 'It trims the waste and the good programs alike. Buses run late, the clinic closes on Fridays, and laid-off staff spend less in town.',
    win: 'Taxpayers', pay: 'People who rely on services, city staff' },
  { id: 'borrow', name: 'Borrow $60M', cost: -60, run: 6, pop: 1, now: { j: 0.5 }, later: {}, lag: 1,
    how: 'Cash now, then $6M a year in repayments long after you leave.',
    out: 'You ride out the worst without cuts. That makes sense for the half of the gap that will close, and only delays the half that will not.',
    win: 'Residents today', pay: 'Residents in ten years' } ],
  idea: ['Who really pays', 'The person who hands over a tax is not always the one who bears it. A tax hurts growth most when people can dodge it, and it is hard to dodge a tax on land.'],
  real: [['When Danish land taxes changed in 2007, land prices adjusted by the full value of the future tax, so owners at the time bore it.', 'Høj, Jørgensen and Schou', 'https://ideas.repec.org/a/wly/fistud/v39y2018i2p365-380.html'],
         ['Across US states, the poorest fifth pay about 7% of income in sales and excise taxes. The top 1% pay about 1%.', 'ITEP', 'https://itep.org/whopays-7th-edition/']] },

{ id: 'flood', name: 'Flood risk', title: 'The river is rising, a little, every year',
  brief: 'River District holds 3,000 homes. A big flood has about a 1 in 20 chance each year, or 4 in 10 over the next decade. It would do roughly $150M of damage.',
  ask: 'Ask: what is a 40% chance of losing $150M worth paying to avoid?',
  choices: [
  { id: 'wall', name: 'Raise the levee', cost: 45, run: 1, pop: 4, now: {}, later: { j: 0.5 }, lag: 5,
    how: 'Makes a flood far less likely. People build more behind a wall.',
    out: 'River District sleeps better, and developers start sketching. If water ever does come over the top, there will be more in its way.',
    win: 'River District owners', pay: 'Taxpayers across the city' },
  { id: 'move', name: 'Buy out the 100 lowest homes', cost: 24, run: 0, pop: -4, now: { r: 2 }, later: {}, lag: 1,
    how: 'Pay families a fair price and give the land back to the river.',
    out: 'Some families are relieved, others are heartbroken. Whatever the river does now, those homes are not under it.',
    win: 'The most exposed families, future taxpayers', pay: 'Taxpayers, a tight housing market' },
  { id: 'marsh', name: 'Restore the marsh and widen drains', cost: 20, run: 1, pop: 2, now: {}, later: { l: 3 }, lag: 5,
    how: 'Soaks up part of a flood. Cheaper than a wall, and does less.',
    out: 'Herons move in. The marsh will take the edge off a flood, but it will not stop a big one.',
    win: 'River District, anyone who likes herons', pay: 'Taxpayers' },
  { id: 'price', name: 'Publish flood maps, price the risk', cost: 2, run: 0, pop: -5, now: { l: -3 }, later: {}, lag: 1,
    how: 'New buildings must meet flood rules. Owners see their true risk.',
    out: 'House prices in River District dip and phones ring. New building moves uphill, and owners start raising their boilers.',
    win: 'Future buyers', pay: 'Current River District owners' } ],
  idea: ['Expected value and moral hazard', 'A 40% chance of a $150M loss costs $60M on average, before counting the upheaval. And when people feel protected, or someone else covers the loss, they take on more risk.'],
  real: [['Federally funded river flood projects in the US, including buyouts of flood-prone buildings, returned about $7 for every $1 spent over their lifetime.', 'National Institute of Building Sciences', 'https://www.nibs.org/files/pdfs/ms_v3_grants_flood.pdf'],
         ['Researchers found that cities spread faster on floodplains behind levees than in the areas around them.', 'Nature Portfolio community post', 'https://communities.springernature.com/posts/quantifying-the-interplay-between-levee-construction-and-urban-expansion-within-the-floodplains']] }
];
const CH = {}; PROBLEMS.forEach((p, y) => p.choices.forEach(c => { CH[c.id] = c; c.year = y + 1; }));

/* Pairs of choices that help or hurt each other. */
const COMBOS = [
  { a: 'vouch', b: 'zone', later: { r: -25 }, lag: 10, good: 1, text: 'Vouchers and new homes work together. The extra spending now draws out building instead of only pushing up rents.' },
  { a: 'cap', b: 'zone', later: { r: 35 }, lag: 10, good: 0, text: 'Builders see the rent cap and worry it will reach them next, so fewer apartments get built than you hoped.' },
  { a: 'build', b: 'zone', later: { r: -20, l: 10 }, lag: 8, good: 1, text: 'With apartments allowed near stations, the city’s own homes go up taller and cheaper.' },
  { a: 'toll', b: 'bus', now: { c: -1.5, l: 12 }, good: 1, text: 'The charge clears the road for the buses, and the buses give drivers a way out of the charge. Each makes the other work better.' },
  { a: 'toll', b: 'road', later: { c: -2.5 }, lag: 5, good: 1, text: 'With a price on rush hour, the new lanes do not fill up. Oddly, with the charge in place you may not have needed them.' },
  { a: 'bus', b: 'free', now: { l: 6, c: 0.3 }, good: 1, text: 'Free and frequent is a hit. The buses are now so full that some riders wait for the next one.' },
  { a: 'zone', b: 'bus', later: { c: -1, j: 1, r: -20 }, lag: 8, good: 1, text: 'The apartments you allowed near stations now have a bus every 6 minutes. More people can live well without a car.' },
  { a: 'kids', b: 'bus', later: { j: 0.8 }, lag: 4, good: 1, text: 'Parents can now reach both the nursery and the job on one bus line.' },
  { a: 'land', b: 'zone', later: { r: -25, j: 1 }, lag: 8, good: 1, text: 'Taller buildings are legal and idle land now costs money to hold, so empty lots near stations get built on faster.' },
  { a: 'wall', b: 'price', good: 1, text: 'With the risk priced in, the levee no longer tempts people to pile in behind it.' },
  { a: 'borrow', b: 'cut', now: { l: 6 }, good: 1, text: 'The loan covers the temporary half of the gap and the cuts cover the lasting half. That matches each tool to its job.' },
  { a: 'borrow', b: 'land', now: { l: 4 }, good: 1, text: 'The loan covers the temporary half of the gap and the land tax covers the lasting half. That matches each tool to its job.' }
];

const has = (g, id) => g.picks.some(p => p.includes(id));
const comboOn = g => COMBOS.filter(k => has(g, k.a) && has(g, k.b));
const leaseOk = g => g.lease !== false;

/* Every effect in force, with the year it began. */
function effects(g) {
  const out = [];
  g.picks.forEach((ids, y) => {
    ids.forEach(id => { const c = CH[id]; if (id === 'lease' && !leaseOk(g)) out.push({ year: y + 1, now: {}, later: {}, lag: 1, pop: -6, cost: c.cost, run: 0 });
      else out.push({ ...c, year: y + 1 }); });
    if (y === 2 && !ids.includes('pay') && !ids.includes('lease')) out.push({ year: 3, now: { j: -0.3 }, later: { j: 0.3 }, lag: 4, pop: -6, cost: 0, run: 0 });
  });
  (g.heard || []).forEach((n, y) => { if (n) out.push({ year: y + 1, now: {}, later: {}, lag: 1, pop: Math.min(3, n) * 0.7, cost: 0, run: 0 }); }); // time spent listening
  comboOn(g).forEach(k => out.push({ now: k.now || {}, later: k.later || {}, lag: k.lag || 1, pop: 0, cost: 0, run: 0, year: Math.max(CH[k.a].year, CH[k.b].year) }));
  return out;
}
const slump = y => y < 4 ? 0 : y < 7 ? 25 : 12;
function yearly(g, y, fx = effects(g)) { return YEARLY - slump(y) - fx.reduce((s, e) => s + (e.year <= y ? e.run : 0), 0); }
/* Money in the bank in year y, after that year's choices are paid for. */
function cash(g, y, fx = effects(g)) {
  let m = CASH0; fx.forEach(e => { if (e.year <= y) m -= e.cost; });
  for (let t = 1; t < y; t++) m += yearly(g, t, fx);
  return m;
}
function flood(g) {
  let odds = FLOOD_ODDS, dmg = 150;
  if (has(g, 'wall')) { odds *= 0.25; if (!has(g, 'price')) dmg *= 1.5; }
  if (has(g, 'marsh')) { odds *= 0.85; dmg *= 0.75; }
  if (has(g, 'move')) dmg *= 0.7;
  if (has(g, 'price')) dmg *= 0.8;
  return { odds, dmg, expected: odds * dmg };
}
function metrics(g, y) {
  const fx = effects(g), m = { ...START };
  const d = Math.min(y, 5) + Math.max(0, y - 5) * 0.5;   // things slowly get worse if nobody acts
  m.r += 20 * d; m.c += 0.4 * d; m.l -= 5 * d;
  fx.forEach(e => { if (e.year > y) return; const f = Math.min(1, (y - e.year) / e.lag);
    for (const k in e.now) m[k] += e.now[k]; for (const k in e.later) m[k] += e.later[k] * f; });
  let cashNow = cash(g, Math.min(y, 5), fx), gap = 0;
  if (y > 5) { // after your term: unpaid bills become cuts, spare money becomes services
    let hit = 0;
    if (g.flooded === true) hit = flood(g).dmg; else if (g.flooded === undefined) hit = flood(g).expected;
    hit *= Math.min(1, (y - 5) / 10);
    m.j -= hit * 0.036; m.l -= hit * 0.48; m.r += hit * 0.3;
    const spare = yearly(g, y, fx) + (cashNow - hit) / 10;
    gap = spare;
    if (spare < 0) { m.l += spare * 1.6; m.j += spare * 0.14; m.c -= spare * 0.07; }
    else { m.l += spare * 1.1; m.j += spare * 0.08; }
  }
  return { ...m, cash: cashNow, spare: gap };
}
/* One number for how life is going, next to where the city started. */
const wellbeing = m => (START.r - m.r) / 10 + (START.c - m.c) * 3 + (m.j - START.j) * 2.2 + (m.l - START.l) / 5;
function approval(g, y) {
  let a = 52; effects(g).forEach(e => { if (e.year <= y) a += e.pop * Math.pow(0.78, y - e.year); });
  a += wellbeing(metrics(g, y)) * 0.26;
  const m = cash(g, y); if (m < 0) a += m * 0.15;
  return Math.max(5, Math.min(95, a));
}
const legacy = g => wellbeing(metrics(g, LONG)) - wellbeing(metrics({ picks: [[], [], [], [], []], flooded: g.flooded }, LONG));

function allowed(g, ids, y) { // y is 1-5
  if (ids.length > 2 || (ids.includes('pay') && ids.includes('lease'))) return false;
  const before = { ...g, picks: g.picks.slice(0, y - 1) };
  let c = cash(before, y); if (ids.includes('borrow')) c += 60;
  const cost = ids.reduce((s, id) => s + Math.max(0, CH[id].cost), 0);
  return cost === 0 || cost <= c;
}
/* A crowd of mayors who pick at random, for comparison. */
function randomMayors(n, seed = 7) {
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, out = [];
  while (out.length < n) {
    const g = { picks: [], lease: rnd() < LEASE_ODDS };
    for (let y = 1; y <= 5; y++) {
      const cs = PROBLEMS[y - 1].choices; let ids, t = 0;
      do { ids = cs.map(c => [rnd(), c.id]).sort((a, b) => a[0] - b[0]).slice(0, rnd() < .1 ? 0 : rnd() < .5 ? 1 : 2).map(x => x[1]); } while (!allowed(g, ids, y) && ++t < 40);
      g.picks.push(allowed(g, ids, y) ? ids : []);
    }
    out.push({ g, vote: approval(g, 5), legacy: legacy(g) });
  }
  return out;
}
if (typeof module !== 'undefined') module.exports = { PROBLEMS, CH, metrics, approval, legacy, randomMayors, cash, yearly, flood, wellbeing, comboOn, COMBOS };
