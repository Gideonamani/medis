/**
 * The rules of Quick Fire, with no page or 3D code so they can be tested on their own.
 *
 * A clue names a part, or gives its function, material, type, shape or location, and the player taps
 * that part on the O-320-D2J engine. Each clue fits one part only, unless `also` names another.
 *
 * Where the FAA handbook and the class slides differ, the handbook wins.
 */
import { pickTargets } from './arcade-game.ts';

export const QUICK_ROUND = 10;

/** One group of meshes that answers together and moves together in the exploded view. */
export interface QuickPart {
  id: string;
  /** Matches the model's node names, as three.js writes them. The first to match has the node. */
  match: RegExp;
  /** How far it moves when the engine explodes, in metres: forward, up, and out from the crankshaft. */
  apart: readonly [forward: number, up: number, out: number];
}

const part = (id: string, match: RegExp, forward: number, up: number, out: number): QuickPart =>
  ({ id, match, apart: [forward, up, out] });

export const QUICK_PARTS: readonly QuickPart[] = [
  part('crankcase', /^Crankcase_/, 0, 0, 0.05),
  part('crank-gear', /^Crankshaft__rear/, -0.05, 0.34, 0),
  part('crankshaft', /^(crankshaft_|Crankshaft__)/, 0, 0.34, 0),
  part('cam-gear', /^Valvetrain__(camshaft_gear|cam_gear_bolt)/, -0.12, 0.6, 0),
  part('camshaft', /^Valvetrain__camshaft/, 0, 0.6, 0),
  part('tappet', /^Valvetrain__(tappet|hydraulic|pushrod_socket)/, 0, 0.7, 0),
  part('idler-gear', /^Valvetrain__idler/, -0.2, 0.5, 0),
  part('rod', /^PistonRod_Cyl\d__conrod/, 0, 0.34, 0.03),
  part('rings', /^PistonRod_Cyl\d__piston_ring/, 0, 0.34, 0.09),
  part('pin', /^PistonRod_Cyl\d__piston_(wrist|pin)/, 0, 0.44, 0.09),
  part('piston', /^cyl-\d-piston/, 0, 0.34, 0.09),
  part('barrel', /^Cylinder_\d_·_(nitrided|installed_base)/, 0, 0, 0.2),
  part('head', /^Cylinder_\d_·_(cast_head|spark_plug_insert|exhaust_pad)/, 0, 0, 0.34),
  part('intake-valve', /^cyl-\d-intake-valve/, 0, 0.24, 0.28),
  part('exhaust-valve', /^cyl-\d-exhaust-valve/, 0, 0.24, 0.28),
  part('valve-seat', /_seat$/, 0, 0, 0.34),
  part('spring', /^Cylinder_\d_·_\w+_(outer|inner)_spring$/, 0, 0.24, 0.38),
  part('retainer', /(lower_spring_seat|upper_retainer|keeper|rotator)/, 0, 0.24, 0.42),
  part('valve-guide', /_guide$/, 0, 0, 0.34),
  part('rocker-shaft', /rocker_(shaft|support|thrust)/, 0, 0.24, 0.56),
  part('rocker', /_rocker_(\d|arm)/, 0, 0.24, 0.5),
  part('rocker-cover', /(rocker_cover|cover_screw)/, 0, 0, 0.46),
  part('pushrod-tube', /(pushrod_shroud|shroud_\d_seal)/, 0, 0.08, 0.24),
  part('pushrod', /pushrod_\d$/, 0, 0.18, 0.24),
  part('oil-return', /(oil_drain_tube|drain_hose|oil_drain_elbow)/, 0, -0.2, 0.38),
  part('spark-plug', /^SparkPlug__.*upper/, 0, 0.07, 0.34),
  part('spark-plug', /^SparkPlug__/, 0, -0.09, 0.34),
  part('ring-gear', /^StarterRing/, 0.2, 0, 0),
  part('oil-pump', /^AccHousing__.*(Oil_pump)/, -0.3, 0.3, 0),
  part('accessory', /^AccHousing__/, -0.24, 0, 0),
  part('screen', /uction_screen/, -0.32, -0.14, 0),
  part('drain-plug', /_Drain_/, 0, -0.24, 0),
  part('sump', /(Oil_sump|_(forward|rear)_(port|starboard)$)/, 0, -0.16, 0),
  part('carburetor', /^(10-|.*Carb)/, 0, -0.32, 0),
  part('magneto', /^Slick_/, -0.44, 0, 0),
  part('alternator', /^C\d+P_/, 0.34, 0, 0),
  part('starter', /^MZ_/, 0.34, 0, 0),
  part('dipstick', /(Oil_filler|Oil_gage|Oil_level)/, -0.24, 0.34, 0),
  part('oil-filter', /oil_filter/, -0.38, 0.14, 0),
  part('breather', /breather/, -0.28, 0.1, 0),
  part('harness', /^(Harness|Support)/, -0.42, 0.72, 0),
  part('intake-pipe', /(intake_(hose|clamp|flange|bolt)|induction_pipe)/, 0, -0.2, 0.3),
];

