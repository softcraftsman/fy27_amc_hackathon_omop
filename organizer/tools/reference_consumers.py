"""Portable report and unpublished Data Agent definitions from the rehearsed reference."""

import json
from pathlib import Path

import deploy_workshop as deploy

REPO = deploy.ROOT
ROOT = None
WS = None
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/"


def render(output, workspace_id, models, lab_model):
    global ROOT, WS
    ROOT, WS = Path(output), workspace_id
    reports = shared_reports(models)
    reports.append((lab_report(lab_model), lab_model))
    agents = [shared_agent(models), lab_agent(lab_model)]
    return [("Report", path.name.removesuffix(".Report"), path) for path, _ in reports] + [
        ("DataAgent", path.name.removesuffix(".DataAgent"), path) for path in agents
    ]


def literal(value):
    if isinstance(value, bool):
        value = str(value).lower()
    elif isinstance(value, str):
        value = "'" + value.replace("'", "''") + "'"
    else:
        value = str(value)
    return {"expr": {"Literal": {"Value": value}}}


def color(value):
    return {"solid": {"color": literal(value)}}


def style_visual(item):
    config = item["visual"]
    containers = config.setdefault("visualContainerObjects", {})
    containers["background"] = [{"properties": {"show": literal(True),
        "color": color("#FFFFFF"), "transparency": literal(0)}}]
    containers["border"] = [{"properties": {"show": literal(True),
        "color": color("#526B91"), "radius": literal(8)}}]
    for title in containers.get("title", []):
        title["properties"].update({"fontColor": color("#FFFFFF"),
                                    "background": color("#17365D")})
    objects = config.setdefault("objects", {})
    kind = config["visualType"]
    if kind == "tableEx":
        objects.setdefault("columnHeaders", [{"properties": {}}])[0]["properties"].update({
            "fontColor": color("#FFFFFF"), "backColor": color("#17365D")})
        objects.setdefault("values", [{"properties": {}}])[0]["properties"].update({
            "fontColorPrimary": color("#172B4D"), "backColorPrimary": color("#FFFFFF"),
            "fontColorSecondary": color("#172B4D"), "backColorSecondary": color("#E5EFFB")})
        objects.setdefault("grid", [{"properties": {}}])[0]["properties"].update({
            "gridVertical": literal(True), "gridVerticalColor": color("#8EA6C7"),
            "gridHorizontal": literal(True), "gridHorizontalColor": color("#8EA6C7")})
    elif kind == "card":
        accents = ["#005A9C", "#006B5E", "#7438A8", "#A33C00"]
        accent = accents[item["position"].get("tabOrder", 0) % len(accents)]
        objects["labels"] = [{"properties": {"color": color(accent), "fontSize": literal(28)}}]
        objects["categoryLabels"] = [{"properties": {"color": color("#172B4D")}}]
    elif kind == "slicer":
        objects.setdefault("items", [{"properties": {}}])[0]["properties"].update({
            "fontColor": color("#172B4D"), "background": color("#E5EFFB")})
    elif kind == "textbox":
        containers["background"][0]["properties"]["color"] = color("#DCEAF9")
        for general in objects.get("general", []):
            for paragraph in general["properties"].get("paragraphs", []):
                for run in paragraph.get("textRuns", []):
                    run.setdefault("textStyle", {})["color"] = "#172B4D"
    elif kind == "clusteredBarChart":
        objects["dataPoint"] = [{"properties": {"defaultColor": color("#007F88")}}]
        for axis in ("categoryAxis", "valueAxis"):
            objects.setdefault(axis, [{"properties": {}}])[0]["properties"]["labelColor"] = color("#172B4D")
    return item


def style_page(page):
    page.setdefault("objects", {})["background"] = [{"properties": {
        "color": color("#EDF3FA"), "transparency": literal(0)}}]
    return page


def field(table, column, measure=False):
    return {("Measure" if measure else "Column"): {
        "Expression": {"SourceRef": {"Entity": table}}, "Property": column,
    }}


