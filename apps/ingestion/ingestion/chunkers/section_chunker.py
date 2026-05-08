"""Section-aware chunker for financial documents.



Produces chunks that respect section boundaries and paragraph structure,

rather than blindly splitting at token windows. This is critical for

financial documents where context within a section matters.

"""



import re

import logging

from dataclasses import dataclass, field



import tiktoken



logger = logging.getLogger(__name__)



# Target chunk sizes

DEFAULT_CHUNK_SIZE = 512  # tokens

DEFAULT_CHUNK_OVERLAP = 64  # tokens

MAX_CHUNK_SIZE = 1024  # hard cap



# Initialize tokenizer (cl100k_base is used by text-embedding-3-small)

_tokenizer = tiktoken.get_encoding("cl100k_base")





@dataclass

class Chunk:

    """A single text chunk with metadata."""



    text: str

    token_count: int

    chunk_order: int

    section_label: str

    section_title: str

    char_start: int

    char_end: int

    metadata: dict = field(default_factory=dict)





def count_tokens(text: str) -> int:

    """Count tokens using tiktoken."""

    return len(_tokenizer.encode(text))





def _split_into_paragraphs(text: str) -> list[str]:

    """Split text into paragraphs, preserving non-trivial ones."""

    paragraphs = re.split(r"\n{2,}", text)

    return [p.strip() for p in paragraphs if p.strip() and len(p.strip()) > 20]





def _merge_paragraphs_into_chunks(

    paragraphs: list[str],

    chunk_size: int = DEFAULT_CHUNK_SIZE,

    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,

) -> list[str]:

    """Merge paragraphs into chunks of approximately chunk_size tokens.



    Uses a greedy approach: add paragraphs until we exceed chunk_size,

    then start a new chunk with overlap from the last paragraph.

    """

    if not paragraphs:

        return []



    chunks: list[str] = []

    current_paragraphs: list[str] = []

    current_tokens = 0



    for para in paragraphs:

        para_tokens = count_tokens(para)



        # If a single paragraph exceeds max chunk size, split it by sentences

        if para_tokens > MAX_CHUNK_SIZE:

            # Flush current

            if current_paragraphs:

                chunks.append("\n\n".join(current_paragraphs))

                current_paragraphs = []

                current_tokens = 0



            # Split large paragraph into sentences

            sentences = re.split(r"(?<=[.!?])\s+", para)

            sent_buffer: list[str] = []

            sent_tokens = 0

            for sent in sentences:

                st = count_tokens(sent)

                if sent_tokens + st > chunk_size and sent_buffer:

                    chunks.append(" ".join(sent_buffer))

                    # Overlap: keep last sentence

                    sent_buffer = sent_buffer[-1:] if chunk_overlap > 0 else []

                    sent_tokens = count_tokens(" ".join(sent_buffer))

                sent_buffer.append(sent)

                sent_tokens += st

            if sent_buffer:

                chunks.append(" ".join(sent_buffer))

            continue



        # Would adding this paragraph exceed target?

        if current_tokens + para_tokens > chunk_size and current_paragraphs:

            chunks.append("\n\n".join(current_paragraphs))



            # Overlap: keep last paragraph if it fits

            if chunk_overlap > 0 and current_paragraphs:

                last = current_paragraphs[-1]

                last_tokens = count_tokens(last)

                if last_tokens <= chunk_overlap:

                    current_paragraphs = [last]

                    current_tokens = last_tokens

                else:

                    current_paragraphs = []

                    current_tokens = 0

            else:

                current_paragraphs = []

                current_tokens = 0



        current_paragraphs.append(para)

        current_tokens += para_tokens



    # Flush remaining

    if current_paragraphs:

        chunks.append("\n\n".join(current_paragraphs))



    return chunks





def chunk_section(

    text: str,

    section_label: str,

    section_title: str,

    section_order: int,

    chunk_size: int = DEFAULT_CHUNK_SIZE,

    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,

    base_chunk_order: int = 0,

) -> list[Chunk]:

    """Chunk a single section into appropriately sized pieces.



    Args:

        text: Section text.

        section_label: Label (e.g., "mda", "risk_factors").

        section_title: Human-readable title.

        section_order: Order of this section in the document.

        chunk_size: Target tokens per chunk.

        chunk_overlap: Overlap tokens between chunks.

        base_chunk_order: Starting chunk order number.



    Returns:

        List of Chunk objects.

    """

    paragraphs = _split_into_paragraphs(text)

    if not paragraphs:

        return []



    chunk_texts = _merge_paragraphs_into_chunks(paragraphs, chunk_size, chunk_overlap)



    chunks: list[Chunk] = []

    char_pos = 0



    for i, chunk_text in enumerate(chunk_texts):

        token_count = count_tokens(chunk_text)



        # Find position in original text

        idx = text.find(chunk_text[:50], char_pos)

        if idx == -1:

            idx = char_pos

        char_end = idx + len(chunk_text)



        chunks.append(

            Chunk(

                text=chunk_text,

                token_count=token_count,

                chunk_order=base_chunk_order + i,

                section_label=section_label,

                section_title=section_title,

                char_start=idx,

                char_end=char_end,

                metadata={

                    "section_order": section_order,

                    "chunk_index_in_section": i,

                    "total_chunks_in_section": len(chunk_texts),

                },

            )

        )

        char_pos = max(char_pos, idx + 1)



    return chunks





def chunk_document(

    sections: list[dict],

    chunk_size: int = DEFAULT_CHUNK_SIZE,

    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,

) -> list[Chunk]:

    """Chunk an entire document given its parsed sections.



    Args:

        sections: List of dicts with keys: text, label, title, section_order.

        chunk_size: Target tokens per chunk.

        chunk_overlap: Overlap tokens between chunks.



    Returns:

        List of Chunk objects ordered by document position.

    """

    all_chunks: list[Chunk] = []

    chunk_order = 0



    for section in sections:

        section_chunks = chunk_section(

            text=section["text"],

            section_label=section.get("label", "other"),

            section_title=section.get("title", ""),

            section_order=section.get("section_order", 0),

            chunk_size=chunk_size,

            chunk_overlap=chunk_overlap,

            base_chunk_order=chunk_order,

        )

        all_chunks.extend(section_chunks)

        chunk_order += len(section_chunks)



    logger.info(f"Chunked document into {len(all_chunks)} chunks across {len(sections)} sections")

    return all_chunks