/** Hardware, drawn cues and flow shapes: not in the game, and named like the part they belong to. */
const LEFT_OUT = /^Hw_|ribbon|_#\d$|terminal_cue|motion_helper/;

export function quickPartOf(nodeName: string): QuickPart | undefined {
  return LEFT_OUT.test(nodeName) ? undefined : QUICK_PARTS.find(({ match }) => match.test(nodeName));
}

export const QUICK_NAMES: Readonly<Record<string, string>> = {
  crankcase: 'Crankcase',
  crankshaft: 'Crankshaft',
  'crank-gear': 'Crankshaft gear',
  rod: 'Connecting rod',
  piston: 'Piston',
  pin: 'Piston pin',
  rings: 'Piston rings',
  barrel: 'Cylinder barrel',
  head: 'Cylinder head',
  'intake-valve': 'Intake valve',
  'exhaust-valve': 'Exhaust valve',
  'valve-seat': 'Valve seat',
  'valve-guide': 'Valve guide',
  spring: 'Valve springs',
  retainer: 'Valve spring retainer',
  rocker: 'Rocker arm',
  'rocker-shaft': 'Rocker shaft',
  'rocker-cover': 'Rocker box cover',
  pushrod: 'Push rod',
  'pushrod-tube': 'Push rod tube',
  camshaft: 'Camshaft',
  'cam-gear': 'Camshaft gear',
  'idler-gear': 'Idler gear',
  tappet: 'Hydraulic tappet',
  accessory: 'Accessory housing',
  sump: 'Oil sump',
  'drain-plug': 'Oil drain plug',
  screen: 'Oil suction screen',
  'oil-pump': 'Oil pump',
  'oil-filter': 'Oil filter',
  'oil-return': 'Oil return line',
  dipstick: 'Oil dipstick',
  breather: 'Crankcase breather',
  magneto: 'Magneto',
  harness: 'Ignition harness',
  'spark-plug': 'Spark plug',
  carburetor: 'Carburetor',
  'intake-pipe': 'Intake pipe',
  starter: 'Starter motor',
  'ring-gear': 'Starter ring gear',
  alternator: 'Alternator',
};

export type ClueKind = 'Name' | 'Function' | 'Material' | 'Type' | 'Shape' | 'Location';

export interface ClueSource {
  doc: string;
  page?: string;
  /** The words it was checked against, copied from the source. */
  quote?: string;
}

export interface QuickClue {
  part: string;
  kind: ClueKind;
  text: string;
  /** Other parts that are also right. */
  also: readonly string[];
  source?: ClueSource;
}

const HANDBOOK = 'FAA-H-8083-32B';
const handbook = (page: string, quote: string): ClueSource => ({ doc: HANDBOOK, page, quote });
const lycoming = (page: string, quote: string): ClueSource => ({ doc: 'Lycoming O-320 operator\'s manual', page, quote });
const SLIDES: ClueSource = { doc: 'Class slides' };

const clue = (part: string, kind: ClueKind, text: string, source: ClueSource, also: readonly string[] = []): QuickClue =>
  ({ part, kind, text, source, also });

