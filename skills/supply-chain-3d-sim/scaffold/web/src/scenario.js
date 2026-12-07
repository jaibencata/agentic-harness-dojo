// Scenario: every number the week runs on lives here, tagged by source.
//   C = stated in a call, meeting or notes   W = from the client's planning files   A = assumed here
// EXAMPLE CLIENT (fictional): Example Co., canned and bottled drinks. Replace it all with the
// client's own facts; keep ids in sync with tools/layout.py (sites, piles, lines).
import { T, DAY } from './core.js';
import CLIENT from '../../config/client.json' with { type: 'json' };

export { CLIENT };
export const SEED = 11;

// the client's process map, used to group assumptions and number the badges
export const STEPS = ['1 Procure', '2 Plan', '3 Make', '4 Distribute', '5 Sell'];

// ------------------------------------------------------------------ finished goods (per case)  [A numbers]
// bom: material use per case; family: changeovers inside a family are short, across families long
export const SKUS = {
  CITRUS12: { name: 'Citrus soda 12 oz cans (24 per case)', short: 'citrus cans', perPallet: 84, family: 'can', color: '#e0a526',
    bom: { syrup_citrus: 1.6, flavor: 0.04, can12: 24, lid: 24, tray: 1 } },
  COLA12: { name: 'Cola 12 oz cans (24 per case)', short: 'cola cans', perPallet: 84, family: 'can', color: '#a8452f',
    bom: { syrup_cola: 1.6, can12: 24, lid: 24, tray: 1 } },
  TEA16: { name: 'Iced tea 16 oz bottles (12 per case)', short: 'iced tea', perPallet: 75, family: 'bottle', color: '#c98a3c',
    bom: { tea_base: 1.4, flavor: 0.06, bottle16: 12, cap: 12, label: 12, tray: 1 } },
  JUICE8: { name: 'Apple juice boxes 8 oz (32 per case)', short: 'juice boxes', perPallet: 80, family: 'carton', color: '#7fbf6a',
    bom: { juice_base: 2.0, carton: 32, tray: 1 } },
};

// ------------------------------------------------------------------ materials
// metric: 'wos' (weeks of supply, the MRP's view), 'hours' (cover in hours, for daily-delivered fresh
// inputs), 'none' (not netted). load: the Blender pallet prototype drawn for it.
export const MATERIALS = {
  syrup_citrus: { name: 'Citrus syrup', unit: 'gal', perPallet: 275, load: 'load_totes', metric: 'wos' },
  syrup_cola: { name: 'Cola syrup', unit: 'gal', perPallet: 275, load: 'load_totes', metric: 'wos' },
  tea_base: { name: 'Tea concentrate', unit: 'gal', perPallet: 275, load: 'load_totes', metric: 'wos' },
  juice_base: { name: 'Juice concentrate', unit: 'gal', perPallet: 275, load: 'load_totes', metric: 'wos' },
  flavor: { name: 'Flavor concentrate', unit: 'lb', perPallet: 1500, load: 'load_drums', metric: 'wos' },
  can12: { name: '12 oz cans', unit: 'cans', perPallet: 8400, load: 'load_bottles', metric: 'wos' },
  bottle16: { name: '16 oz bottles', unit: 'bottles', perPallet: 3600, load: 'load_bottles', metric: 'wos' },
  lid: { name: 'Can lids', unit: 'lids', perPallet: 24000, load: 'load_closures', metric: 'wos' },
  cap: { name: 'Bottle caps', unit: 'caps', perPallet: 15000, load: 'load_closures', metric: 'wos' },
  label: { name: 'Bottle labels', unit: 'labels', perPallet: 40000, load: 'load_rolls', metric: 'wos' },
  carton: { name: 'Carton stock', unit: 'cartons', perPallet: 9600, load: 'load_rolls', metric: 'wos' },
  tray: { name: 'Shipping trays', unit: 'trays', perPallet: 750, load: 'load_corrugate', metric: 'wos' },
};

// ------------------------------------------------------------------ nodes (one per site with a building)
// kind: plant | comanufacturer | warehouse; cal: when its docks and forklifts work
export const NODES = {
  plant_a: { kind: 'plant', cal: 'plant3', lifts: 4 },
  plant_b: { kind: 'plant', cal: 'plant2', lifts: 3 },
  copack: { kind: 'comanufacturer', cal: 'copack', lifts: 2 },
  dc_east: { kind: 'warehouse', cal: 'wh', lifts: 4 },
  dc_west: { kind: 'warehouse', cal: 'wh', lifts: 4 },
};

