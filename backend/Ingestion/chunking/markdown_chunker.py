"""Pure formatting and grouping, then budget checks and provenance."""
import hashlib
import json
import math
import re
from typing import Callable
import logfire
from ..schemas.document import DocumentBlock, ParsedDocument
from ..schemas.chunk import Citation, DocumentChunk, Piece, Section
from .token_counter import MODEL, estimate_tokens

BOUNDARIES = {"heading", "thematic_break"}


def format_block(block: DocumentBlock) -> str:
    if not isinstance(block, DocumentBlock):
        raise TypeError("Expected DocumentBlock")
    if block.block_type in BOUNDARIES:
        return ""
    if block.block_type != "code":
        return block.content
    code = block.content
    language = block.language or ""
    if re.search(r"[\r\n`]", language):
        raise ValueError("Invalid code fence label")
    width = max((len(x) for x in re.findall(r"`+", code)), default=0)
    fence = "`" * max(3, width + 1)
    newline = "\n" if code and not code.endswith("\n") else ""
    return f"{fence}{language}\n{code}{newline}{fence}"


def build_embedding_text(blocks: list[DocumentBlock], heading_path: list[str]) -> str:
    if not isinstance(heading_path, list) or not all(isinstance(x, str) for x in heading_path):
        raise TypeError("Expected a list of heading titles")
    parts = []
    for block in blocks:
        value = format_block(block)
        if value.strip():
            if block.heading_path != heading_path:
                raise ValueError("Mixed heading paths")
            parts.append(value)
    if not parts:
        raise ValueError("No body for this chunk")
    title = " > ".join(heading_path) or "none"
    return f"title: {title} | text: " + "\n\n".join(parts)


def group_blocks_by_section(blocks: list[DocumentBlock]) -> list[Section]:
    sections = []
    active = None
    for i, b in enumerate(blocks, 1):
        if b.block_type in BOUNDARIES:
            active = None
            continue
        if not b.content.strip():
            continue
        if active is None or active.path != b.heading_path:
            active = Section(path=b.heading_path, pieces=[])
            sections.append(active)
        active.pieces.append(Piece(number=i, block=b, stop=len(b.content)))
    return sections


def materialize(piece):
    return piece.block.model_copy(update={"content": piece.prefix + piece.text})


def render(pieces):
    return build_embedding_text([materialize(p) for p in pieces],
                                pieces[0].block.heading_path)


def planned_size(pieces):
    # Charge for titles, separators, reconstructed fences and repeated headers.
    blocks = [materialize(p) for p in pieces]
    extra = len(render(pieces)) - sum(len(b.content) for b in blocks)
    return sum(estimate_tokens(b) for b in blocks) + math.ceil(extra / 3)


def bundles(pieces):
    """Attach an introduction to its example and keep short warnings close."""
    groups = []
    for p in pieces:
        prev = groups[-1][-1] if groups else None
        intro = prev and prev.block.block_type == "paragraph" and prev.text.rstrip().endswith(":")
        warning = prev and prev.block.block_type == "code" and p.block.block_type == "paragraph" and (
            len(p.text) <= 400 and re.search(r"\b(warning|avoid|never|does not|note)\b", p.text, re.I))
        if (intro and p.block.block_type in ("list", "code")) or warning:
            groups[-1].append(p)
        else:
            groups.append([p])
    return groups


def split_oversized_block(piece: Piece, fits: Callable) -> list[Piece]:
    """Split within parsed content. Never discard the tail or guess source lines."""
    raw = piece.block.content
    kind = piece.block.block_type
    table = re.match(r'[^\n]*\|[^\n]*\n[ |:\t-]*-[ |:\t-]*(?:\n|$)', raw)
    header = table.group() if table and kind == "paragraph" and "|" in table.group().splitlines()[1] else ""
    if piece.begin:
        header = piece.prefix
    if header and not fits([piece.model_copy(update={"stop": len(header)})]):
        header = ""
    patterns = {
        "list": r"(?m)^(?= {0,3}(?:[-*+]|\d+[.)])\s)",
        "code": r"(?m)^(?=[^\s#])",
        "paragraph": r"(?<=[.!?])\s+",
    }
    primary = r"\n" if header else patterns.get(kind, r"\n\s*\n")
    result = []
    start = piece.begin
    while start < piece.stop:
        prefix = header if start >= len(header) else ""

        def fragment(end):
            return piece.model_copy(update={"begin": start, "stop": end, "prefix": prefix})

        if fits([fragment(piece.stop)]):
            result.append(fragment(piece.stop))
            break
        lo, hi = start, piece.stop
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if fits([fragment(mid)]):
                lo = mid
            else:
                hi = mid
        if lo == start:
            raise ValueError(f"No room for content under heading of block {piece.number}")
        cut = lo
        for pattern in (primary, r"\n", r"\s+"):
            choices = [m.end() for m in re.finditer(pattern, raw, re.M)
                       if start < m.end() <= lo and raw[start:m.end()].strip()
                       and raw[m.end():piece.stop].strip()
                       and (not header or m.end() > len(header))]
            if choices:
                cut = choices[-1]
                break
        if not raw[cut:piece.stop].strip():
            cut = len(raw[:cut].rstrip()) - 1
        if cut <= start or not raw[start:cut].strip():
            raise ValueError(f"Cannot safely split block {piece.number}")
        part = fragment(cut)
        if not fits([part]):
            raise ValueError(f"Recheck failed for block {piece.number}")
        result.append(part)
        start = part.stop
    return result


