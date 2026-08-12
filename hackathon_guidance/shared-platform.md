# Shared Platform

## Purpose

The shared platform removes setup friction and prevents incompatible
definitions without completing the domain work on behalf of participants.

## Shared data contract

All teams use the same conformed dimensions:

- Date
- Patient
- Organization
- Facility
- Provider
- Service Line
- Diagnosis
- Payer
- CMS Measure

The Gold facts preserve their documented grains:

| Fact | Grain |
|---|---|
| Readmission | One row per eligible index discharge |
| Mortality | One row per inpatient encounter |
| HCAHPS | One row per synthetic survey response |
| Patient Safety | One row per synthetic safety event |
| Preventive Care | One row per synthetic care opportunity |
| Access and Effectiveness | One row per synthetic scheduled service or referral |
| CMS Measure Result | One row per facility, measure, period, release, and source |
| CMS Benchmark | One row per measure, geography, period, and release |
| Star Rating Scorecard | One row per matched facility and source release |

## Shared semantic models

### Multi-AMC Shared Foundation

Shared responsibilities:

- Direct Lake access to managed Gold tables
- Fact-to-dimension relationships
- Hidden surrogate and technical columns
- Business-friendly descriptions and formatting
- Foundational counts, rates, and benchmark measures
- Explicit synthetic-data indicators
- Consistent CMS and reporting-period context

This model intentionally does not include domain-specific driver logic,
predictions, intervention scoring, or recommended actions.

### Multi-AMC CMS Stars Reference

Shared responsibilities:

- CMS measure catalog and directionality
- Facility-level CMS results
- National and North Carolina benchmark distributions
- CMS-published overall ratings
- The exact labels **Published Overall Star Rating**, **Demo Calculated Star
  Score**, and **Demo Scenario Score**
- Consistent facility and reporting-period context

These labels are mandatory in reports and agents. See
[CMS Stars guidance](cms-stars-guidance.md) for usage rules.

## Shared Fabric IQ vocabulary

The base ontology contains:

- Organization
- Facility
- Patient
- Provider
- Service Line
- CMS Measure
- Measure Result
- Benchmark
- Reporting Period
- Star Rating Assessment

The base relationships describe organizational containment, measure results,
benchmarks, reporting periods, and star assessments. Domain teams should add
their own entities and relationships in team-controlled artifacts.

## Governance boundaries

| Centrally governed | Team controlled |
|---|---|
| Table grains and keys | Domain-specific calculations |
| Conformed dimensions | Experimental measures |
| Published CMS values | Driver and root-cause methods |
| Official methodology references | Predictive models |
| Provenance labeling | Reports and user experiences |
| Shared names and descriptions | Agents and MCP tools |
| Certified model releases | Domain ontology extensions |

## Measure promotion

Teams can create experimental measures freely. A measure is promoted into a
certified shared model only when it has:

1. A clear business definition and owner.
2. A documented numerator, denominator, grain, and exclusions.
3. Correct synthetic or authoritative provenance.
4. Validation across facilities and reporting periods.
5. A unique name that does not conflict with an existing governed measure.