// suppliers share depots on the board; the supplier's own name stays on every truck and PO
export const SUPPLIERS = {
  containers: { name: 'Can + bottle maker', depot: 'dep_cont' },
  ingredients: { name: 'Ingredients supplier', depot: 'dep_ingr' },
  packaging: { name: 'Lids + packaging supplier', depot: 'dep_pack' },
  corrugate: { name: 'Corrugate supplier', depot: 'dep_corr' },
};

// ------------------------------------------------------------------ shift calendars           [A]
const weekdays = (h0, h1) => [0, 1, 2, 3, 4].map((d) => [T(d, h0), T(d, h1)]);
export const CAL = {
  plant3: [[T(0, 6), T(5, 6)]],                       // 3 x 8 h, Monday 06:00 to Saturday 06:00
  plant3sat: [[T(0, 6), T(5, 14)]],                   // plus a Saturday day shift (only when a replan adds it)
  plant2: weekdays(6, 22),                            // 2 shifts, Monday to Friday
  copack: weekdays(6, 22),
  wh: [...weekdays(6, 22), [T(5, 6), T(5, 14)]],      // 3PLs: 2 shifts plus Saturday morning
  supplier: [[T(-1, 0), T(5, 18)]],                  // depots load trucks in these hours (defaults to always)
};

// ------------------------------------------------------------------ lines: rates, runs, calendars [A numbers]
// run = [sku, cases | 'rest', {destination: share}]; a line works through its runs in order
export const LINES = {
  A1: { node: 'plant_a', cal: 'plant3', rates: { CITRUS12: 62 }, runs: [['CITRUS12', 'rest', { dc_east: 0.6, dc_west: 0.4 }]] },
  A2: { node: 'plant_a', cal: 'plant3', rates: { CITRUS12: 62, COLA12: 62 }, runs: [['CITRUS12', 2400, { dc_east: 0.5, dc_west: 0.5 }], ['COLA12', 'rest', { dc_east: 0.5, dc_west: 0.5 }]] },
  A3: { node: 'plant_a', cal: 'plant3', rates: { TEA16: 52 }, runs: [['TEA16', 'rest', { dc_east: 0.6, dc_west: 0.4 }]] },
  A4: { node: 'plant_a', cal: 'plant3', rates: { TEA16: 52 }, runs: [['TEA16', 'rest', { dc_east: 0.4, dc_west: 0.6 }]] },
  B1: { node: 'plant_b', cal: 'plant2', rates: { CITRUS12: 58 }, runs: [['CITRUS12', 'rest', { dc_east: 0.3, dc_west: 0.7 }]] },
  B2: { node: 'plant_b', cal: 'plant2', rates: { TEA16: 52 }, runs: [['TEA16', 'rest', { dc_east: 0.4, dc_west: 0.6 }]] },
  B3: { node: 'plant_b', cal: 'plant2', rates: { COLA12: 58 }, runs: [['COLA12', 'rest', { dc_east: 0.4, dc_west: 0.6 }]] },
  P1: { node: 'copack', cal: 'copack', rates: { JUICE8: 42 }, runs: [['JUICE8', 'rest', { dc_west: 0.6, dc_east: 0.4 }]] },
  P2: { node: 'copack', cal: 'copack', rates: { JUICE8: 42 }, runs: [['JUICE8', 'rest', { dc_west: 0.6, dc_east: 0.4 }]] },
};
export const OEE = { mean: 0.86, cv: 0.06 };                        // speed losses per pallet       [A]
export const BREAKDOWN = { mtbfH: 52, repairMin: 45, cv: 0.6 };       // per line                      [A]
export const CHANGEOVER = { family: 40, other: 120, startup: 40 };    // minutes                       [A]
export const lineShort = (id) => 'Line ' + id.slice(1);

