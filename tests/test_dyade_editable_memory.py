import pytest
from dyade_editable_memory import EditableMemory


def test_edit_recall_forget_and_provenance(tmp_path):
    memory = EditableMemory(tmp_path / "dyade.sqlite")
    first = memory.put(owner="u", project="p", memory_id="rule", content="old",
                       source="agent", source_ref="session:1")
    assert first["revision"] == 1
    assert first["authority"] == "none"
    with pytest.raises(ValueError, match="stale"):
        memory.put(owner="u", project="p", memory_id="rule", content="bad",
                   source="agent", source_ref="session:2", expected_revision=0)
    second = memory.put(owner="u", project="p", memory_id="rule", content="corrected",
                        source="owner", source_ref="decision:1", expected_revision=1)
    assert second["revision"] == 2
    current = memory.current(owner="u", projects=["p"])
    assert len(current) == 1
    assert current[0]["content"] == "corrected"
    assert current[0]["source"] == "owner"
    assert current[0]["verification"] == "unverified"
    assert memory.current(owner="other", projects=["p"]) == []
    assert memory.current(owner="u", projects=["other"]) == []
    memory.close()

    memory = EditableMemory(tmp_path / "dyade.sqlite")
    memory.forget(owner="u", project="p", memory_id="rule",
                  source="owner", source_ref="decision:2", expected_revision=2)
    assert memory.current(owner="u", projects=["p"]) == []
    assert memory.db.execute("SELECT COUNT(*) FROM editable_memory_revisions").fetchone()[0] == 3
    with pytest.raises(ValueError):
        memory.forget(owner="u", project="p", memory_id="rule",
                      source="owner", source_ref="decision:3", expected_revision=3)
    memory.close()


def test_validation_fails_closed(tmp_path):
    memory = EditableMemory(tmp_path / "dyade.sqlite")
    with pytest.raises(ValueError):
        memory.put(owner="", project="p", memory_id="x", content="x", source="s", source_ref="r")
    with pytest.raises(ValueError):
        memory.put(owner="u", project="p", memory_id="x", content=" ", source="s", source_ref="r")
    with pytest.raises(ValueError):
        memory.current(owner="u", projects=[])
    with pytest.raises(ValueError):
        memory.current(owner="u", projects=["p"], limit=True)
    with pytest.raises(ValueError):
        memory.forget(owner="u", project="p", memory_id="x", source="s",
                      source_ref="r", expected_revision=0)
    memory.close()
