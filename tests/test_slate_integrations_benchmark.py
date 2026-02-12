# test_slate_integrations_benchmark.py

import pytest
from slate.slate_integrations_benchmark import (
    benchmark_arxiv_search,
    benchmark_arxiv_summarization_gpu,
    benchmark_media_generation,
    run_benchmarks,
)

def test_benchmark_arxiv_search(mocker):
    # Mock the search function to return results
    mocker.patch("slate.slate_integrations_benchmark.get_arxiv_client").return_value.search.return_value = [{"id": "test_paper"}]
    result = benchmark_arxiv_search()
    assert result["name"] == "arxiv_search"
    assert result["status"] == "OK"

def test_benchmark_arxiv_summarization_gpu(mocker):
    # Mock the search and summary functions to return results
    mocker.patch("slate.slate_integrations_benchmark.get_arxiv_client").return_value.search.return_value = [{"id": "test_paper"}]
    mocker.patch("slate.slate_integrations_benchmark.summary").return_value = {"model": "test_model"}
    result = benchmark_arxiv_summarization_gpu()
    assert result["name"] == "arxiv_summary_gpu"
    assert result["status"] == "OK"
    assert result["model"] == "test_model"

def test_benchmark_media_generation():
    result = benchmark_media_generation()
    assert result["name"] == "media_generation_hero"
    assert result["status"] == "OK"

def test_run_benchmarks(mocker):
    # Mock the benchmark functions to return results
    mocker.patch("slate.slate_integrations_benchmark.benchmark_arxiv_search").return_value = {"name": "test_search"}
    mocker.patch("slate.slate_integrations_benchmark.benchmark_arxiv_summarization_gpu").return_value = {"name": "test_summary_gpu"}
    mocker.patch("slate.slate_integrations_benchmark.benchmark_media_generation").return_value = {"name": "test_media_gen"}
    results = run_benchmarks()
    assert len(results["integrations"]) == 3
    assert results["timestamp"] > 0

if __name__ == "__main__":
    pytest.main([__file__])