// ------------------------------------------------------------------ lanes (door to door, hours)    [A]
export const LANES = {
  'containers>plant_a': 5, 'containers>plant_b': 8,
  'ingredients>plant_a': 10, 'ingredients>plant_b': 7, 'ingredients>copack': 12,
  'packaging>plant_a': 20, 'packaging>plant_b': 16, 'packaging>copack': 9,
  'corrugate>plant_a': 3, 'corrugate>plant_b': 5, 'corrugate>copack': 4,
  'plant_a>dc_east': 9, 'plant_a>dc_west': 30, 'plant_b>dc_east': 14, 'plant_b>dc_west': 20,
  'copack>dc_east': 18, 'copack>dc_west': 6, 'plant_b>plant_a': 4, 'plant_a>plant_b': 4,
  'dc_east>mass': 4, 'dc_east>grocery': 5, 'dc_east>distrib': 3, 'dc_west>club': 4, 'dc_west>ecom': 2, 'dc_west>grocery': 6,
};
export const TEAM_OVER_H = 30;     // lanes of 30 h or more run with team drivers (no rest stop)   [A]
export const REST_OVER_H = 12;     // solo drivers on 12-30 h lanes take one 10 h rest at a layby   [A]
export const REST_H = 10;

// lane evidence: solid = the materials confirm the lane, dashed = they don't. Keyed 'from>to';
// 'supplier' covers every supplier lane.
export const LANE_EVIDENCE = {
  supplier: { solid: true, src: 'C', note: 'Example Co. buys cans, bottles, ingredients, lids, labels and trays for both plants; the co-packer gets juice concentrate, carton stock and trays from Example Co.' },
  'plant_a>dc_east': { solid: true, src: 'C', note: 'Plant A ships to both DCs every day.' },
  'plant_a>dc_west': { solid: true, src: 'C', note: 'Plant A ships to both DCs every day.' },
  'plant_b>dc_east': { solid: false, src: 'A', note: 'Where Plant B ships was not stated; both DCs assumed.' },
  'plant_b>dc_west': { solid: false, src: 'A', note: 'Where Plant B ships was not stated; both DCs assumed.' },
  'copack>dc_west': { solid: true, src: 'C', note: 'The co-packer ships juice boxes to DC West.' },
  'copack>dc_east': { solid: false, src: 'A', note: 'A share of juice boxes to DC East is assumed.' },
  'plant_b>plant_a': { solid: false, src: 'A', note: 'An inter-plant shuttle is possible but not part of the normal week.' },
  'dc_east>mass': { solid: true, src: 'C', note: 'The mass retailer picks up at DC East.' },
  'dc_east>distrib': { solid: true, src: 'C', note: 'The convenience distributor picks up at DC East.' },
  'dc_east>grocery': { solid: false, src: 'A', note: 'Grocery is served from both DCs (assumed split).' },
  'dc_west>grocery': { solid: false, src: 'A', note: 'Grocery is served from both DCs (assumed split).' },
  'dc_west>club': { solid: true, src: 'C', note: 'The club store picks up pallet programs at DC West.' },
  'dc_west>ecom': { solid: true, src: 'W', note: 'E-commerce orders ship from DC West (order file).' },
};

// ------------------------------------------------------------------ stock + buying                [A]
// cover: floor stock at Monday 00:00 in weeks of that node's plan; perWeek: regular deliveries per
// node (spread over the weekdays); pallets: pallets per truck
export const STOCK_POLICY = {
  syrup_citrus: { cover: 0.8, perWeek: { plant_a: 3, plant_b: 2 }, from: ['ingredients'], pallets: 18 },
  syrup_cola: { cover: 0.9, perWeek: { plant_a: 1, plant_b: 2 }, from: ['ingredients'], pallets: 18 },
  tea_base: { cover: 0.9, perWeek: { plant_a: 3, plant_b: 3 }, from: ['ingredients'], pallets: 18 },
  juice_base: { cover: 0.8, perWeek: { copack: 2 }, from: ['ingredients'], pallets: 18 },
  flavor: { cover: 2.0, perWeek: { plant_a: 1, plant_b: 1 }, from: ['ingredients'], pallets: 20 },
  can12: { cover: 0.7, perWeek: { plant_a: 4, plant_b: 3 }, from: ['containers'], pallets: 26 },
  bottle16: { cover: 0.7, perWeek: { plant_a: 3, plant_b: 2 }, from: ['containers'], pallets: 26 },
  lid: { cover: 1.5, perWeek: { plant_a: 1, plant_b: 1 }, from: ['packaging'], pallets: 26 },
  cap: { cover: 2.0, perWeek: { plant_a: 1, plant_b: 1 }, from: ['packaging'], pallets: 26 },
  label: { cover: 2.5, perWeek: { plant_a: 1, plant_b: 1 }, from: ['packaging'], pallets: 26 },
  carton: { cover: 1.5, perWeek: { copack: 1 }, from: ['packaging'], pallets: 26 },
  tray: { cover: 1.1, perWeek: { plant_a: 3, plant_b: 2, copack: 2 }, from: ['corrugate'], pallets: 26 },
};
// node:material -> weeks of cover at Monday 00:00, overriding the policy (the story lives here)
export const COVER_OVERRIDE = { 'plant_a:lid': 0.12, 'plant_b:lid': 2.4, 'plant_b:tea_base': 0.27, 'copack:tray': 0.35 };
export const LEAD_WEEKS = { syrup_citrus: 2, syrup_cola: 2, tea_base: 2, juice_base: 2, flavor: 4, can12: 3, bottle16: 3, lid: 10, cap: 6, label: 4, carton: 6, tray: 2 };