const SOURCED: readonly QuickClue[] = [
  clue('crankcase', 'Function', 'The foundation of the engine. It holds the bearings the crankshaft turns in.',
    handbook('1-5', 'The foundation of an engine is the crankcase. It contains the bearings and bearing supports in which the crankshaft revolves.')),
  clue('crankcase', 'Material', 'Cast or forged aluminum alloy, light and strong. The cylinders are fastened to it.',
    handbook('1-5', 'Cast or forged aluminum alloy is generally used for crankcase construction because it is light and strong.')),
  clue('crankshaft', 'Function', 'Turns the back-and-forth motion of the pistons into rotary motion for the propeller.',
    handbook('1-8', 'Its main purpose is to transform the reciprocating motion of the piston and connecting rod into rotary motion for rotation of the propeller.')),
  clue('crankshaft', 'Material', 'Forged from a very strong alloy, such as chromium-nickel-molybdenum steel.',
    handbook('1-8', 'they generally are forged from a very strong alloy, such as chromium-nickel-molybdenum steel.')),
  clue('crankshaft', 'Shape', 'A shaft with offsets forged into it, called throws.',
    handbook('1-8', 'The cranks, or throws, are formed by forging offsets into a shaft before it is machined.')),
  clue('rod', 'Function', 'The link that carries force between the piston and the crankshaft.',
    handbook('1-9', 'connecting rod is the link that transmits forces between the piston and the crankshaft.')),
  clue('rod', 'Type', 'The plain type, used in opposed engines. A cap and a two-piece bearing hold it to the crankpin.',
    handbook('1-11', 'Plain-type connecting rods are used in inline and opposed engines. The end of the rod attached to the crankpin is fitted with a cap and a two-piece bearing.')),
  clue('piston', 'Function', 'Acts as a moving wall of the combustion chamber.',
    handbook('1-11', 'The piston acts as a moving wall within the combustion chamber.')),
  clue('piston', 'Material', 'Usually machined from an aluminum alloy forging, with grooves cut round the outside.',
    handbook('1-12', 'The majority of aircraft engine pistons are machined from aluminum alloy forgings. Grooves are machined in the outside surface of the piston to receive the piston rings')),
  clue('pin', 'Function', 'Joins the piston to the connecting rod.',
    handbook('1-13', 'The piston pin joins the piston to the connecting rod.')),
  clue('pin', 'Material', 'A tube of casehardened nickel steel alloy.',
    handbook('1-13', 'It is machined in the form of a tube from a nickel steel alloy forging, casehardened, and ground.')),
  clue('pin', 'Type', 'Full-floating: it is free to turn in both the parts it joins.',
    handbook('1-13', 'is the full-floating type, so called because the pin is free to rotate in both the piston and in the connecting rod piston-pin bearing.')),
  clue('rings', 'Function', 'Stop gas leaking out of the combustion chamber and keep oil from seeping in.',
    handbook('1-13', 'The piston rings prevent leakage of gas pressure from the combustion chamber and reduce to a minimum the seepage of oil into the combustion chamber.')),
  clue('rings', 'Material', 'Mostly high-grade cast iron.',
    handbook('1-13', 'Most piston rings are made of high-grade cast iron.')),
  clue('rings', 'Shape', 'Split, so they can slip over the piston and into its grooves.',
    handbook('1-13', 'Then they are split so that they can be slipped over the outside of the piston and into the ring grooves that are machined in the piston wall.')),
  clue('barrel', 'Material', 'A steel alloy forging. Its inner surface is hardened to resist wear.',
    handbook('1-15', 'The cylinder barrel is made of a steel alloy forging with the inner surface hardened to resist wear of the piston and the piston rings which bear against it.')),
  clue('barrel', 'Function', 'The piston runs up and down inside it.',
    handbook('1-15', 'The cylinder barrel in which the piston operates must be made of a high-strength material, usually steel.')),
  clue('head', 'Function', 'Gives the fuel and air a place to burn, and helps carry the heat away.',
    handbook('1-14', 'The purpose of the cylinder head is to provide a place for combustion of the air-fuel mixture and to give the cylinder more heat conductivity for adequate cooling.')),
  clue('head', 'Location', 'Heated, then screwed onto a chilled cylinder barrel.',
    handbook('1-14', 'the cylinder head is expanded by heating and then screwed down on the cylinder barrel, which has been chilled.')),
  clue('intake-valve', 'Function', 'Lets the fuel and air into the cylinder.',
    handbook('1-5', 'An intake valve is needed to let the fuel/air into the cylinder.')),
  clue('intake-valve', 'Material', 'A valve that runs cooler than its partner, so it can be chromic-nickel steel.',
    handbook('1-17', 'intake valves operate at lower temperatures than exhaust valves, they can be made of chromic-nickel steel.')),
  clue('exhaust-valve', 'Function', 'Lets the burned gases out of the cylinder.',
    handbook('1-5', 'An exhaust valve is needed to let the exhaust gases out.')),
  clue('exhaust-valve', 'Material', 'Nichrome, silchrome or cobalt-chromium steel, because it has to stand the most heat.',
    handbook('1-17', 'Exhaust valves are usually made of nichrome, silchrome, or cobalt-chromium steel because these materials are much more heat resistant.')),
  clue('spring', 'Function', 'Two or three of these close each valve.',
    handbook('1-21', 'Each valve is closed by two or three helical springs.')),
  clue('spring', 'Type', 'Helical, fitted one inside the other so they do not surge.',
    handbook('1-21', 'To eliminate this difficulty, two or more springs (one inside the other) are installed on each valve.')),
  clue('rocker', 'Function', 'Passes the lifting force to the valve. One end bears on the push rod, the other on the valve stem.',
    handbook('1-21', 'one end of the arm bears against the push rod and the other bears on the valve stem.')),
  clue('pushrod', 'Function', 'Carries the lifting force from the tappet to the rocker arm.',
    handbook('1-21', 'The push rod, tubular in form, transmits the lifting force from the valve tappet to the rocker arm.')),
  clue('pushrod', 'Shape', 'A light tube with a hardened-steel ball at each end.',
    handbook('1-21', 'A hardened-steel ball is pressed over or into each end of the tube.')),
  clue('pushrod-tube', 'Location', 'Runs from the crankcase to the cylinder head, with a push rod inside it.',
    handbook('1-21', 'The push rod is enclosed in a tubular housing that extends from the crankcase to the cylinder head, referred to as push rod tubes.')),
  clue('camshaft', 'Function', 'Its lobes make the tappets rise.',
    handbook('1-20', 'As the camshaft revolves, the lobes cause the tappet assembly to rise in the tappet guide')),
  clue('camshaft', 'Type', 'Always turns at half the speed of the crankshaft.',
    handbook('1-20', 'The camshaft always rotates at one-half the crankshaft speed.'), ['cam-gear']),
  clue('cam-gear', 'Shape', 'A gear twice the size of the one on the crankshaft.',
    handbook('1-20', 'Cam gear is twice the size of the crankshaft gear and operates at 1/2 speed')),
  clue('tappet', 'Function', 'Turns the rotation of the cam lobe into back-and-forth motion for the push rod.',
    handbook('1-20', 'The function of the tappet assembly is to convert the rotational movement of the cam lobe into reciprocating motion and to transmit this motion to the push rod')),
  clue('tappet', 'Type', 'The hydraulic type keeps the valve clearance at zero by itself.',
    handbook('1-20', 'hydraulic tappets that automatically keep the valve clearance at zero')),
  clue('accessory', 'Location', 'At the rear of the engine. It gives the magnetos, pumps and other accessories a place to mount.',
    handbook('1-7', 'provided with means for mounting the accessories, such as magnetos')),
  clue('sump', 'Function', 'Stores the oil inside a wet-sump engine like this one.',
    handbook('6-4', 'The main difference is that the wet sump system stores oil in a reservoir inside the engine.')),
  clue('sump', 'Location', 'Attached to the bottom of the crankcase.',
    SLIDES),
  clue('oil-pump', 'Function', 'Supplies oil under pressure to the parts that need it.',
    handbook('6-22', 'The oil pump is designed to supply oil under pressure to the parts of the engine that require lubrication')),
  clue('screen', 'Function', 'Oil passes through this on its way from the sump to the pump.',
    handbook('6-11', 'The oil flows into the inlet or suction side of the oil pump through a suction screen')),
  clue('oil-filter', 'Type', 'The spin-on, full-flow type. All the oil normally passes through its layers of fibers.',
    handbook('6-7', 'Full flow spin-on filters are the most widely used oil filters for reciprocating engines.')),
  clue('dipstick', 'Function', 'Shows how much oil there is. Also called a bayonet gauge.',
    handbook('6-6', 'Most aircraft oil systems are equipped with the dipstick-type quantity gauge, often called a bayonet gauge.')),
  clue('magneto', 'Type', 'An engine-driven AC generator that uses a permanent magnet.',
    handbook('4-1', 'a special type of engine-driven alternating current (AC) generator, uses a permanent magnet as a source of energy.')),
  clue('harness', 'Function', 'Takes the electrical energy from the magneto to the spark plugs.',
    handbook('4-7', 'The ignition lead directs the electrical energy from the magneto to the spark plug.')),
  clue('spark-plug', 'Function', 'Gives an air gap where a spark can jump and light the mixture.',
    handbook('4-24', 'it provides an air gap across which the impulse can produce an electric spark to ignite the air-fuel charge.')),
  clue('spark-plug', 'Location', 'Threaded into the cylinder head, with its electrodes inside the combustion area.',
    handbook('4-1', 'The spark plug is threaded into the cylinder head with the electrodes exposed to the combustion area')),
  clue('carburetor', 'Function', 'Meters the fuel into the air going to the cylinders.',
    handbook('1-26', 'flow through the carburetor, which meters the correct amount of fuel.')),
  clue('carburetor', 'Type', 'The float type, the more common of the two types used on reciprocating engines.',
    handbook('2-8', 'The float-type carburetor, the most common of the two')),
  clue('carburetor', 'Location', 'Mounted on a pad on the oil sump of this engine.',
    lycoming('1-1', 'The sump incorporates an oil drain plug, oil suction screen, mounting pad for carburetor')),
  clue('intake-pipe', 'Function', 'The fuel and air mixture passes through it to reach the cylinder.',
    handbook('1-26', 'The air-fuel mixture passes through the intake pipes and intake valves into the cylinders.')),
  clue('starter', 'Function', 'Turns the engine over until it runs on its own.',
    handbook('5-1', 'capable of developing large amounts of mechanical energy that can be applied to an engine, causing it to rotate.')),
  clue('starter', 'Type', 'The direct-cranking electric type. It turns the engine over.',
    handbook('5-1', 'Most reciprocating engine starters are the direct cranking electric type.')),
  clue('alternator', 'Function', 'Generates electrical power for the aircraft.',
    SLIDES),
  clue('rocker-cover', 'Location', 'Comes off first when you need to reach the rocker arms.',
    SLIDES),
];

