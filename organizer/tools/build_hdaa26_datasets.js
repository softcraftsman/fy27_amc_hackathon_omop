// Companion to the HDAA26 workshop decks; uses the same palette and assets.
const path = require("path");
const PptxGenJS = require("pptxgenjs");

const pptx = new PptxGenJS();
pptx.defineLayout({ name: "HDAA_WIDE", width: 13.333333, height: 7.5 });
pptx.layout = "HDAA_WIDE";
pptx.title = "HDAA26 | Understanding the workshop datasets";
pptx.subject = "Workshop data sources, analytical possibilities, and interpretation";
pptx.author = "Workshop organizers";
pptx.company = "HDAA26";
pptx.lang = "en-US";
pptx.theme = { headFontFace: "Segoe UI Semibold", bodyFontFace: "Segoe UI", lang: "en-US" };

const C = {
  ink: "201F1E", gray: "605E5C", line: "D7DFE6", bg: "F5F7FA",
  white: "FFFFFF", navy: "0B2A4A", blue: "0F6CBD", blueLt: "DCEBF7",
  teal: "0E7C86", tealLt: "D7EFF1", green: "107C41", greenLt: "DFF3E7",
  orange: "A74109", orangeLt: "FBE5D8", purple: "5C2E91",
  purpleLt: "E9E0F4", gold: "876500", goldLt: "FFF4CE",
};
const HUB = "https://early-dune-a910f3684d-eastus2.webapp.fabricapps.net";
const assets = path.join(__dirname, "assets");
const refs = {
  omop: "hackathon_guidance/11_omop_data_reference.md",
  cms: "hackathon_guidance/12_cms_reference.md",
  hack: "hackathon_guidance/08_open_hack_challenges.md",
  lab: "hackathon_guidance/04_lab2_omop_analytical_tables.md",
};
let count = 0;