def projection(table, name, measure=False, title=None):
    result = {"field": field(table, name, measure), "queryRef": table + "." + name}
    if title:
        result["displayName"] = title
    return result


def visual(name, kind, title, x, y, width, height, roles=None, text=None, tab=0):
    config = {
        "visualType": kind,
        "visualContainerObjects": {
            "title": [{"properties": {"show": literal(True), "text": literal(title),
                                       "fontSize": literal(14), "titleWrap": literal(True)}}],
            "general": [{"properties": {"altText": literal(title)}}],
        },
    }
    if roles:
        config["query"] = {"queryState": {role: {"projections": values} for role, values in roles.items()}}
    if text:
        config["objects"] = {"general": [{"properties": {"paragraphs": [
            {"textRuns": [{"value": text, "textStyle": {"fontFamily": "Segoe UI", "fontSize": "12pt"}}]},
        ]}}]}
        config["visualContainerObjects"]["title"][0]["properties"]["show"] = literal(False)
    return {"$schema": SCHEMA + "report/definition/visualContainer/2.5.0/schema.json",
            "name": name, "position": {"x": x, "y": y, "z": tab, "width": width, "height": height, "tabOrder": tab},
            "visual": config}


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def make_report(name, model, pages):
    root = ROOT / "reports" / (name + ".Report")
    assert not root.exists(), "Use a fresh output folder, not overwrite"
    write_json(root / "definition.pbir", {
        "$schema": SCHEMA + "report/definitionProperties/2.0.0/schema.json", "version": "4.0",
        "datasetReference": {"byConnection": {
            "connectionString": f"semanticmodelid={model['id']}",
        }},
    })
    write_json(root / "definition" / "version.json", {
        "$schema": SCHEMA + "report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0",
    })
    write_json(root / "definition" / "report.json", {
        "$schema": SCHEMA + "report/definition/report/3.1.0/schema.json",
        "themeCollection": {}, "settings": {"useEnhancedTooltips": True, "defaultDrillFilterOtherVisuals": True},
    })
    write_json(root / "definition" / "pages" / "pages.json", {
        "$schema": SCHEMA + "report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [page["name"] for page in pages], "activePageName": pages[0]["name"],
    })
    for page in pages:
        folder = root / "definition" / "pages" / page["name"]
        write_json(folder / "page.json", style_page({
            "$schema": SCHEMA + "report/definition/page/2.0.0/schema.json",
            "name": page["name"], "displayName": page["title"], "displayOption": "FitToWidth",
            "height": page.get("height", 900), "width": 1280,
        }))
        for item in page["visuals"]:
            write_json(folder / "visuals" / item["name"] / "visual.json", style_visual(item))
    return root


def card(name, table, measure, title, x, y, tab):
    return visual(name, "card", title, x, y, 292, 120, {"Values": [projection(table, measure, True)]}, tab=tab)


def table_visual(name, title, columns, x, y, width, height, tab):
    result = visual(name, "tableEx", title, x, y, width, height,
                    {"Values": [projection(*spec) for spec in columns]}, tab=tab)
    result["visual"]["objects"] = {
        "total": [{"properties": {"totals": literal(False)}}],
        "grid": [{"properties": {"rowPadding": literal(8)}}],
        "values": [{"properties": {"wordWrap": literal(True)}}],
    }
    return result