// imperfect inbounds this week. nth = which regular delivery (0-based) of that node + material
//   short:   arrives at fillRate of the ordered quantity
//   late:    arrives lateH hours after its slot
//   pastDue: an extra PO the MRP counts as this week's supply; it ships at shipAt (null = not this week)
//            and a what-if 'expedite' action can book its truck
export const ISSUES = [
  { id: 'copack-trays', type: 'short', supplier: 'corrugate', node: 'copack', material: 'tray', nth: 0, fillRate: 0.4,
    text: "The corrugate supplier's Monday truck to the co-packer arrives 60% short", short: 'Co-packer trays 60% short' },
  { id: 'plantb-tea', type: 'late', supplier: 'ingredients', node: 'plant_b', material: 'tea_base', nth: 1, lateH: 8,
    text: "The ingredients supplier's Wednesday tea-concentrate truck reaches Plant B 8 h late", short: 'Tea concentrate 8 h late' },
  { id: 'plant-a-lids-pastdue', type: 'pastDue', supplier: 'packaging', node: 'plant_a', material: 'lid', qty: 144000, po: 'PO 5172',
    dueWasT: T(-7, 8), shipAt: null, text: 'Past-due can lids reach Plant A', short: 'Past-due lids land', callout: 'Can lids · past-due PO' },
];

// already on the road at Monday 00:00 (left last week): [from, to, sku or material, qty, left at]
export const CARRY_IN = {
  inbound: [['ingredients', 'plant_a', 'syrup_citrus', 4950, T(-1, 16)], ['containers', 'plant_b', 'can12', 134400, T(-1, 20)]],
  transfers: [['plant_a', 'dc_west', [['CITRUS12', 840], ['TEA16', 750]], T(-1, 8)], ['plant_b', 'dc_east', [['TEA16', 900], ['COLA12', 504]], T(-1, 14)]],
};

// ------------------------------------------------------------------ the planning files (MRP view)    [W pattern, A numbers]
export const MRP_FILES = {
  own: { name: 'MRP · own plants', nodes: ['plant_a', 'plant_b'] },
  cp: { name: 'Co-packer material sheet', nodes: ['copack'] },
};
// rows the file nets as available although the floor can't use them (location dropped, holds, 3PL)
export const POOLED_EXTRA = {
  own: {
    lid: [{ what: 'QA hold lot at Plant A (coating defect)', qty: 72000 }, { what: 'overflow at DC West (3PL)', qty: 1560000 }],
    can12: [{ what: 'overflow at DC West (3PL)', qty: 210000 }],
  },
  cp: {
    tray: [{ what: 'trays held at the corrugate supplier (vendor-managed)', qty: 32000 }],
  },
};
// open lines the export still carries; the file re-dates them into this week
export const STALE_PO = {
  own: { lid: [{ po: 'PO 5139', qty: 120000, dueWas: 'Oct 6', note: 'balance of a short shipment; ships next week' }] },
  cp: {},
};
export const WOS_RULES = { amber: 4, red: 2, cap: 52, wosMin: 4, openWeeks: 2 };   // the files' colours; later weeks' POs already open  [W]

