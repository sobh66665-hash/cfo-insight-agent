from scripts.discover_financial_publications import (
    PageParser,
    is_relevant,
    same_publisher_domain,
)


def test_parser_extracts_anchor_text_and_href():
    parser = PageParser()
    parser.feed('<a href="/reports/2026">Annual Financial Report 2026</a>')
    assert parser.links == [
        {"href": "/reports/2026", "title": "Annual Financial Report 2026"}
    ]


def test_relevance_matches_financial_publications():
    assert is_relevant("SME finance outlook", "https://example.org/research/2026")
    assert not is_relevant("Contact us", "https://example.org/contact")


def test_publisher_domain_guard_allows_subdomains_only():
    assert same_publisher_domain("https://example.org/reports", "https://data.example.org/report/1")
    assert not same_publisher_domain("https://example.org/reports", "https://example.org.attacker.test/report")
    assert not same_publisher_domain("https://example.org/reports", "https://other.test/report")
