"""A run resumes from any stage, with the candidates the stage before it saved."""

import pytest

from brand import Filter, Generate, Score, run_pipeline

NAMES = ["alpha", "beta", "gamma", "delta"]


def _stages():
    return [
        Generate("from_list", params={"names": NAMES}),
        Score(["name_length"]),
        Filter(top_n=2, by="name_length"),
        Score(["syllables"]),
        Filter(rules={"syllables": 2}),
    ]


@pytest.mark.parametrize("resume_from", [1, 2, 3, 4])
def test_resuming_gives_what_the_whole_run_gave(resume_from):
    whole = run_pipeline(_stages(), project_name="demo")["candidates"]
    assert [c["name"] for c in whole] == ["alpha", "gamma"]
    resumed = run_pipeline(_stages(), project_name="demo", resume_from=resume_from)
    assert resumed["candidates"] == whole


def test_resuming_after_given_names_keeps_them():
    run_pipeline(_stages(), project_name="demo")  # generated names are there already
    whole = run_pipeline(_stages(), names=["omega", "nu"], project_name="demo")
    resumed = run_pipeline(_stages(), project_name="demo", resume_from=1)
    assert resumed["candidates"] == whole["candidates"]
    assert [c["name"] for c in resumed["candidates"]] == ["omega"]


def test_resuming_reads_the_stage_of_the_pipeline_not_a_leftover():
    names = Generate("from_list", params={"names": NAMES})
    run_pipeline([names, Filter(top_n=1)], project_name="demo")  # stage 1: a filter
    stages = [names, Score(["name_length"]), Score(["syllables"])]
    whole = run_pipeline(stages, project_name="demo")["candidates"]
    resumed = run_pipeline(stages, project_name="demo", resume_from=2)
    assert len(whole) == 4 and resumed["candidates"] == whole


@pytest.mark.parametrize("resume_from", [2, 4])
def test_resuming_after_a_stage_that_never_ran_is_refused(resume_from):
    names = Generate("from_list", params={"names": NAMES})
    run_pipeline([names, Filter(top_n=1)], project_name="demo")
    stages = [names, Score(["name_length"]), Score(["syllables"])]
    with pytest.raises(FileNotFoundError, match="no artifacts found for stage"):
        run_pipeline(stages, project_name="demo", resume_from=resume_from)


def test_resuming_after_a_stage_of_a_subclass():
    class NameLength(Score):
        """A stage of the caller's own."""

    stages = [
        Generate("from_list", params={"names": NAMES}),
        NameLength(["name_length"]),
        Filter(top_n=2),
    ]
    whole = run_pipeline(stages, project_name="demo")["candidates"]
    resumed = run_pipeline(stages, project_name="demo", resume_from=2)["candidates"]
    assert resumed == whole
