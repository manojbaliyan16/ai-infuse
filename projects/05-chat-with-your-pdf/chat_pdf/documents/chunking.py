"""The four ways of cutting a page into chunks.

It exists so the strategies can be compared on the same questions, and the best one chosen by score.
"""

# ⑥ Import regular expressions, the recursive splitter.
import re

from langchain_text_splitters import RecursiveCharacterTextSplitter

STRATEGIES = ["fixed", "recursive", "semantic", "structure"]
# Neighbouring sentences less similar than this start a new chunk in the semantic strategy.
SEMANTIC_BREAK = 0.35


# (81) Cut every N characters.
def fixed(text, size, overlap):
    """What: slices the text into pieces of exactly size characters, repeating overlap characters.

    Why: the simplest strategy, and the baseline the others must beat. It cuts through words.

    @param text: Text of one page
    @param size: Characters per chunk
    @param overlap: Characters repeated from the previous chunk
    @return: A list of pieces
    """
    step = max(1, size - overlap)
    return [piece for start in range(0, len(text), step) if (piece := text[start:start + size].strip())]


# ㊿ Cut at the largest natural break that fits.
def recursive(text, size, overlap):
    """What: splits at blank lines, then lines, then spaces.

    Why: the usual default, since pieces rarely break mid-word.

    @param text: Text of one page
    @param size: Most characters per chunk
    @param overlap: Characters repeated from the previous chunk
    @return: A list of pieces
    """
    return RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap).split_text(text)


# (82) Group neighbouring sentences that are about the same thing.
def semantic(text, size, embeddings):
    """What: starts a new chunk where a sentence is unlike the one before, or when the chunk is full.

    Why: chunks then follow the topic instead of a character count.

    @param text: Text of one page
    @param size: Most characters per chunk
    @param embeddings: The embedding model used to compare sentences
    @return: A list of pieces
    """
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n", text) if s.strip()]
    if not sentences:
        return []
    vectors = embeddings.embed_documents(sentences)
    pieces = [sentences[0]]
    for i in range(1, len(sentences)):
        alike = sum(a * b for a, b in zip(vectors[i - 1], vectors[i]))
        # A short line is usually a heading, so it stays with what follows it.
        heading = len(sentences[i - 1]) < 30
        if (alike >= SEMANTIC_BREAK or heading) and len(pieces[-1]) + len(sentences[i]) < size:
            pieces[-1] += "\n" + sentences[i]
        else:
            pieces.append(sentences[i])
    return pieces


# (83) Cut at headings, found by their larger type.
def structure(page, text, size, overlap):
    """What: reads the font size of each piece of text and starts a new chunk at every heading.

    Why: each section stays together with its title. Without headings it falls back to recursive.

    @param page: The pypdf page, which knows the font sizes
    @param text: Text of the page
    @param size: Most characters per chunk
    @param overlap: Characters repeated when a long section has to be split
    @return: A list of pieces
    """
    seen = []

    def visit(part, cm, tm, font, font_size):
        """What: records each piece of text with its printed size. Why: headings are larger.

        @param part: The text
        @param cm: Page transformation matrix
        @param tm: Text matrix
        @param font: Font dictionary, not used
        @param font_size: Size before scaling
        """
        if part.strip():
            seen.append((round(abs(font_size * (tm[3] or 1) * (cm[3] or 1)), 1), part.strip()))

    page.extract_text(visitor_text=visit)
    if not seen:
        return []
    # The size most characters are printed in is the body text.
    weights = {}
    for font_size, part in seen:
        weights[font_size] = weights.get(font_size, 0) + len(part)
    body = max(weights, key=weights.get)
    headings = {part for font_size, part in seen if font_size > body * 1.1}
    if not headings:
        return recursive(text, size, overlap)
    sections = [""]
    for line in text.split("\n"):
        if any(line.strip().startswith(h) for h in headings) and len(sections[-1]) > 60:
            sections.append("")
        sections[-1] += line + "\n"
    return [piece for section in sections for piece in recursive(section, size, overlap)]
