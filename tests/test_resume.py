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