function box(s, x, y, w, h, fill, line = fill) {
  s.addShape(pptx.ShapeType.rect, {
    x, y, w, h, fill: { color: fill }, line: { color: line, width: 0.8 },
  });
}
function text(s, value, x, y, w, h, size = 18, color = C.ink, options = {}) {
  s.addText(value, {
    x, y, w, h, fontFace: "Segoe UI", fontSize: size, color,
    margin: 0, valign: "mid", breakLine: false, ...options,
  });
}
function slide(title, section, dark = false) {
  count++;
  const s = pptx.addSlide();
  s.background = { color: dark ? C.navy : C.white };
  text(s, section.toUpperCase(), 0.6, 0.32, 12, 0.3, 12,
    dark ? "B8DFEE" : C.blue, { bold: true, charSpacing: 1.8 });
  if (title) text(s, title, 0.6, 0.85, 12.1, 0.85, 33,
    dark ? C.white : C.ink, { fontFace: "Segoe UI Semibold", valign: "top" });
  text(s, "HDAA26  /  Microsoft Fabric workshop", 0.6, 7.02, 10.9, 0.22, 10,
    dark ? "B8DFEE" : C.gray, { hyperlink: { url: HUB, tooltip: "Open the protected learning hub" } });
  text(s, String(count).padStart(2, "0"), 12.15, 7.02, 0.58, 0.22, 10,
    dark ? "B8DFEE" : C.gray, { align: "right" });
  return s;
}
function note(s, body, sources) {
  s.addNotes(`${body}\n\nREFERENCES:\n${sources.join("\n")}`);
}
function statement(s, message, fill = C.blueLt, color = C.navy) {
  box(s, 0.6, 6.1, 12.13, 0.63, fill);
  text(s, message, 0.82, 6.17, 11.7, 0.46, 16.5, color, { bold: true });
}
function card(s, x, y, w, h, title, body, fill, color, label) {
  box(s, x, y, w, h, fill, fill);
  if (label) text(s, label.toUpperCase(), x + 0.23, y + 0.2, w - 0.46, 0.26,
    11, color, { bold: true, charSpacing: 1 });
  text(s, title, x + 0.23, y + (label ? 0.58 : 0.25), w - 0.46, 0.78,
    21, color, { bold: true, valign: "top" });
  text(s, body, x + 0.23, y + (label ? 1.48 : 1.15), w - 0.46,
    h - (label ? 1.68 : 1.35), 16.5, C.ink, { valign: "top", breakLine: false });
}
function threeCards(s, items, y = 2.1, h = 3.55) {
  const w = 3.84;
  items.forEach((v, i) => card(s, 0.6 + i * 4.15, y, w, h, ...v));
}
function line(s, x1, y1, x2, y2, color = C.gray) {
  s.addShape(pptx.ShapeType.line, {
    x: x1, y: y1, w: x2 - x1, h: y2 - y1,
    line: { color, width: 1.6, endArrowType: "triangle" },
  });
}
function node(s, x, y, title, body, fill, color) {
  box(s, x, y, 3.35, 1.55, fill);
  text(s, title, x + 0.2, y + 0.2, 2.95, 0.48, 19, color, { bold: true });
  text(s, body, x + 0.2, y + 0.75, 2.95, 0.65, 15, C.ink);
}
function labelRow(s, y, tag, title, detail, color, fill) {
  box(s, 0.6, y, 2.2, 0.8, fill);
  text(s, tag, 0.78, y + 0.12, 1.84, 0.52, 17, color, { bold: true });
  text(s, title, 3.08, y + 0.08, 3.4, 0.64, title.length > 24 ? 17 : 19,
    C.ink, { bold: true });
  text(s, detail, 6.6, y + 0.06, 5.85, 0.64, 16.5, C.gray);
}
function question(s, label, value, y, fill = C.bg) {
  box(s, 0.6, y, 12.13, 0.86, fill);
  text(s, label, 0.82, y + 0.1, 2.15, 0.65, 16.5, C.blue, { bold: true });
  text(s, value, 3.06, y + 0.09, 9.35, 0.66, 18, C.ink);
}
function connector(s, x1, y1, x2, y2, color = C.gray) {
  s.addShape(pptx.ShapeType.line, {
    x: x1, y: y1, w: x2 - x1, h: y2 - y1, line: { color, width: 1.5 },
  });
}
function tableNode(s, x, y, w, h, schema, name, key, fill, color) {
  box(s, x, y, w, h, fill);
  text(s, schema, x + 0.16, y + 0.08, w - 0.32, 0.2, 10.5, color, { bold: true });
  text(s, name, x + 0.16, y + 0.32, w - 0.32, 0.34, 15, color, { bold: true });
  text(s, key, x + 0.16, y + 0.72, w - 0.32, h - 0.8, 12.5, C.ink, { valign: "top" });
}

