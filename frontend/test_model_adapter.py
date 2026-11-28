"""Check that only supported aggregate model runs reach the frontend."""

from data_service import model_runs
from cluster_presentation import AXES, describe, means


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

    for mart in ("memory", "interruption"):
        rejected = model_runs(mart, include_exploratory=True)
        assert len(rejected) == 1
        assert rejected[0]["validation_status"] == "rejected"
        assert not model_runs(mart)
        assert sum(cluster["size"] for cluster in rejected[0]["clusters"]) == rejected[0]["metrics"]["train_rows"]


def test_each_displayed_cluster_has_recorded_axes_and_grounded_description():
    for mart, axes in AXES.items():
        run = model_runs(mart, include_exploratory=True)[0]
        for cluster in run["clusters"]:
            values = means(cluster)
            assert all(axis in values for axis in axes[:2])
            title, detail = describe(mart, cluster, run["clusters"])
            assert title and detail
            assert "diagnosis" not in title.lower()
        if mart in ("memory", "interruption"):
            assert run["validation_status"] == "rejected"