// ------------------------------------------------------------------ warehouses + orders               [A numbers, C channels]
export const DC_STOCK = {
  dc_east: { CITRUS12: 2600, COLA12: 1300, TEA16: 2900, JUICE8: 850 },
  dc_west: { CITRUS12: 1600, COLA12: 950, TEA16: 2100, JUICE8: 1300 },
};
const days = (list, f) => list.map((d, i) => f(d, i));
export const ORDERS = [
  ...days([0, 1, 2, 3, 4, 5], (d, i) => ({ id: 'MA-' + (i + 1), customer: 'mass', wh: 'dc_east', due: T(d, 10),
    lines: d === 5 ? { CITRUS12: 480, TEA16: 500 } : { CITRUS12: 850, TEA16: 700, COLA12: 320, JUICE8: 180 } })),
  ...days([0, 2, 4], (d, i) => ({ id: 'DI-' + (i + 1), customer: 'distrib', wh: 'dc_east', due: T(d, 14), lines: { CITRUS12: 320, TEA16: 380, COLA12: 220 } })),
  ...days([1, 3], (d, i) => ({ id: 'GE-' + (i + 1), customer: 'grocery', wh: 'dc_east', due: T(d, 12), lines: { CITRUS12: 380, TEA16: 600, JUICE8: 200 } })),
  ...days([0, 2, 4], (d, i) => ({ id: 'CL-' + (i + 1), customer: 'club', wh: 'dc_west', due: T(d, 9), lines: { CITRUS12: 1150, JUICE8: 600 } })),
  ...days([0, 1, 2, 3, 4, 5], (d, i) => ({ id: 'EC-' + (i + 1), customer: 'ecom', wh: 'dc_west', due: d === 5 ? T(d, 11) : T(d, 15), lines: { CITRUS12: 180, TEA16: 160, COLA12: 110, JUICE8: 240 } })),
  ...days([0, 2, 4], (d, i) => ({ id: 'GW-' + (i + 1), customer: 'grocery', wh: 'dc_west', due: T(d, 12), lines: { CITRUS12: 300, TEA16: 480, COLA12: 160, JUICE8: 150 } })),
];
export const PICK_LEAD_H = 5;             // orders are picked and staged this far ahead          [A]
export const MAX_WAIT_H = 3;              // a customer truck waits this long, then leaves short  [A]
export const ON_TIME_GRACE_MIN = 90;      // on time = complete within 90 min of the appointment  [A]

// ------------------------------------------------------------------ demand events (midweek surprises)  [C pattern, A numbers]
export const EVENTS = [
  {
    id: 'promo', label: 'promo', at: T(2, 10), kind: 'bad', site: 'dc_east',
    text: 'The mass retailer confirms an end-cap promo: 3,000 extra cases of citrus soda for Friday and Saturday',
    short: 'Promo confirmed',
    orders: [
      { id: 'PR-1', customer: 'mass', wh: 'dc_east', due: T(4, 12), lines: { CITRUS12: 1000 } },
      { id: 'PR-2', customer: 'mass', wh: 'dc_east', due: T(4, 16), lines: { CITRUS12: 1000 } },
      { id: 'PR-3', customer: 'mass', wh: 'dc_east', due: T(5, 9), lines: { CITRUS12: 1000 } },
    ],
    replan: { after: 40, line: 'A1', dest: { dc_east: 1 }, cal: 'plant3sat', site: 'plant_a',
      text: 'Replan: Plant A line 1 output all to DC East, Saturday shift added' },
    pulses: [
      [0, 30, 'sales', 'sop', 'Promo confirmed: 3,000 cases of citrus soda for Friday-Saturday', 'event'],
      [5, 40, 'sales', 'site:dc_east', 'Promo orders', 'event'],
      [40, 35, 'sop', 'site:plant_a', 'Replan: line 1 all to DC East + Saturday', 'event'],
      [70, 30, 'sop', 'mrp_own', 'MRP re-run with the promo', 'event'],
      [115, 30, 'mrp_own', 'buyers', 'Can lids still read fine: no shortage flag', 'event'],
      [155, 25, 'buyers', 'erp', 'Extra lid PO for week 2', 'event'],
    ],
  },
];

// ------------------------------------------------------------------ the regular planning cycle (information)  [C cycle, A times]
// [time, minutes, from, to, label, kind]; 'site:<id>' is where a plan or PO lands on the board
export const PLANNING = [
  [T(0, 7), 35, 'sop', 'site:plant_a', 'Weekly production plan', 'plan'],
  [T(0, 7, 5), 35, 'sop', 'site:plant_b', 'Weekly production plan', 'plan'],
  [T(0, 7, 10), 35, 'sop', 'site:copack', 'Weekly production plan', 'plan'],
  [T(0, 7, 40), 30, 'sop', 'mrp_own', 'Material demand, own plants', 'plan'],
  [T(0, 7, 45), 30, 'sop', 'mrp_cp', 'Material demand, co-packer', 'plan'],
  [T(0, 8, 30), 30, 'mrp_own', 'buyers', 'Shortage flags only, no order quantities', 'plan'],
  [T(0, 8, 35), 30, 'mrp_cp', 'buyers', 'Co-packer sheet: flags only', 'plan'],
  [T(0, 9, 20), 25, 'buyers', 'erp', 'POs for later weeks', 'plan'],
  ...['dep_cont', 'dep_ingr', 'dep_pack', 'dep_corr'].map((d, i) => [T(0, 10, i * 8), 45, 'erp', 'site:' + d, 'New POs for later weeks', 'plan']),
  ...[0, 1, 2, 3, 4].flatMap((d) => ['plant_a', 'plant_b', 'copack'].map((p) => [T(d, 17, 40), 20, 'erp', 'site:' + p, 'Transfer orders for the 18:00 trucks', 'to'])),
];
export const PLANNING_NOTE = 'Weekly planning run: production plan → MRP → buyers → ERP';

