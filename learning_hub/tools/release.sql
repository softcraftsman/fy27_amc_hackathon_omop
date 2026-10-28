-- Facilitator release control. Set the 1/0 flag for each lesson, then run against
-- the app SQL database (sqlcmd -S <server>,1433 -d <db> -G -i tools\release.sql).
-- Changes show in the course navigation within about a minute; no redeploy needed.
MERGE workshop.LessonRelease AS target
USING (VALUES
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
) AS source(pageId, released)
ON target.pageId = source.pageId
WHEN MATCHED AND target.released <> source.released
    THEN UPDATE SET released = source.released, changedAt = SYSUTCDATETIME()
WHEN NOT MATCHED THEN INSERT (pageId, released) VALUES (source.pageId, source.released);

SELECT pageId, released, changedAt FROM workshop.LessonRelease ORDER BY pageId;
