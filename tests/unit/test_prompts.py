from string import Template

import pytest

from prsi.prompts import RESOURCES, Step, load_steps


@pytest.mark.parametrize("step", load_steps().values(), ids=lambda s: s.name)
def test_every_step_is_usable(step):
    names = Template((RESOURCES / "prompts" / step.file).read_text("utf-8")).get_identifiers()
    assert names
    text = step.prompt(**{n: f"<{n}>" for n in names})
    assert all(f"<{n}>" in text for n in names)
    if step.schema:
        assert step.json_schema()["type"] == "object"


def test_missing_value_is_an_error():
    with pytest.raises(KeyError):
        load_steps()["fix"].prompt(ticket="PROJ-1")


@pytest.mark.parametrize("kw", [{"agent": "other"}, {"agent": "local", "read_only": True},
                                {"agent": "local", "schema": "review.json"}])
def test_impossible_steps_are_rejected(kw):
    with pytest.raises(ValueError):
        Step("x", file="fix.md", **kw)