def create_chunk(doc, pieces, seq, tokens, method, boundary, model=MODEL):
    text = render(pieces)
    cites = [Citation(block=p.number, start_line=p.block.start_line,
                      end_line=p.block.end_line, begin=p.begin, stop=p.stop,
                      overlap=p.overlap, repeated_header=bool(p.prefix),
                      fragment=p.begin > 0 or p.stop < len(p.block.content)) for p in pieces]
    key = json.dumps([doc.dataset, doc.document_id, doc.content_hash, seq, model, text],
                     ensure_ascii=False).encode()
    return DocumentChunk(
        chunk_id=hashlib.sha256(key).hexdigest(), document_id=doc.document_id,
        dataset=doc.dataset, source_url=doc.source_url, source_path=doc.source_path,
        content_hash=doc.content_hash, sequence=seq, embedding_text=text,
        heading_path=pieces[0].block.heading_path, token_count=tokens,
        count_method=method, model_name=model, start_line=cites[0].start_line,
        end_line=cites[-1].end_line, citations=cites, boundary=boundary,
        block_types=list(dict.fromkeys(p.block.block_type for p in pieces)),
        languages=sorted({p.block.language for p in pieces if p.block.language}))


def chunk_document(document: ParsedDocument, *, target=512, ceiling=768,
                   counter=None, model_name=MODEL, overlap_limit=64,
                   test_counter=False, trace=None) -> list[DocumentChunk]:
    """Offline by default. Supply make_counter(...) for verified counts."""
    if not 0 < target <= ceiling <= 8192 or overlap_limit < 0:
        raise ValueError("Invalid chunk budgets")
    method = ("test" if test_counter else "gemini") if counter is not None else "estimate"
    output = []

    if model_name != MODEL:
        raise ValueError("Configure a separate policy for another model")

    def measure(parts):
        if counter is None:
            return planned_size(parts)
        text = render(parts)
        # Avoid sending huge unsplit tables or configurations for counting.
        if len(text.encode("utf-8")) > 8000:
            return ceiling + 1
        n = counter(text, model_name)
        if type(n) is not int or n <= 0:
            raise ValueError("Counter returned invalid size")
        return n

    def fits(parts):
        if not any(p.text.strip() for p in parts):
            return False
        return measure(parts) <= ceiling

    def emit(parts, reason):
        if (counter is not None and len(parts) == 1 and
                planned_size(parts) > ceiling):
            # Make cheap local cuts first. Recheck each full fragment remotely.
            local = split_oversized_block(
                parts[0], lambda ps: any(p.text.strip() for p in ps)
                and planned_size(ps) <= ceiling)
            for sub in local:
                emit([sub], "fragment")
            return
        n = measure(parts)
        if n <= ceiling:
            output.append(create_chunk(document, parts, len(output) + 1,
                                       n, method, reason, model_name))
        elif parts[0].overlap:
            emit(parts[1:], "removed overlap")
        elif len(parts) > 1:
            groups = bundles(parts)
            k = sum(map(len, groups[:len(groups)//2])) if len(groups) > 1 else len(parts)//2
            emit(parts[:k], "verified split")
            emit(parts[k:], reason)
        else:
            for sub in split_oversized_block(parts[0], fits):
                count = measure([sub])
                if count > ceiling:
                    raise ValueError("Fragment exceeded ceiling")
                output.append(create_chunk(document, [sub], len(output) + 1,
                                           count, method, "fragment", model_name))

    with logfire.span("Chunk document", document_id=document.document_id,
                      count_method=method, target=target, ceiling=ceiling) as span:
        try:
            sections = group_blocks_by_section(document.blocks)
            for section in sections:
                pending = []
                for group in bundles(section.pieces):
                    candidate = pending + group
                    size = planned_size(candidate)
                    decision = "add"
                    if pending and size > target:
                        tail = pending[-1]
                        emit(pending, "target")
                        pending = []
                        decision = "start new chunk"
                        if (tail.block.block_type == "paragraph"
                                and not tail.text.lstrip().startswith(("{{", "<"))
                                and estimate_tokens(tail.block) <= overlap_limit
                                and re.match(r"(this|these|both|it|they|the two)(?=\s)",
                                             group[0].text, re.I)
                                and planned_size([tail] + group) <= target):
                            pending = [tail.model_copy(update={"overlap": True})]
                            decision = "repeat context"
                    pending.extend(group)
                    if trace is not None:
                        trace.append(dict(incoming=[p.number for p in group],
                                          candidate=size, action=decision,
                                          kept=[p.number for p in pending],
                                          planned=planned_size(pending)))
                if pending:
                    emit(pending, "section end")
            if not output:
                raise ValueError("Document contains no usable body")
            span.set_attribute("sections", len(sections))
            span.set_attribute("chunks", len(output))
            span.set_attribute("largest_count", max(c.token_count for c in output))
            return output
        except Exception as exc:
            span.set_attribute("error_type", type(exc).__name__)
            span.set_attribute("chunks_before_failure", len(output))
            raise