/** Every part with a clue can also be asked for by its name. */
export const QUICK_CLUES: readonly QuickClue[] = [
  ...SOURCED,
  ...[...new Set(SOURCED.map((c) => c.part))].map((id): QuickClue =>
    ({ part: id, kind: 'Name', text: `Tap the ${lower(QUICK_NAMES[id])}.`, also: [] })),
];

export function lower(name: string): string {
  return name[0].toLowerCase() + name.slice(1);
}

/** One line about a part: its first sourced clue. */
export function factOf(id: string): string {
  return SOURCED.find((c) => c.part === id)?.text ?? '';
}

/** A right answer teaches one more thing: another clue about the same part, if there is one. */
export function moreAbout(asked: QuickClue): string {
  const other = SOURCED.find((c) => c.part === asked.part && c !== asked);
  if (!other) return factOf(asked.part);
  return other.kind === 'Function' ? other.text : `${other.kind}: ${other.text}`;
}

/** Different parts, no more than two plain names, and as many kinds of clue as possible. */
export function pickClues(clues: readonly QuickClue[] = QUICK_CLUES, random: () => number = Math.random): QuickClue[] {
  const order = pickTargets(clues.map((_, i) => String(i)), clues.length, random).map((i) => clues[Number(i)]);
  const picked: QuickClue[] = [];
  const count = (kind: ClueKind) => picked.filter((c) => c.kind === kind).length;
  for (const most of [2, 3, QUICK_ROUND]) {
    for (const c of order) {
      if (picked.length === QUICK_ROUND) break;
      if (count(c.kind) >= (c.kind === 'Name' ? 2 : most) || picked.some((p) => p.part === c.part)) continue;
      picked.push(c);
    }
  }
  return pickTargets(picked.map((_, i) => String(i)), picked.length, random).map((i) => picked[Number(i)]);
}

export class QuickRound {
  readonly clues: readonly QuickClue[];
  index = 0;
  score = 0;
  readonly missed: QuickClue[] = [];

  constructor(clues: readonly QuickClue[]) {
    this.clues = clues;
  }

  get clue(): QuickClue {
    return this.clues[this.index];
  }

  get done(): boolean {
    return this.index >= this.clues.length;
  }

  /** One tap answers, and the round moves on. Null is the clock running out. */
  answer(id: string | null): boolean {
    if (this.done) return false;
    const { clue } = this;
    const right = id !== null && (id === clue.part || clue.also.includes(id));
    if (right) this.score += 1;
    else this.missed.push(clue);
    this.index += 1;
    return right;
  }
}
