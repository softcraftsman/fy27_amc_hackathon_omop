-- Run only against the app's resolved SQL database, after owner review.
-- Idempotent. The facilitator controls which lessons participants see by
-- editing workshop.LessonRelease (see tools\release.sql); the app only reads it.
IF SCHEMA_ID('workshop') IS NULL EXEC('CREATE SCHEMA workshop');
IF OBJECT_ID('workshop.LessonRelease') IS NULL
CREATE TABLE workshop.LessonRelease (
    pageId nvarchar(80) NOT NULL PRIMARY KEY,
    released bit NOT NULL DEFAULT 0,
    changedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME()
);

-- Seed one row per lesson. Existing rows are never changed, so re-running this
-- script cannot undo a release decision. The intro and setup check start open.
INSERT INTO workshop.LessonRelease (pageId, released)
SELECT v.pageId, v.released
FROM (VALUES
    ('01_intro', 1),
    ('02_environment_check', 1),
    ('03_lab1_omop_notebook', 0),
    ('04_lab2_omop_semantic_model', 0),
    ('05_lab3_omop_report', 0),
    ('06_lab4_omop_data_agent', 0),
    ('07_open_hack_kickoff', 0),
    ('08_open_hack_challenges', 0),
    ('09_architecture', 0),
    ('10_foundry_stretch', 0),
    ('11_omop_data_reference', 0),
    ('12_cms_reference', 0)
) AS v(pageId, released)
WHERE NOT EXISTS (SELECT 1 FROM workshop.LessonRelease r WHERE r.pageId = v.pageId);