// finished-goods dispatch from plants to DCs                                                    [A]
export const DISPATCH = { fullTruck: 26, cutoffs: [...[0, 1, 2, 3, 4].map((d) => T(d, 18)), T(5, 8), T(5, 15)], minPallets: 6 };

// ------------------------------------------------------------------ the what-if (one planner move on Monday)  [A]
export const WHAT_IF = {
  id: 'reallocate-lids',
  title: 'Move can lids from Plant B to Plant A on Monday',
  move: 'Monday 08:00, a planner checks the floor instead of the file: Plant A has can lids for about 14 hours, Plant B for more than two weeks. A transfer order moves 6 pallets (144,000 lids) from Plant B to Plant A on a 4-hour shuttle.',
  why: "Plant A's two can lines make most of the week's citrus soda; without lids they stop Monday night, and Wednesday's promo needs citrus soda at DC East by Friday.",
  lock: 'Allowed: the stock is already on an own floor, so no supplier PO changes.',
  cost: 'One shuttle truck and a few forklift hours at Plant B.',
  costUsd: 1100,                 // assumed, for comparing moves
  actions: [{ type: 'transfer', from: 'plant_b', to: 'plant_a', material: 'lid', qty: 144000, at: T(0, 8, 30),
    text: 'Can lids from Plant B reach Plant A', short: 'Lids land at Plant A', callout: 'Can lids from Plant B' }],
  pulses: [
    [T(0, 8, 5), 25, 'buyers', 'erp', 'Floor check: Plant A out of can lids tonight', 'move'],
    [T(0, 8, 30), 40, 'erp', 'site:plant_b', 'Transfer order: 6 pallets of can lids to Plant A', 'move'],
  ],
  note: { t: T(0, 8, 5), text: 'Planner moves 144,000 can lids from Plant B to Plant A', short: 'Lids moved' },
  watch: { line: 'A1', event: 'promo', eventLabel: 'promo orders on time' },
  next: "The orders still late wait on juice boxes at DC West: the co-packer's short-shipped trays are the next constraint, so the next Monday move is a corrugate expedite to the co-packer.",
  chip: 'lids moved Monday',
  // other Monday moves a planner would weigh. Each is simulated the same way (one move on top of
  // the baseline); the page compares them and replays the one the viewer picks.
  alternatives: [{
    id: 'expedite-lids',
    title: 'Expedite the past-due lid PO on Monday',
    move: "Monday 08:00, a buyer works the past-due lines. PO 5172 for Plant A's can lids is made at the supplier, but no pickup is booked. The buyer pays for a team truck that leaves Monday 13:00.",
    why: 'The supplier lane is 20 hours door to door with a rest stop; two drivers skip the rest, so the lids land late Monday evening.',
    lock: 'Allowed: the PO is past due and no truck has left for it.',
    cost: 'One expedited team truck (assumed premium).',
    costUsd: 4200,
    actions: [{ type: 'expedite', issue: 'plant-a-lids-pastdue', shipAt: T(0, 13), team: true,
      text: 'Expedited can lids reach Plant A', short: 'Expedited lids land', callout: 'Can lids · expedited' }],
    pulses: [
      [T(0, 8, 5), 25, 'buyers', 'erp', 'Past-due lid PO: made, no pickup booked', 'move'],
      [T(0, 8, 30), 40, 'erp', 'site:dep_pack', 'Expedite PO 5172: team truck Monday 13:00', 'move'],
    ],
    note: { t: T(0, 8, 5), text: 'Buyer books a team truck for the past-due lid PO', short: 'Lid PO expedited' },
    next: "Plant A's can lines still stop Monday evening until the truck lands; the lids already at Plant B were four hours away.",
    chip: 'lid PO expedited Monday',
  }],
  // moves a planner would raise that the model does not replay, and why
  considered: [
    { title: 'Pull the lids the file shows at DC West (3PL)', cost: 'One truck plus 3PL handling',
      why: 'Not replayed: the overflow row has no confirmed count or location at the 3PL, so it is not known whether the lids are there.' },
    { title: 'Run the can lines on other products until lids land', cost: 'Two changeovers',
      why: 'Not replayed: cola also needs can lids and the can lines have no bottle rate, so it is a line-plan change the plants would have to confirm.' },
  ],
};

