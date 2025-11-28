"""
Test WebSearchTool prioritization for ICSE sources.
"""
import pytest
from app.tools.web_search_tool import WebSearchTool


def test_prioritize_icse_sources():
    """Test that ICSE sources are prioritized when board is ICSE."""
    tool = WebSearchTool()
    
    # Mock results with mixed sources
    mock_results = [
        {"title": "Generic Source", "snippet": "Some content", "url": "https://example.com/syllabus"},
        {"title": "ICSE Board", "snippet": "Official ICSE", "url": "https://cisceboard.org/publications.html"},
        {"title": "Another Source", "snippet": "More content", "url": "https://other.com/syllabus"},
        {"title": "SelfStudys", "snippet": "ICSE content", "url": "https://www.selfstudys.com/icse"},
    ]
    
    # Test ICSE prioritization
    prioritized = tool._prioritize_results(mock_results, "ICSE")
    
    # First two results should be from priority sources
    assert len(prioritized) == 4
    assert "cisceboard.org" in prioritized[0]["url"] or "selfstudys.com" in prioritized[0]["url"]
    assert "cisceboard.org" in prioritized[1]["url"] or "selfstudys.com" in prioritized[1]["url"]
    
    # All results should still be present
    assert len(prioritized) == len(mock_results)


def test_prioritize_non_icse_unchanged():
    """Test that non-ICSE boards don't change result order."""
    tool = WebSearchTool()
    
    mock_results = [
        {"title": "Source 1", "snippet": "Content 1", "url": "https://example.com/1"},
        {"title": "Source 2", "snippet": "Content 2", "url": "https://example.com/2"},
    ]
    
    # Test CBSE (should not prioritize)
    prioritized = tool._prioritize_results(mock_results, "CBSE")
    
    # Order should remain unchanged
    assert prioritized == mock_results


def test_prioritize_empty_results():
    """Test that empty results are handled correctly."""
    tool = WebSearchTool()
    
    prioritized = tool._prioritize_results([], "ICSE")
    assert prioritized == []

