"""Read bounded excerpts at stable positions in a managed Word document."""
from io import BytesIO
from itertools import islice
from xml.etree import ElementTree
from zipfile import ZipFile

from .office_inputs import validate_office

WORD = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
MATH = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
BODY_MARKERS = {WORD + name for name in ('bookmarkStart', 'bookmarkEnd', 'proofErr', 'permStart', 'permEnd')}
NON_TEXT = {WORD + name for name in ('drawing', 'pict', 'object', 'sdt', 'fldSimple', 'sym')} | {
    MATH + 'oMath', MATH + 'oMathPara',
}


def excerpt_characters(paragraphs):
    for index, paragraph in enumerate(paragraphs):
        if index:
            yield ' '
        for child in paragraph:
            if child.tag not in {WORD + 'r', WORD + 'hyperlink'}:
                continue
            runs = (child,) if child.tag == WORD + 'r' else child.iterfind(WORD + 'r')
            for run in runs:
                for part in run:
                    if part.tag == WORD + 't':
                        yield from part.text or ''
                    elif part.tag in {WORD + 'tab', WORD + 'br', WORD + 'cr'}:
                        yield ' '


def table_paragraphs(table):
    for cell in table.iterfind(f'{WORD}tr/{WORD}tc'):
        for block in cell:
            if block.tag == WORD + 'p':
                yield block
            elif block.tag == WORD + 'tbl':
                yield from table_paragraphs(block)


def outline(data, first_position):
    if type(first_position) is not int or not 1 <= first_position <= 200000:
        raise ValueError('正文起点超限')
    with ZipFile(BytesIO(data)) as archive:
        members = archive.infolist()
        if len(members) > 2000 or sum(m.file_size for m in members) > 64 * 1024 * 1024:
            raise ValueError('Word 解压大小或文件数超限')
        validate_office(data, '.docx')
        document = ElementTree.fromstring(archive.read('word/document.xml'))
    bodies = document.findall(WORD + 'body')
    if document.tag != WORD + 'document' or len(bodies) != 1:
        raise ValueError('Word 正文结构无效')
    blocks = [block for block in bodies[0] if block.tag not in BODY_MARKERS]
    if blocks and blocks[-1].tag == WORD + 'sectPr':
        blocks.pop()
    if any(block.tag not in {WORD + 'p', WORD + 'tbl'} for block in blocks):
        return {'available': False, 'reason': 'unsupported_body_structure'}
    if first_position > max(1, len(blocks)):
        return {'available': False, 'reason': 'position_out_of_range', 'total_positions': len(blocks)}
    positions = []
    for index, block in enumerate(blocks[first_position - 1:first_position + 49], first_position):
        is_table = block.tag == WORD + 'tbl'
        paragraphs = table_paragraphs(block) if is_table else (block,)
        # Field instructions and deleted revisions stay out of ordinary excerpts.
        excerpt = ''.join(islice(excerpt_characters(paragraphs), 120))
        item = {'position': index, 'kind': 'table' if is_table else 'paragraph', 'excerpt': excerpt}
        if not excerpt.strip() and any(part.tag in NON_TEXT for part in block.iter()):
            item['excerpt_unavailable'] = True
        positions.append(item)
    following = first_position + len(positions)
    return {'available': True, 'total_positions': len(blocks), 'positions': positions,
            'next_position': following if following <= len(blocks) else None}
