"""SEC filing HTML parser — extract text and identify sections.



Handles 10-K and 10-Q HTML filings from EDGAR, identifying standard sections

like Business, MD&A, Risk Factors, Financial Statements, etc.

"""



import re

import logging

from dataclasses import dataclass, field

from html.parser import HTMLParser



from bs4 import BeautifulSoup



logger = logging.getLogger(__name__)



# Regex patterns for section headers in SEC filings

SECTION_PATTERNS_10K = [

    (r"(?i)\b(?:item\s*1[.\s]*(?:business))", "business"),

    (r"(?i)\b(?:item\s*1a[.\s]*(?:risk\s*factors))", "risk_factors"),

    (r"(?i)\b(?:item\s*7[.\s]*(?:management.s\s*discussion))", "mda"),

    (r"(?i)\b(?:item\s*7a[.\s]*(?:quantitative))", "mda"),

    (r"(?i)\b(?:item\s*8[.\s]*(?:financial\s*statements))", "financial_statements"),

    (r"(?i)\b(?:item\s*9[.\s]*(?:changes\s*in))", "other"),

    (r"(?i)\b(?:item\s*10[.\s]*(?:directors))", "other"),

    (r"(?i)\b(?:item\s*11[.\s]*(?:executive\s*compensation))", "other"),

    (r"(?i)\b(?:item\s*12[.\s]*(?:security\s*ownership))", "other"),

    (r"(?i)\b(?:item\s*13[.\s]*(?:certain\s*relationships))", "other"),

    (r"(?i)\b(?:item\s*14[.\s]*(?:principal))", "other"),

    (r"(?i)\b(?:item\s*15[.\s]*(?:exhibit))", "other"),

    (r"(?i)\b(?:notes?\s*to\s*(?:the\s*)?(?:consolidated\s*)?financial\s*statements)", "footnotes"),

    (r"(?i)\b(?:forward[- ]looking\s*statements?)", "overview"),

    (r"(?i)\b(?:liquidity\s*and\s*capital\s*resources)", "liquidity"),

    (r"(?i)\b(?:capital\s*allocation)", "capital_allocation"),

    (r"(?i)\b(?:guidance|outlook)", "guidance"),

]



SECTION_PATTERNS_10Q = [

    (r"(?i)\b(?:item\s*1[.\s]*(?:financial\s*statements))", "financial_statements"),

    (r"(?i)\b(?:item\s*2[.\s]*(?:management.s\s*discussion))", "mda"),

    (r"(?i)\b(?:item\s*3[.\s]*(?:quantitative))", "mda"),

    (r"(?i)\b(?:item\s*4[.\s]*(?:controls))", "other"),

    (r"(?i)\b(?:notes?\s*to\s*(?:the\s*)?(?:consolidated\s*)?financial\s*statements)", "footnotes"),

    (r"(?i)\b(?:liquidity\s*and\s*capital\s*resources)", "liquidity"),

    (r"(?i)\b(?:guidance|outlook)", "guidance"),

]





@dataclass

class ParsedSection:

    """A parsed section from a filing."""



    label: str  # maps to SectionLabel enum values

    title: str

    text: str

    section_order: int

    char_start: int

    char_end: int





@dataclass

class ParsedFiling:

    """A fully parsed SEC filing."""



    full_text: str

    sections: list[ParsedSection] = field(default_factory=list)

    title: str = ""

    total_chars: int = 0





def strip_html_to_text(html_content: str) -> str:

    """Convert HTML to clean text, preserving paragraph breaks.



    Uses BeautifulSoup for robust handling of SEC HTML which is

    often malformed with nested tables and inline styles.

    """

    soup = BeautifulSoup(html_content, "html.parser")



    # Remove script and style elements

    for element in soup(["script", "style", "head"]):

        element.decompose()



    # Get text with paragraph separators

    text = soup.get_text(separator="\n")



    # Clean up excessive whitespace

    lines = []

    for line in text.splitlines():

        stripped = line.strip()

        if stripped:

            lines.append(stripped)



    text = "\n".join(lines)



    # Collapse 3+ newlines to 2

    text = re.sub(r"\n{3,}", "\n\n", text)



    return text





def _find_section_boundaries(

    text: str, patterns: list[tuple[str, str]]

) -> list[tuple[int, str, str]]:

    """Find section header positions in text.



    Returns:

        List of (char_position, label, matched_text) tuples, sorted by position.

    """

    boundaries: list[tuple[int, str, str]] = []



    for pattern, label in patterns:

        for match in re.finditer(pattern, text):

            boundaries.append((match.start(), label, match.group().strip()))



    # Sort by position

    boundaries.sort(key=lambda x: x[0])



    # Deduplicate: if two boundaries are within 100 chars, keep the first

    deduped: list[tuple[int, str, str]] = []

    for boundary in boundaries:

        if deduped and boundary[0] - deduped[-1][0] < 100:

            continue

        deduped.append(boundary)



    return deduped





def parse_sec_filing(

    html_content: str,

    filing_type: str = "10-K",

) -> ParsedFiling:

    """Parse a SEC filing from HTML into structured sections.



    Args:

        html_content: Raw HTML of the filing.

        filing_type: Type of filing (10-K, 10-Q) to select section patterns.



    Returns:

        ParsedFiling with extracted text and section boundaries.

    """

    # Convert HTML to text

    full_text = strip_html_to_text(html_content)



    if not full_text.strip():

        return ParsedFiling(full_text="", sections=[], total_chars=0)



    # Select patterns based on filing type

    if filing_type in ("10-K", "10-K/A"):

        patterns = SECTION_PATTERNS_10K

    elif filing_type in ("10-Q", "10-Q/A"):

        patterns = SECTION_PATTERNS_10Q

    else:

        # For other types, use 10-K patterns as fallback

        patterns = SECTION_PATTERNS_10K



    # Find section boundaries

    boundaries = _find_section_boundaries(full_text, patterns)



    sections: list[ParsedSection] = []



    if not boundaries:

        # No sections found — treat entire text as one section

        sections.append(

            ParsedSection(

                label="other",

                title=filing_type,

                text=full_text,

                section_order=0,

                char_start=0,

                char_end=len(full_text),

            )

        )

    else:

        # Create sections from boundaries

        # Preamble before first section

        if boundaries[0][0] > 200:

            preamble_text = full_text[: boundaries[0][0]].strip()

            if preamble_text:

                sections.append(

                    ParsedSection(

                        label="overview",

                        title="Preamble",

                        text=preamble_text,

                        section_order=0,

                        char_start=0,

                        char_end=boundaries[0][0],

                    )

                )



        for i, (pos, label, header_text) in enumerate(boundaries):

            # End position is start of next section, or end of document

            end_pos = boundaries[i + 1][0] if i + 1 < len(boundaries) else len(full_text)

            section_text = full_text[pos:end_pos].strip()



            if len(section_text) < 50:

                continue  # Skip trivially short sections



            sections.append(

                ParsedSection(

                    label=label,

                    title=header_text,

                    text=section_text,

                    section_order=len(sections),

                    char_start=pos,

                    char_end=end_pos,

                )

            )



    # Extract title from first ~500 chars

    title_text = full_text[:500]

    title_match = re.search(r"(?i)(ANNUAL REPORT|QUARTERLY REPORT|FORM\s+\d+)", title_text)

    title = title_match.group(0) if title_match else filing_type



    logger.info(

        f"Parsed {filing_type}: {len(sections)} sections, {len(full_text)} chars total"

    )



    return ParsedFiling(

        full_text=full_text,

        sections=sections,

        title=title,

        total_chars=len(full_text),

    )


