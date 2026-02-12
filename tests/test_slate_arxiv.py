# test_slate_arxiv.py

import pytest
from slate.slate_arxiv import ArxivClient, ArxivPaper

@pytest.fixture
def arxiv_client():
    return ArxivClient()

def test_to_dict(arxiv_paper):
    assert isinstance(arxiv_paper.to_dict(), dict)

def test_search(arxiv_client):
    papers = arxiv_client.search("quantum")
    assert len(papers) > 0
    for paper in papers:
        assert isinstance(paper, ArxivPaper)
        assert "id" in paper.to_dict()
        assert "title" in paper.to_dict()

def test_parse_atom_response(arxiv_client):
    xml_data = "<atom:entry xmlns:atom='http://www.w3.org/2005/Atom'><arxiv:id>1907.10683</arxiv:id><atom:title>Title of the Paper</atom:title></atom:entry>"
    papers = arxiv_client._parse_atom_response(xml_data)
    assert len(papers) == 1
    assert isinstance(papers[0], ArxivPaper)
    assert papers[0].id == "1907.10683"
    assert papers[0].title == "Title of the Paper"

@pytest.mark.skip(reason="Integration test, requires internet connection")
def test_search_integration(arxiv_client):
    papers = arxiv_client.search("quantum", max_results=5)
    assert len(papers) <= 5
    for paper in papers:
        assert isinstance(paper, ArxivPaper)
        assert "id" in paper.to_dict()
        assert "title" in paper.to_dict()