// the result card: the stock and line the story turns on (optional; these are also the defaults)
export const RESULT = { stock: 'plant_a:lid', line: 'A1', at: T(0, 8), move: 'Move 144,000 can lids from Plant B on Monday' };

// what the week must show (tools/audit.mjs fails when it doesn't): write these once the story works,
// so later edits that break it are caught
export const EXPECT = {
  baselineLate: [5, 9], whatIfLateMax: 4, whatIfLostBelow: 60,
  baselineKeys: ['Plant A out of can lids', 'Promo confirmed', 'Promo orders leave short'],
  whatIfKeys: ['Lids land at Plant A', 'All promo orders on time'],
  tags: ['plant_a:lid', 'copack:tray'],
};

// ------------------------------------------------------------------ the 2D planning-files panel
// id: pulses use it; fid: an MRP file (shows file-vs-floor rows); input: drawn dashed
export const FILES = [
  { id: 'sales', title: 'Sales + key accounts', role: 'Promos and orders; an input to the plan', input: true, idle: 'No promo pending',
    facts: [['C', 'Promos are confirmed late in the week before they ship; citrus soda is the promo item.']] },
  { id: 'sop', title: 'Weekly production plan', role: 'Spreadsheet: SKU × line × week', idle: 'Next run Mon 07:00',
    facts: [['C', 'Planning sets production by SKU and line every Monday.'], ['W', 'The plan is a production grid, not a forecast.']] },
  { id: 'mrp_own', fid: 'own', title: 'MRP · own plants', role: 'Nets pooled stock and open POs; flags only', idle: 'Runs Mon 08:00',
    facts: [['W', 'One file for both plants: location is dropped, so Plant B’s floor, a QA-hold lot and 3PL overflow read as available to Plant A.'], ['W', 'Open lines are re-dated to this week; order quantities are empty.']] },
  { id: 'mrp_cp', fid: 'cp', title: 'Co-packer material sheet', role: 'Shared weekly by the co-packer', idle: 'Arrives Mon 08:00',
    facts: [['W', 'Counts trays the corrugate supplier holds for the co-packer as on hand.']] },
  { id: 'buyers', title: 'Buyers (off-file)', role: 'Pick quantity and week outside the files', idle: 'Open POs to chase',
    facts: [['W', 'Buyers decide quantities outside the files and key POs in the ERP (inferred from the empty order rows).']] },
  { id: 'erp', title: 'ERP', role: 'POs and transfer orders', idle: 'Waiting for POs',
    facts: [['C', 'POs to suppliers and transfer orders between sites live in the ERP.']] },
];

// ------------------------------------------------------------------ facts shown on the cards
export const SITE_FACTS = {
  plant_a: { role: 'Own plant, the largest', facts: [['C', 'Four lines: two can lines and two bottle lines.'], ['C', 'Can lines need a lid per can; bottle lines use screw caps.'], ['A', '3 x 8 h shifts, Monday 06:00 to Saturday 06:00.']] },
  plant_b: { role: 'Own plant', facts: [['C', 'Three lines: citrus cans, iced tea bottles and cola cans.'], ['A', '2 shifts, Monday to Friday.']] },
  copack: { role: 'Co-packer (contract filler)', facts: [['C', 'Fills all juice boxes; Example Co. supplies juice concentrate, carton stock and trays.'], ['A', '2 shifts, Monday to Friday.']] },
  dc_east: { role: '3PL warehouse', facts: [['C', 'The mass retailer and the convenience distributor pick up here.'], ['A', '2 shifts plus Saturday morning; orders staged 5 h ahead.']] },
  dc_west: { role: '3PL warehouse', facts: [['C', 'The club store picks up here; e-commerce ships from here.'], ['A', '2 shifts plus Saturday morning.']] },
  dep_cont: { role: 'Supplier', facts: [['C', 'Aluminium cans and PET bottles for both plants.']] },
  dep_ingr: { role: 'Supplier', facts: [['C', 'Syrups, tea and juice concentrate in totes; flavor concentrate in drums.']] },
  dep_pack: { role: 'Supplier', facts: [['C', 'Can lids, bottle caps, labels and carton stock.'], ['W', 'PO 5139 for Plant A lids was short-shipped; the file still shows the balance as due this week.'],
    ['A', 'PO 5172 for Plant A lids is past due: made, but no pickup is booked. The file still counts it as this week.']] },
  dep_corr: { role: 'Supplier', facts: [['C', 'Shipping trays for all three plants.']] },
  mass: { role: 'Customer · mass retail', facts: [['C', 'Daily pickups at DC East; runs end-cap promos on citrus soda.']] },
  grocery: { role: 'Customer · grocery', facts: [['A', 'Served from both DCs.']] },
  club: { role: 'Customer · club store', facts: [['C', 'Pallet programs, picked up at DC West.']] },
  ecom: { role: 'Customer · e-commerce', facts: [['W', 'Daily marketplace orders from DC West.']] },
  distrib: { role: 'Customer · distributor', facts: [['C', 'Serves convenience stores; picks up at DC East.']] },
};
export const LINE_FACTS = {
  A1: [['C', 'Can line; the promo item runs here.']],
  A2: [['C', 'Can line that also runs cola.']],
  P1: [['C', 'Juice-box filler at the co-packer.']],
  P2: [['C', 'Juice-box filler at the co-packer.']],
};

