/**
 * The parts the Arcade asks about, on the Cessna 172P powerplant model.
 *
 * `source` names where the description of the part's job was checked. `null` means it is
 * general aviation knowledge that has not been checked against a publication in the
 * reference register.
 */
export interface ArcadePart {
  id: string;
  name: string;
  /** Matches the model's node names. */
  match: RegExp;
  /** "What does this?" asks this. */
  question: string;
  job: string;
  hint: string;
  source: string | null;
}

/** Lycoming O-320 Series Operator's Manual, register id lyc-60297-30, Section 1 Description. */
const om = (page: string) => `Lycoming 60297-30, p. ${page}`;
/** Cessna 172 Series Service Manual D2065-3-13, register id cessna-d2065-3-13, chapter 11. */
const sm = (paragraph: string) => `Cessna D2065-3-13, para. ${paragraph}`;

export const ARCADE_MODEL_ID = 'c172p-o320-d2j-installation';

/** Taken off for the games, so the engine can be seen and tapped. */
export const ARCADE_HIDDEN = /^Cowl__/;

export const ARCADE_PARTS: ArcadePart[] = [
  {
    id: 'alternator',
    name: 'Alternator',
    match: /^C172P_(28V_)?alternator_/,
    question: 'Which part charges the battery while the engine runs?',
    job: 'Charges the battery and powers the electrics while the engine runs.',
    hint: 'A belt drives it, at the front of the engine.',
    source: null,
  },
  {
    id: 'starter',
    name: 'Starter motor',
    match: /^MZ_6222_/,
    question: 'Which part turns the engine over to start it?',
    job: 'An electric motor that turns the engine over through the ring gear.',
    hint: 'Low at the front, beside the ring gear.',
    source: null,
  },
  {
    id: 'ring-gear',
    name: 'Starter ring gear',
    match: /^StarterRing__/,
    question: 'Which toothed wheel does the starter motor turn?',
    job: 'The starter motor turns the engine through it.',
    hint: 'Look just behind the spinner.',
    source: null,
  },
  {
    id: 'magnetos',
    name: 'Magnetos',
    match: /^Slick_(?:4251|4371)_/,
    question: 'Which parts make the spark without using the battery?',
    job: 'Two of them make the spark for the spark plugs, so ignition is doubled.',
    hint: 'At the back of the engine, near the firewall.',
    source: om('1-2'),
  },
  {
    id: 'spark-plugs',
    name: 'Spark plugs',
    match: /^SparkPlug__/,
    question: 'Which parts light the fuel-air mixture in the cylinders?',
    job: 'Light the fuel-air mixture. There are two in every cylinder head.',
    hint: 'Top and bottom of each cylinder head.',
    source: `${om('1-2')}; ${sm('11-48')}`,
  },
  {
    id: 'ignition-leads',
    name: 'Ignition leads',
    match: /^Harness_/,
    question: 'Which parts carry the spark from the magnetos to the plugs?',
    job: 'Carry high voltage from the magnetos to the spark plugs.',
    hint: 'Follow the leads that end at the cylinder heads.',
    source: om('4-3'),
  },
  {
    id: 'carburetor',
    name: 'Carburetor',
    match: /^10-5217_/,
    question: 'Which part mixes fuel into the air going to the engine?',
    job: 'A float-type unit that mixes fuel with the air going into the engine.',
    hint: 'Under the oil sump.',
    source: `${om('1-2')}; ${sm('11-40')}`,
  },
  {
    id: 'intake-pipes',
    name: 'Intake pipes',
    match: /^(D2J_induction_pipe_|69603_intake_hose|73346_intake_flange|LW-15592_intake_clamp)/,
    question: 'Which pipes take the fuel-air mixture to each cylinder?',
    job: 'Take the fuel-air mixture from the sump to each cylinder.',
    hint: 'One runs up to each cylinder from below.',
    source: om('1-2'),
  },
  {
    id: 'oil-sump',
    name: 'Oil sump',
    match: /^(LW-10828_Oil_sump|LW-12545_Suction_screen_plug|STD-551_Drain)/,
    question: 'Which part holds the engine oil?',
    job: 'Holds the engine oil, and carries the carburetor and the intake passages.',
    hint: 'The bottom of the engine.',
    source: om('1-1'),
  },
  {
    id: 'cylinders',
    name: 'Cylinders',
    match: /^Cylinder_\d__(cast_head|nitrided_barrel)/,
    question: 'In which parts does the fuel burn and push the pistons?',
    job: 'The fuel burns inside them and drives the pistons. Their fins shed the heat.',
    hint: 'Four of them, two on each side, with cooling fins.',
    source: om('1-1'),
  },
  {
    id: 'rocker-covers',
    name: 'Rocker box covers',
    match: /^Cylinder_\d__rocker_cover/,
    question: 'Which covers close the valve rockers in on each cylinder head?',
    job: 'Close the rocker boxes over the valve rockers and keep their oil in.',
    hint: 'At the outer end of each cylinder.',
    source: om('1-1'),
  },
  {
    id: 'pushrod-shrouds',
    name: 'Push rod shroud tubes',
    match: /^Cylinder_\d__(pushrod_shroud|shroud_\d)/,
    question: 'Which tubes cover the push rods?',
    job: 'Cover the push rods, which the camshaft moves to open the valves.',
    hint: 'Thin tubes running from the crankcase to each cylinder head.',
    source: om('1-1'),
  },
  {
    id: 'oil-return',
    name: 'Oil return lines',
    match: /^(68\d+_oil_drain_tube|STD-2180_drain_hose)/,
    question: 'Which lines return oil from the rocker boxes?',
    job: 'Let oil drain from the rocker boxes back to the sump.',
    hint: 'Under each cylinder head, running down to the sump.',
    source: om('1-2'),
  },
  {
    id: 'baffles',
    name: 'Cooling baffles',
    match: /^Baffle__(?!.*(Oil_Cooler|8406R))/,
    question: 'Which parts force cooling air through the cylinder fins?',
    job: 'Build up air pressure and force it through the cylinder fins.',
    hint: 'Thin sheets and seals around the cylinders.',
    source: om('1-2'),
  },
  {
    id: 'oil-cooler',
    name: 'Oil cooler',
    match: /^Baffle__.*8406R_(Stewart_Warner_Oil_Cooler|Tee_Cap)/,
    question: 'Which part takes heat out of the oil?',
    job: 'Cools the oil before it returns to the engine.',
    hint: 'At the back, on the right-hand side baffle.',
    source: `${om('1-2')}; ${sm('11-38')}`,
  },
  {
    id: 'oil-filter',
    name: 'Oil filter',
    match: /^(engine_oil_filter_|oil_filter_housing)/,
    question: 'Which part traps dirt and metal in the oil?',
    job: 'Traps dirt and metal particles in the oil.',
    hint: 'A can on the back of the engine.',
    source: om('4-3'),
  },
  {
    id: 'dipstick',
    name: 'Oil dipstick and filler',
    match: /^(LW-14798_Oil_level_gage|56C23075_Oil_filler_tube|74065_Oil_gage_seal|72059_Oil_filler_gasket)/,
    question: 'Where do you check and add the engine oil?',
    job: 'Where oil is added, with a gauge showing how much is in the sump.',
    hint: 'A tube rising from the back of the crankcase.',
    source: null,
  },
  {
    id: 'accessory-housing',
    name: 'Accessory housing',
    match: /^AccHousing__/,
    question: 'Which part houses the oil pump and the accessory drives?',
    job: 'Houses the oil pump and drives the engine accessories.',
    hint: 'The casting on the back of the crankcase.',
    source: om('1-1'),
  },
  {
    id: 'crankcase',
    name: 'Crankcase',
    match: /^Crankcase__/,
    question: 'Which part holds the crankshaft and camshaft?',
    job: 'Two aluminum castings that hold the crankshaft and camshaft.',
    hint: 'The centre of the engine, between the cylinders.',
    source: om('1-1'),
  },
  {
    id: 'breather',
    name: 'Crankcase breather',
    match: /^(Plumbing__.*(Breather)|breather_draft_elbow)/,
    question: 'Which line lets pressure out of the crankcase?',
    job: 'Lets pressure out of the crankcase.',
    hint: 'A hose running down from the back of the engine.',
    source: om('1-2'),
  },
  {
    id: 'propeller',
    name: 'Propeller',
    match: /^Prop__1C160/,
    question: "Which part turns the engine's power into thrust?",
    job: "Turns the engine's power into thrust.",
    hint: 'Right at the front.',
    source: null,
  },
  {
    id: 'spinner',
    name: 'Spinner',
    match: /^Prop__055\d+-\d+_Spinner_/,
    question: 'Which part smooths the air over the propeller hub?',
    job: 'Smooths the air over the propeller hub.',
    hint: 'The nose cone.',
    source: null,
  },
  {
    id: 'muffler',
    name: 'Muffler',
    match: /^Exhaust__(1754001|0554001|AN737TW66)/,
    question: 'Which part quietens the exhaust and warms air for the cabin?',
    job: 'Quietens the exhaust, and the shroud round it warms air for the cabin.',
    hint: 'Low down, below the engine.',
    source: sm('11-71'),
  },
  {
    id: 'exhaust-pipes',
    name: 'Exhaust pipes',
    match: /^Exhaust__(17540(07|08|09|10)|0554006|77611_Exhaust_Flange)/,
    question: 'Which pipes carry burnt gas away from the cylinders?',
    job: 'Carry burnt gas from the cylinders to the muffler.',
    hint: 'One leads down from each cylinder.',
    source: sm('11-71'),
  },
  {
    id: 'engine-mount',
    name: 'Engine mount',
    match: /^Mount__0551023/,
    question: 'Which frame holds the engine onto the airframe?',
    job: 'A tube frame that carries the engine and passes its loads to the airframe.',
    hint: 'Tubes running from the firewall to the engine.',
    source: null,
  },
  {
    id: 'isolators',
    name: 'Engine isolators',
    match: /^Mount__J-9613/,
    question: 'Which rubber parts keep engine vibration out of the airframe?',
    job: 'Rubber mounts that keep engine vibration out of the airframe.',
    hint: 'Where the engine sits on its mount.',
    source: null,
  },
  {
    id: 'firewall',
    name: 'Firewall',
    match: /^Firewall__(0553006|0513)/,
    question: 'Which part stands between the engine and the cabin?',
    job: 'Separates the engine compartment from the cabin and holds back fire.',
    hint: 'The large wall behind the engine.',
    source: null,
  },
  {
    id: 'fuel-strainer',
    name: 'Fuel strainer',
    match: /^Plumbing__07560\d\d-\d_(Firewall_Fuel_Strainer|Strainer_Drain)/,
    question: 'Which part traps water and dirt before fuel reaches the carburetor?',
    job: 'Traps water and dirt in the fuel before it reaches the carburetor.',
    hint: 'A bowl low on the firewall.',
    source: null,
  },
  {
    id: 'battery',
    name: 'Battery',
    match: /^Battery__(C614002|0553022|0935_Battery|2542_Battery|S2480)/,
    question: 'Which part supplies the power to start the engine?',
    job: 'Supplies the electrical power to start the engine.',
    hint: 'A box mounted on the firewall.',
    source: null,
  },
  {
    id: 'air-filter',
    name: 'Air filter',
    match: /^Induction__C294510/,
    question: "Which part keeps dust out of the engine's intake air?",
    job: 'Keeps dust out of the air going to the carburetor.',
    hint: 'At the front, below the propeller.',
    source: `${sm('11-45')}; ${om('3-5')}`,
  },
];