{
  const s = slide("", "HDAA26  |  Data + AI Workshop", true);
  box(s, 0.6, 0.87, 2.33, 0.63, C.white);
  s.addImage({ path: path.join(assets, "ms.png"), x: 0.76, y: 0.99,
    w: 2.0, h: 0.42, altText: "Microsoft logo" });
  text(s, "Understand the\nworkshop datasets", 0.6, 2.0, 8.3, 1.75, 43,
    C.white, { fontFace: "Segoe UI Semibold", valign: "top" });
  text(s, "What the data represents, what you can explore,\nand how to make a defensible claim.", 0.6, 4.3, 8.15, 1.1,
    22, "DCEBF7", { valign: "top" });
  box(s, 9.6, 2.05, 2.4, 2.4, C.white);
  s.addImage({ path: path.join(assets, "fabric", "lakehouse_64_item.svg"),
    x: 10.1, y: 2.54, w: 1.4, h: 1.4, altText: "Microsoft Fabric Lakehouse" });
  note(s, "Introduce this as a map of the data participants may encounter in the workshop. The core labs use synthetic OMOP, while wider Open Hack sources and the instructor's teaching examples are optional and depend on access. Emphasize that people should select a question that the available evidence can actually support.",
    [refs.omop, refs.cms, refs.hack]);
}
{
  const s = slide("Different data answers different questions", "The data landscape");
  threeCards(s, [
    ["Synthetic clinical data", "Invented people and recorded events.\n\nExplore workflows and analytical methods.", C.blueLt, C.blue, "Person / event"],
    ["Public CMS measures", "Published facility-level results.\n\nExplore hospital measures and reporting context.", C.tealLt, C.teal, "Facility / measure"],
    ["Teaching examples", "Derived facts, scenarios, and a separate fictional fixture.\n\nPractice analysis with explicit boundaries.", C.purpleLt, C.purple, "Example / scenario"],
  ]);
  statement(s, "Synthetic people are not the patients behind published CMS facility results.");
  note(s, "Synthea generates fictional people; the workshop transforms selected records into OMOP and synthetic analytical facts. CMS Provider Data Catalog inputs are real public facility-level published aggregates. Synthetic Gold facts, calculated scorecards and the FIT fixture have different origins and should be identified explicitly. Broader sources require organizer approval and actual access.",
    [refs.omop, refs.cms]);
}
{
  const s = slide("Follow the evidence from source to use", "How the data relates");
  node(s, 0.6, 2.0, "Synthea", "Synthetic clinical events", C.blueLt, C.blue);
  node(s, 4.99, 2.0, "OMOP + synthetic Gold", "Standardized and derived examples", C.blueLt, C.blue);
  node(s, 9.38, 2.0, "Labs + exploration", "Summaries, charts, questions", C.greenLt, C.green);
  line(s, 4.05, 2.78, 4.86, 2.78, C.blue);
  line(s, 8.44, 2.78, 9.25, 2.78, C.blue);
  node(s, 0.6, 4.03, "CMS public sources", "Published hospital measures", C.tealLt, C.teal);
  node(s, 4.99, 4.03, "CMS results", "Normalized facility measures", C.tealLt, C.teal);
  node(s, 9.38, 4.03, "Derived benchmarks", "Facility distributions and scenarios", C.orangeLt, C.orange);
  line(s, 4.05, 4.81, 4.86, 4.81, C.teal);
  line(s, 8.44, 4.81, 9.25, 4.81, C.teal);
  statement(s, "Separate populations and provenance travel with every result.");
  note(s, "Walk the two lanes independently. Synthea-derived source events support the OMOP route and synthetic Gold examples; the participant labs produce local summaries from OMOP person and visit shortcuts. CMS data takes its own ingestion path to normalized public measures and derived facility distributions. A technical facility crosswalk is not evidence that the fictional people are the real patients behind a CMS result. Not every optional source is available to every learner.",
    [refs.omop, refs.cms, "hackathon_guidance/09_architecture.md"]);
}
{
  const s = slide("Synthea: explore a synthetic care journey", "Synthetic clinical data");
  labelRow(s, 2.02, "PERSON", "Who is represented?", "A generated person with synthetic attributes.", C.blue, C.blueLt);
  labelRow(s, 3.05, "ENCOUNTER", "What was recorded?", "A visit with a type, dates, and a person link.", C.teal, C.tealLt);
  labelRow(s, 4.08, "EVENT", "What else occurred?", "Recorded conditions, procedures, medications, or measurements.", C.purple, C.purpleLt);
  statement(s, "Use it to practice clinical-data workflows, not to measure real patient outcomes.");
  note(s, "Synthea is a synthetic generation source. Explain that each row has a different grain: person, encounter, or recorded clinical event. Some optional tables may not be populated with every possible field; confirm schema, access and suitability. An event record is not proof of complete care, and missing events are not evidence that no care occurred. Do not display person-level values.",
    [refs.omop, "README.md"]);
}
{
  const s = slide("OMOP: a shared structure for clinical data", "OMOP common data model");
  threeCards(s, [
    ["Common tables", "Person, visit, condition and other domains have declared columns and relationships.", C.blueLt, C.blue, "Structure"],
    ["Standard concepts", "Terminology helps describe and map source concepts across domains.", C.tealLt, C.teal, "Meaning"],
    ["Consistent analysis", "Researchers and teams can frame comparable questions over a common model.", C.purpleLt, C.purple, "Opportunity"],
  ]);
  statement(s, "A standard model helps organize evidence; it does not guarantee completeness.");
  note(s, "OMOP is the Observational Medical Outcomes Partnership Common Data Model. The workshop uses its declared CDM 5.4 contract for synthetic data. Athena vocabulary content is privately controlled; discuss its role without exporting vocabulary rows. Mapping can be one-to-many, and concept 0 can indicate an unmapped target. Standardization alone does not establish clinical validity, complete records or comparable populations.",
    [refs.omop, "https://ohdsi.github.io/CommonDataModel/cdm54.html"]);
}
{
  const s = slide("OMOP: connect a person to recorded events", "Selected clinical table relationships");
  connector(s, 6.66, 2.91, 6.66, 3.24, C.blue);
  connector(s, 2.42, 3.24, 10.91, 3.24, C.blue);
  [2.42, 6.66, 10.91].forEach((x) => connector(s, x, 3.24, x, 3.73, C.blue));
  tableNode(s, 4.93, 1.8, 3.46, 1.11, "cdm", "person", "person_id (key)", C.blueLt, C.blue);
  tableNode(s, 0.6, 3.73, 3.65, 1.25, "cdm", "visit_occurrence",
    "visit_occurrence_id (key)\nperson_id", C.tealLt, C.teal);
  tableNode(s, 4.84, 3.73, 3.65, 1.25, "cdm", "condition_occurrence",
    "condition_occurrence_id (key)\nperson_id", C.purpleLt, C.purple);
  tableNode(s, 9.09, 3.73, 3.64, 1.25, "cdm", "measurement",
    "measurement_id (key)\nperson_id", C.greenLt, C.green);
  text(s, "1 person", 6.84, 3.01, 1.2, 0.22, 11, C.blue, { bold: true });
  [2.42, 6.66, 10.91].forEach((x) => text(s, "0..* rows", x + 0.12, 3.43, 0.98, 0.22, 11, C.blue));
  text(s, "Conditions and measurements may also reference a visit; that visit link is optional.",
    0.62, 5.35, 12.05, 0.4, 15.5, C.gray);
  statement(s, "The lines represent person_id links; one person can have many recorded events.");
  note(s, "This is a selected table-level view, not the full OMOP model. The person table has person_id as its identifier; visit_occurrence, condition_occurrence and measurement each carry a required person_id. The model allows zero or many rows of each type per person. condition_occurrence and measurement also declare a nullable visit_occurrence_id: when present it can point to visit_occurrence, but an event is not required to have that link. The diagram does not show all relationships, vocabulary concepts or optional tables. Mapped target rows can expand source-event counts. Setup provides person, visit and condition shortcuts; measurement is an optional additional source, subject to approval and access. Validate identifiers and links before using them.",
    [refs.omop, "organizer/tools/omop_workshop.py", "https://ohdsi.github.io/CommonDataModel/cdm54.html"]);
}
{
  const s = slide("Ask questions that match the row grain", "Working with OMOP");
  question(s, "PERSON", "How many synthetic people are represented?", 2.04, C.blueLt);
  question(s, "VISIT", "How many recorded visits are there, and what types?", 3.13, C.tealLt);
  question(s, "CONDITION", "What recorded condition evidence is available?", 4.22, C.purpleLt);
  statement(s, "Count people, encounters, and events separately; check keys and relationships.");
  note(s, "The core workshop uses person and visit_occurrence; condition_occurrence is an optional shortcut for exploration. Verify access, grain and mappings before use. One person may have multiple visits and one source event may map to multiple target rows, so event or target row counts are not distinct people. Conditions represent recorded evidence, not proof of severity, eligibility or complete disease history.",
    [refs.omop, "hackathon_guidance/03_lab1_omop_notebook.md"]);
}
{
  const s = slide("Two summaries carry the lab question forward", "Your lab outputs");
  card(s, 0.6, 2.05, 5.85, 3.52, "Population summary",
    "One row: people, recorded visits, people with visits, and visits per person.\n\nDenominator: all exported people.",
    C.blueLt, C.blue, "lab.population_summary");
  card(s, 6.87, 2.05, 5.86, 3.52, "Visits by type",
    "One row per raw visit-source value and its recorded visit count.\n\nNull and empty values remain distinct.",
    C.tealLt, C.teal, "lab.visits_by_type");
  statement(s, "Use each table at its own grain for checked charts and a draft Data Agent.");
  note(s, "Walk from Lab 1 source checks to Lab 2 Dataflow summaries, Lab 3 charts and saved checked findings, and Lab 4's direct-table agent. The ratio is recorded visits divided by all exported people; it is not an annual rate or a percentage. Do not join the one-row summary to the type groups or sum population across types. Source comparisons do not prove same-refresh lineage; a successful complete refresh and both checks are needed after interruption.",
    [refs.lab, "hackathon_guidance/05_lab3_omop_notebook_charts.md", "hackathon_guidance/06_lab4_omop_data_agent.md"]);
}
{
  const s = slide("CMS: explore public hospital information", "Facility-level measures");
  threeCards(s, [
    ["Hospital information", "Facility identity, hospital characteristics, and published overall rating.", C.tealLt, C.teal, "General information"],
    ["Patient experience", "HCAHPS questions and reported measures from patient surveys.", C.blueLt, C.blue, "HCAHPS"],
    ["A possible question", "For one approved measure and period, how do reported facility results vary?", C.purpleLt, C.purple, "Explore"],
  ]);
  statement(s, "Optional source: published facility results, not individual patient records.");
  note(s, "The configured CMS Provider Data Catalog inventory includes hospital_general_information and hcahps_hospital. HCAHPS fields can represent different kinds of score, including answer percent, linear mean and star rating; these are not interchangeable. Consult the approved measure dictionary, source release and reporting period before comparison. Suppressed or unavailable results are not zeros. CMS is an optional organizer-approved Open Hack source, not a Labs 1-4 dependency.",
    [refs.cms, "https://data.cms.gov/provider-data/"]);
}
{
  const s = slide("CMS: explore quality and safety measures", "Facility-level measures");
  labelRow(s, 1.96, "OUTCOMES", "Complications and deaths", "Published measures and reporting details.", C.teal, C.tealLt);
  labelRow(s, 2.92, "UTILIZATION", "Unplanned hospital visits", "Reported measures for defined periods.", C.blue, C.blueLt);
  labelRow(s, 3.88, "SAFETY", "Healthcare-associated infections", "Facility-level reported measures.", C.purple, C.purpleLt);
  labelRow(s, 4.84, "CARE", "Timely and effective care", "Selected processes and measures.", C.orange, C.orangeLt);
  statement(s, "Compare like measures, units, periods, and releases; retain missingness.");
  note(s, "These are the other four configured CMS datasets: complications_deaths_hospital, unplanned_hospital_visits, healthcare_associated_infections and timely_effective_care. Measures have their own units, specifications, reporting periods and possible footnotes. Numeric fields are not universally percentages; the general denominator is not all OMOP people. Verify directionality and coverage against the approved CMS data dictionary before describing a result as better or worse.",
    [refs.cms, "https://data.cms.gov/provider-data/"]);
}
{
  const s = slide("Published values and demo calculations are different", "Benchmarks and scorecards");
  card(s, 0.6, 2.08, 3.84, 3.5, "Published",
    "A CMS facility result or rating, interpreted with its source and period.",
    C.tealLt, C.teal, "Public evidence");
  card(s, 4.75, 2.08, 3.84, 3.5, "Derived",
    "Workshop-calculated facility distributions and demonstration targets.",
    C.blueLt, C.blue, "Calculated");
  card(s, 8.9, 2.08, 3.83, 3.5, "Scenario",
    "A teaching scorecard adjustment for exploring a what-if idea.",
    C.orangeLt, C.orange, "Illustrative");
  statement(s, "A demo calculation is not an official CMS rating, recommendation, or forecast.");
  note(s, "The CMS-derived benchmark uses retained numeric facility-result rows and calculates unweighted facility-row means and approximate quartiles, not a patient-weighted CMS national rate. Its target is a repository demonstration rule, not a CMS recommendation. The scorecard can carry CMS-published and demo-calculated values, and its scenario adjustment is not an intervention effect or forecast. Check source_release_set and reporting windows; a maximum release alone cannot prove all inputs align.",
    [refs.cms]);
}
{
  const s = slide("Gold: connect facts to shared dimensions", "Selected Gold / CMS relationships");
  connector(s, 3.76, 2.68, 4.82, 2.68, C.gray);
  connector(s, 8.02, 2.68, 9.08, 2.68, C.gray);
  connector(s, 10.91, 3.4, 10.91, 4.12, C.gray);
  connector(s, 8.02, 4.69, 9.08, 4.69, C.gray);
  tableNode(s, 0.6, 2.1, 3.16, 1.15, "quality  /  synthetic fact",
    "fact_readmission", "facility_key", C.blueLt, C.blue);
  tableNode(s, 4.82, 2.1, 3.2, 1.15, "conformed  /  dimension",
    "dim_facility", "facility_key", C.bg, C.ink);
  tableNode(s, 9.08, 2.1, 3.65, 1.3, "benchmark  /  CMS result",
    "fact_cms_measure_result", "facility_key (nullable)\nmeasure_key", C.tealLt, C.teal);
  tableNode(s, 9.08, 4.12, 3.65, 1.15, "conformed  /  dimension",
    "dim_cms_measure", "measure_key", C.bg, C.ink);
  tableNode(s, 4.82, 4.12, 3.2, 1.15, "benchmark  /  derived fact",
    "fact_cms_benchmark", "measure_key", C.orangeLt, C.orange);
  text(s, "facility_key", 3.78, 2.34, 1.02, 0.22, 10.5, C.gray, { align: "center" });
  text(s, "facility_key", 8.04, 2.34, 1.02, 0.22, 10.5, C.gray, { align: "center" });
  text(s, "measure_key", 11.07, 3.52, 1.2, 0.22, 10.5, C.gray);
  text(s, "measure_key", 8.03, 4.36, 1.04, 0.22, 10, C.gray, { align: "center" });
  text(s, "Selected model links only.\nEach fact has its own grain.", 0.62, 4.32, 3.15, 0.77, 15.5, C.gray);
  statement(s, "A shared facility key does not connect synthetic people to CMS patients.");
  note(s, "This selected view is based on declared relationships in the Shared Foundation and CMS Stars Reference semantic models; it is not a complete ER diagram. Synthetic quality.fact_readmission connects to conformed.dim_facility by facility_key. The public benchmark.fact_cms_measure_result also has a declared relationship to dim_facility, but its facility_key can be null when a synthetic facility match is unavailable; its CMS provider ID can remain present. The CMS result and the derived benchmark fact each connect separately to conformed.dim_cms_measure by measure_key. Other links, including date and additional dimensions, are omitted for clarity. This is a technical model relationship, not a patient-level linkage, equivalent population, or causal explanation of CMS performance. Do not join the two facts directly or treat the benchmark as a CMS-published patient-weighted rate. Source access is optional and must be approved.",
    [refs.cms, "fabric_workspace/AMC Shared Foundation.SemanticModel/definition/relationships.tmdl",
      "fabric_workspace/AMC CMS Stars Reference.SemanticModel/definition/relationships.tmdl"]);
}
{
  const s = slide("Synthetic Gold: practice quality analytics", "Derived synthetic examples");
  threeCards(s, [
    ["Access", "Explore a generated example of scheduled services and access.", C.blueLt, C.blue, "Access effectiveness"],
    ["Readmission", "Explore a synthetic analytical example built from recorded encounters.", C.tealLt, C.teal, "Recorded activity"],
    ["Experience", "Explore generated patient-experience examples and their definitions.", C.purpleLt, C.purple, "Synthetic HCAHPS"],
  ]);
  statement(s, "Optional synthetic examples: check the grain; these are not actual AMC outcomes.");
  note(s, "These examples refer to synthetic Gold quality facts including fact_access_effectiveness, fact_readmission, and fact_hcahps. Additional declared examples include mortality, patient safety and preventive care. They are teaching outputs, not the public CMS source datasets or validated clinical measures; a familiar name does not make the calculation equivalent to an official measure. Inspect the approved table and its fields before designing a comparison. Access is optional and coach-dependent.",
    [refs.omop, refs.cms, "fabric_workspace/05 - Build Gold Dimensional Model.Notebook/notebook-content.py"]);
}
{
  const s = slide("FIT fixture: practice a known-answer calculation", "Separate fictional teaching example");
  card(s, 0.6, 2.05, 5.85, 3.52, "Classify the evidence",
    "Up to date, potential gap, unknown, or not eligible.\n\nEach fictional assessment has an explicit classification.",
    C.purpleLt, C.purple, "Fictional fixture");
  card(s, 6.87, 2.05, 5.86, 3.52, "Calculate a proportion",
    "2 potential gaps / 5 assessable people = 40%.\n\nUnknown and not eligible are not in that denominator.",
    C.greenLt, C.green, "Controlled example");
  statement(s, "This exercise is separate from the Synthea population and is not a screening rate.");
  note(s, "The controlled fixture has ten fictional assessments: three up to date, two potential gaps, three unknown and two not eligible. The assessable denominator is five, so the teaching proportion is two divided by five. Explain how missing evidence changes the denominator and why unknown does not equal zero. Do not join fixture people to Synthea or Gold people and do not infer screening eligibility for Synthea from this fixture.",
    [refs.omop, "organizer/coach-participant-day-briefing.md"]);
}
{
  const s = slide("Supporting information adds context", "Other workshop resources");
  labelRow(s, 2.02, "TERMINOLOGY", "Concepts and mappings", "Help interpret standardized clinical concepts.", C.blue, C.blueLt);
  labelRow(s, 3.05, "READINESS", "Candidate evidence", "Shows what evidence is available for exploration.", C.teal, C.tealLt);
  labelRow(s, 4.08, "SAMPLE", "Journey and DICOM sample", "Instructor teaching material for a separate experience.", C.purple, C.purpleLt);
  statement(s, "Supporting resources provide context; they do not establish clinical linkage.");
  note(s, "The private Athena terminology package contains vocabulary concepts, relationships and hierarchy; do not export its contents. Candidate readiness is one row per track/candidate, and overlapping candidate counts must not be added as unique people. It reflects declared evidence availability, not clinical validation or completed eligibility. The instructor Patient Journey and DICOM sample are separate teaching materials; no verified clinical linkage to a synthetic person should be implied. Access or demonstration execution is not assumed.",
    [refs.omop, "organizer/coach-participant-day-briefing.md"]);
}
{
  const s = slide("Start with a question and choose the evidence", "Open Hack ideas");
  question(s, "VISITS", "How are recorded visit types distributed in the synthetic population?", 2.04, C.blueLt);
  question(s, "EXPERIENCE", "For one CMS measure, how many facility scores are available?", 3.13, C.tealLt);
  question(s, "READINESS", "What recorded evidence exists for an exploratory candidate?", 4.22, C.purpleLt);
  statement(s, "Create a checked chart, summary, or conversational experience that fits your question.");
  note(s, "For visit type, the core lab's raw grouped summary can support a chart, keeping null and empty distinct. For the CMS example, identify one approved measure, score kind, period, release and footnotes; report numeric and missing-score counts without treating missing as zero. For readiness, inspect candidate-level evidence and do not sum overlapping populations. Optional data and tools depend on coach approval and access. An independently checked result is more important than a particular artifact or technology.",
    [refs.hack, refs.omop, refs.cms]);
}
{
  const s = slide("Make a claim your audience can trust", "Interpretation checklist");
  threeCards(s, [
    ["Know the source", "Is it synthetic, public, calculated, or a fictional fixture?\n\nWhat is the population?", C.blueLt, C.blue, "Provenance"],
    ["Know the result", "What is one row?\n\nWhat are the measure, denominator, units, dates, and missing values?", C.tealLt, C.teal, "Meaning"],
    ["Know the limits", "What was checked?\n\nWhat cannot be concluded from this evidence?", C.purpleLt, C.purple, "Confidence"],
  ]);
  statement(s, "State the evidence, the result, and one important limitation together.");
  note(s, "Close with an applied example: a synthetic visit distribution describes recorded events in that generated population; it is not a real institutional utilization rate. A CMS result describes a published facility measure for its specific release and period; it does not show that synthetic events caused it. Check access and approved publication with the coach, and record not supplied if the version is unavailable. Use approved Fabric surfaces for data-bearing work; keep patient rows and DICOM headers or pixels out of external assistants and slides.",
    [refs.hack, refs.omop, refs.cms]);
}

pptx.writeFile({ fileName: path.resolve(__dirname, "..", "HDAA26_Understanding_Datasets.pptx") });