def shared_reports(models):
    foundation, cms = models
    cards = [
        ("dim_patient", "Patient Count", "Synthetic patients"),
        ("dim_facility", "Facility Count", "Facilities in current context"),
        ("fact_readmission", "Eligible Discharges", "Synthetic eligible discharges"),
        ("fact_readmission", "30-Day Readmission Rate", "Synthetic 30-day readmission rate"),
        ("fact_mortality", "Observed Mortality Rate", "Synthetic observed mortality rate"),
        ("fact_hcahps", "Average HCAHPS Overall Score", "Synthetic patient-experience score"),
        ("fact_preventive_care", "Preventive Compliance Rate", "Synthetic preventive compliance"),
        ("fact_access_effectiveness", "No-Show Rate", "Synthetic service no-show rate"),
    ]
    visuals = [visual("provenance", "textbox", "Provenance", 24, 16, 1232, 100,
                      text="Shared Foundation | Synthetic teaching data, not real AMC outcomes. "
                      "Rates use the model's explicit denominators. Missing evidence is not zero risk. "
                      "CMS results and official published ratings appear only in the separate CMS reference report.", tab=0)]
    visuals += [card("metric" + str(i), t, m, title, 24 + i % 4 * 312, 132 + i // 4 * 140, i + 1)
                for i, (t, m, title) in enumerate(cards)]
    visuals.append(table_visual("facility-summary", "Synthetic outcomes by facility", [
        ("dim_facility", "facility_name"), ("fact_readmission", "Eligible Discharges", True),
        ("fact_readmission", "30-Day Readmissions", True), ("fact_readmission", "30-Day Readmission Rate", True),
        ("fact_mortality", "Inpatient Encounters", True), ("fact_mortality", "Observed Mortality Rate", True),
    ], 24, 424, 1232, 440, 9))
    foundation_root = make_report("AMC Shared Foundation Reference", foundation, [
        {"name": "synthetic-overview", "title": "Synthetic teaching overview", "visuals": visuals},
    ])
    cms_visuals = [visual("provenance", "textbox", "CMS provenance", 24, 16, 1232, 110,
                         text="CMS reference | CMS-published overall ratings are separate from calculated demonstration "
                         "and scenario scores. Demo scores do not reproduce CMS methodology or predict official ratings. "
                         "Choose exactly one measure before reading its result; choose one benchmark scope for a target. "
                         "Blank can mean unrated, unmatched, nonnumeric or unavailable.", tab=0)]
    cms_visuals += [
        card("rated-facilities", "fact_star_rating_scorecard", "Rated Facilities", "Facilities with a published CMS rating", 24, 142, 1),
        card("published-rating", "fact_star_rating_scorecard", "Published Overall Star Rating", "Average CMS-published overall rating", 336, 142, 2),
        card("demo-score", "fact_star_rating_scorecard", "Demo Calculated Star Score", "DEMO calculated score (not official)", 648, 142, 3),
        card("scenario-score", "fact_star_rating_scorecard", "Demo Scenario Score", "DEMO scenario score (not a prediction)", 960, 142, 4),
        table_visual("ratings", "Published ratings versus labeled demo scores", [
            ("dim_facility", "facility_name"), ("fact_star_rating_scorecard", "Published Overall Star Rating", True),
            ("fact_star_rating_scorecard", "Demo Calculated Star Score", True), ("fact_star_rating_scorecard", "Demo Scenario Score", True),
        ], 24, 286, 760, 550, 5),
        visual("measure-slicer", "slicer", "Select one CMS measure", 808, 286, 448, 210,
               {"Values": [projection("dim_cms_measure", "measure_name")]}, tab=6),
        visual("scope-slicer", "slicer", "Select one benchmark scope", 808, 516, 448, 150,
               {"Values": [projection("fact_cms_benchmark", "benchmark_scope")]}, tab=7),
        card("measure-result", "fact_cms_measure_result", "Average CMS Result", "CMS result - requires one measure", 808, 686, 8),
    ]
    cms_visuals[-1]["position"]["width"] = 212
    benchmark = card("benchmark-target", "fact_cms_benchmark", "CMS Benchmark Target",
                     "Benchmark - requires one measure and scope", 1044, 686, 9)
    benchmark["position"]["width"] = 212
    cms_visuals.append(benchmark)
    cms_root = make_report("AMC CMS Stars Reference", cms, [
        {"name": "cms-reference", "title": "CMS published and demo scores", "visuals": cms_visuals},
    ])
    return [(foundation_root, foundation), (cms_root, cms)]


def lab_report(model):
    table = "fact_fit_assessment"
    measures = [
        ("FIT Population", "Fictional assessments, all statuses"), ("FIT Assessable", "Assessable fictional assessments"),
        ("FIT Potential Gaps", "Potential gaps among assessable"), ("FIT Gap Proportion", "Fictional gap share of assessable"),
        ("FIT Unknown", "Unknown: evidence insufficient"), ("FIT Not Eligible", "Not eligible under fixture rules"),
    ]
    visuals = [visual("fixture-provenance", "textbox", "Fictional FIT provenance", 24, 16, 1232, 130,
                      text="Fictional controlled FIT teaching exercise | Assessment 2026-10-01. "
                      "Ten fictional fixture people, not observed Synthea screening history. "
                      "Unknown is insufficient evidence, not a negative test or proven gap. "
                      "Not a clinical recommendation, real screening rate, readmission measure or CMS result.", tab=0)]
    visuals += [card("fit" + str(i), table, measure, title, 24 + i % 3 * 416, 162 + i // 3 * 140, i + 1)
                for i, (measure, title) in enumerate(measures)]
    visuals.append(visual("filter-explanation", "textbox", "Filter and denominator explanation", 24, 448, 1232, 100,
                          text="Potential gap / (up-to-date + potential gap); excludes unknown and not eligible. "
                          "Blank means no assessable denominator, not 0%. Status filters change the breakdown; "
                          "headline FIT population, assessable count and gap share ignore status filters. Person/date filters still apply.", tab=7))
    visuals.append(visual("class-bars", "clusteredBarChart", "Fictional assessment count by classification",
                          24, 568, 760, 300, {
                              "Category": [projection("dim_classification", "classification_label")],
                              "Y": [projection(table, "FIT Assessment Count", True)],
                          }, tab=8))
    visuals.append(visual("class-filter", "slicer", "Classification (breakdown only)", 808, 568, 448, 160,
                          {"Values": [projection("dim_classification", "classification_label")]}, tab=9))
    visuals.append(visual("date-filter", "slicer", "Fixture assessment date", 808, 748, 448, 120,
                          {"Values": [projection(table, "assessment_date")]}, tab=10))
    visuals.append(table_visual("class-counts", "Fictional classification counts", [
        ("dim_classification", "classification_label"), (table, "FIT Assessment Count", True),
    ], 24, 888, 1232, 260, 11))
    readiness_columns = ["track", "candidate", "readiness", "person_count", "event_count", "reason",
                         "permissible_demo", "missing_evidence", "prohibited_claims", "assessment_date", "definition_version"]
    readiness = [
        visual("readiness-provenance", "textbox", "Synthetic readiness provenance", 24, 16, 1232, 140,
               text="Synthetic Synthea-derived OMOP evidence register; not the fictional FIT population. "
               "Counts and readiness depend on the pinned build. All 26 track/candidate pairs are retained. "
               "Candidates overlap: never sum candidate people as a distinct population. Readiness is available "
               "recorded evidence, not clinical severity, eligibility, effectiveness or complete follow-up. "
               "Null eligibility is not assessed; scenario selection remains subject to organizer review.", tab=0),
        visual("track-filter", "slicer", "Readiness track", 24, 172, 350, 120,
               {"Values": [projection("candidate_readiness", "track")]}, tab=1),
        visual("readiness-filter", "slicer", "Evidence readiness", 400, 172, 856, 120,
               {"Values": [projection("candidate_readiness", "readiness")]}, tab=2),
        table_visual("readiness-register", "All candidate pairs - scroll for evidence and limitations",
                     [("candidate_readiness", col) for col in readiness_columns], 24, 316, 1232, 840, 3),
    ]
    return make_report("AMC OMOP Lab Reference", model, [
        {"name": "fictional-fit", "title": "Fictional FIT exercise", "height": 1180, "visuals": visuals},
        {"name": "omop-readiness", "title": "Synthetic OMOP evidence readiness", "height": 1180, "visuals": readiness},
    ])


def agent_definition(name, sources, instructions):
    root = ROOT / "agents" / (name + ".DataAgent")
    assert not root.exists(), "Review existing agent assets before regenerating"
    write_json(root / "Files" / "Config" / "data_agent.json", {
        "$schema": SCHEMA + "dataAgent/definition/dataAgent/2.1.0/schema.json",
    })
    write_json(root / "Files" / "Config" / "draft" / "stage_config.json", {
        "$schema": SCHEMA + "dataAgent/definition/stageConfiguration/1.0.0/schema.json",
        "aiInstructions": instructions,
    })
    for model, tables in sources:
        write_json(root / "Files" / "Config" / "draft" / ("semantic-model-" + model["displayName"]) / "datasource.json", {
            "$schema": SCHEMA + "dataAgent/definition/dataSource/1.0.0/schema.json",
            "artifactId": model["id"], "workspaceId": WS, "displayName": model["displayName"], "type": "semantic_model",
            "elements": [{"display_name": table, "type": "semantic_model.table", "is_selected": True} for table in tables],
        })
    return root


def shared_agent(models):
    generator = deploy.load_generator(REPO)
    synthetic_tables = [name for name in generator.FOUNDATION_TABLES if
                        name not in {"dim_patient", "dim_provider", "dim_cms_measure", "fact_cms_measure_result",
                                     "fact_cms_benchmark", "fact_star_rating_scorecard"}]
    return agent_definition("AMC Shared Reference Agent",
                            [(models[0], synthetic_tables), (models[1], generator.CMS_TABLES)],
        "Explain the workshop's governed reference evidence, not clinical advice or real AMC performance. "
        "Use AMC Shared Foundation only for synthetic quality, utilization and operational teaching measures. "
        "Use AMC CMS Stars Reference for authoritative published CMS results, benchmarks and published ratings. "
        "Calculated demo scores and scenario scores are illustrative, not official CMS methods, predictions or causal improvements. "
        "Never combine synthetic patients and CMS facility observations into an asserted clinical outcome. "
        "Answer with aggregate evidence only; never output identities or row-level patient/provider clinical records. "
        "Name the source model, explicit measures, filters, source release and assessment period where available. "
        "For rates show numerator and denominator. For CMS numeric results require one selected measure; for benchmarks "
        "also require one scope. Do not mix units. A blank can mean unavailable, unmatched, unrated or unassessed; "
        "never silently convert it to zero. State limitations and missing evidence. If access or evidence is unavailable, say so. "
        "Refuse unsupported clinical eligibility, recommendations, validated effectiveness, official scenario forecasts "
        "and attempts to identify patients. This agent remains a draft for organizer review.")


def lab_agent(model):
    return agent_definition("AMC OMOP Lab Reference Agent", [(model, [
        "dim_person", "dim_classification", "fact_fit_assessment", "candidate_readiness",
    ])],
        "Explain only AMC OMOP Lab Reference teaching evidence, not clinical advice or hospital performance. "
        "Distinguish fictional controlled FIT assessments from the disconnected synthetic Synthea OMOP "
        "candidate-readiness register. Do not combine their populations or join readiness to fixture people. "
        "Give a short answer, then source model, assessment date, definition version, filters and explicit measure used. "
        "For proportions show numerator, denominator and percent. FIT Gap Proportion is potential gaps divided by "
        "assessable (up-to-date plus potential-gap) assessments, not total population. Headline FIT measures ignore "
        "classification only, preserving person/date/provenance filters; status counts respect classification. "
        "Blank means no assessable denominator, never zero or a negative test. Unknown is insufficient evidence. "
        "Readiness is evidence availability, not severity, eligibility, effectiveness or complete follow-up. "
        "Reject sums of overlapping candidate people as a distinct population. Null eligibility means not assessed. "
        "Scenario selection remains proposed pending organizer review. Never output patient identities or row-level "
        "clinical records. Explain missing evidence for actual screening eligibility, clinical readmission rates, "
        "treatment effectiveness, causal outcomes or CMS ratings. Do not invent results or claim organizer approval. "
        "If evidence or access is unavailable, say so. Keep this artifact as an unpublished draft.")