// ------------------------------------------------------------------ status thresholds for badges   [A]
export const THRESHOLDS = {
  stopAmberMin: 30, stopRedMin: 120,       // a line stop under 30 min is routine
  dcDueAmberMin: 45, dcDueRedMin: 120,     // an order still loading this long after its appointment
  doorWaitAmberMin: 45, doorWaitRedMin: 150,
  hoursAmber: 12, hoursRed: 3, lateTruckMin: 60,   // 'hours' materials: flag only when a truck is overdue
};

// crews per shift                                                                                 [A]
export const CREW = { checkersPerDC: 2 };

// ------------------------------------------------------------------ assumptions by process step (shown on the page)
export const ASSUMPTIONS = [
  { step: '1 Procure', items: [
    ['C', 'Example Co. buys cans, bottles, ingredients, lids, labels and trays for both plants and for the co-packer.'],
    ['W', 'The planning file pools both plants, a QA-hold lot and 3PL overflow as available, and re-dates open POs into the current week.'],
    ['A', 'Plant A starts the week with can lids for about 14 hours of its two can lines; its next lid truck is Wednesday morning.'],
    ['A', 'A past-due lid PO for Plant A is made at the supplier but has no pickup booked; the file counts it as this week.'],
    ['A', "The corrugate supplier's Monday truck to the co-packer arrives 60% short; the Wednesday tea-concentrate truck to Plant B is 8 h late."],
    ['A', 'Transit times, truck sizes (18-26 pallets) and delivery days are assumed; solo drivers on 12-30 h lanes take a 10 h rest at a layby.'],
  ] },
  { step: '2 Plan', items: [
    ['C', 'A weekly production plan by SKU and line, then an MRP run, then buyers key POs in the ERP.'],
    ['W', 'The MRP flags shortages but never sizes an order.'],
    ['A', "The plan runs Monday 07:00-10:00; Wednesday's promo sets off a replan, an MRP re-run and an extra PO for next week."],
  ] },
  { step: '3 Make', items: [
    ['C', 'Plant A: two can lines and two bottle lines; Plant B: citrus cans, iced tea and cola; the co-packer fills juice boxes.'],
    ['A', 'Rates 42-62 cases an hour; speed losses around 14%; changeovers 40 min within a family, 120 min across; a breakdown every ~52 running hours, 45 min to fix.'],
  ] },
  { step: '4 Distribute', items: [
    ['C', 'Two 3PL warehouses; the mass retailer and convenience distributor at DC East, club and e-commerce at DC West, grocery from both.'],
    ['A', 'Plants dispatch at 18:00 or when 26 pallets wait; warehouses work 2 shifts plus Saturday morning and stage orders 5 h ahead.'],
  ] },
  { step: '5 Sell', items: [
    ['A', '23 regular orders plus 3 promo orders confirmed Wednesday 10:00 for Friday and Saturday.'],
    ['A', 'Customer trucks wait up to 3 h for missing cases, then leave short; late = not complete within 90 minutes of the appointment.'],
    ['A', 'Customers are drawn as end points: their trucks start and finish there.'],
  ] },
];
