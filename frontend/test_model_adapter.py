"""Check that only supported aggregate model runs reach the frontend."""

from data_service import model_runs
from cluster_presentation import AXES, GLOSSARY, describe, means


def test_source_model_statuses_and_aggregate_counts():
    for mart in ("youth", "parent"):
        exploratory = model_runs(mart, include_exploratory=True)
        assert len(exploratory) == 1
        assert exploratory[0]["validation_status"] == "exploratory"
        assert not model_runs(mart)
        assert sum(cluster["size"] for cluster in exploratory[0]["clusters"]) == exploratory[0]["metrics"]["rows_clustered"]

    ukhls = model_runs("ukhls")
    assert len(ukhls) == 1
    assert ukhls[0]["validation_status"] == "validated"
    assert ukhls[0]["metrics"]["test_rows"] > 0
    assert sum(cluster["size"] for cluster in ukhls[0]["clusters"]) == ukhls[0]["metrics"]["train_rows"]

    for mart, expected_k in (("memory", 2), ("interruption", 3)):
        nature = model_runs(mart, include_exploratory=True)
        assert len(nature) == 1
        assert nature[0]["validation_status"] == "exploratory"
        assert not model_runs(mart)
        assert len(nature[0]["clusters"]) == expected_k
        assert sum(cluster["size"] for cluster in nature[0]["clusters"]) == nature[0]["metrics"]["train_rows"]


def test_each_displayed_cluster_has_recorded_axes_and_grounded_description():
    for mart, axes in AXES.items():
        run = model_runs(mart, include_exploratory=True)[0]
        for cluster in run["clusters"]:
            values = means(cluster)
            assert all(axis in values for axis in axes[:2])
            title, detail = describe(mart, cluster, run["clusters"], run["validation_status"])
            assert title and detail
            assert "diagnosis" not in title.lower()
        assert GLOSSARY[mart]
        if mart in ("memory", "interruption"):
            assert "exploratory" in describe(mart, run["clusters"][0], run["clusters"], run["validation_status"])[1]
