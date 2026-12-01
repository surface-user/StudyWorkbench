import hashlib

import pytest
from study_workbench import document_files
from study_workbench.db import Resource, write_transaction
from study_workbench.document_view_worker import PDF_COLUMN_SOURCE_LIMIT, render
from test_document_files import add
from test_explorer import PREFIX, client, snapshot


def sample(operations, *, rotation=0, crop=(0, 0, 400, 400)):
    bounds = ' '.join(map(str, crop))
    body = '\n'.join(operations).encode('ascii')
    objects = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        (f'<< /Type /Page /Parent 2 0 R /MediaBox [-100 -100 400 400] /CropBox [{bounds}] /Rotate {rotation}'
         ' /Resources << /Font << /F1 4 0 R >> /XObject << /Im 6 0 R >> >> /Contents 5 0 R >>').encode(),
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
        f'<< /Length {len(body)} >>\nstream\n'.encode() + body + b'\nendstream',
        (b'<< /Type /XObject /Subtype /Image /Width 1 /Height 1 /ColorSpace /DeviceGray'
         b' /BitsPerComponent 8 /Length 1 >>\nstream\n\x80\nendstream'),
    ]
    result = bytearray(b'%PDF-1.4\n')
    offsets = []
    for number, obj in enumerate(objects, 1):
        offsets.append(len(result))
        result.extend(f'{number} 0 obj\n'.encode() + obj + b'\nendobj\n')
    start = len(result)
    result.extend(b'xref\n0 7\n0000000000 65535 f \n')
    for offset in offsets:
        result.extend(f'{offset:010d} 00000 n \n'.encode())
    result.extend(f'trailer\n<< /Size 7 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF'.encode())
    return bytes(result)


def line(x, y, text):
    return f'BT /F1 12 Tf {x} {y} Td ({text}) Tj ET'


COLUMNS = [line(250, 270, 'Right 2'), line(60, 320, 'Repeated'),
           line(250, 320, 'Right 1'), line(60, 270, 'Repeated')]


@pytest.mark.parametrize('crop', [(40, 50, 360, 360), (-30, -40, 370, 380)])
def test_repeated_lines_keep_geometric_order_and_use_the_visible_crop_box(crop):
    operations = [*COLUMNS, '70 180 25 30 re f', '95 390 240 4 re f', line(340, 390, 'Outside the crop')]
    value = render(sample(operations, crop=crop), 'pdf-columns')
    assert value['available'] and value['page'] == value['page_count'] == 1
    left, right = value['columns']
    assert left['text'] == 'Repeated\nRepeated'
    assert right['text'] == 'Right 1\nRight 2'
    x0, y0, x1, y1 = crop
    width, height = x1 - x0, y1 - y0
    assert left['box'][0] == pytest.approx((60 - x0) / width, abs=.008)
    assert right['box'][0] == pytest.approx((250 - x0) / width, abs=.008)
    for column in (left, right):
        assert column['box'][1] == pytest.approx((y1 - 328) / height, abs=.008)
        assert (y1 - 270) / height <= column['box'][3] <= (y1 - 266) / height
    assert 0 < left['box'][0] < left['box'][2] < .5 < right['box'][0] < right['box'][2] < 1


@pytest.mark.parametrize(('operations', 'rotation', 'reason'), [
    (COLUMNS, 90, 'rotated_page'),
    ([*COLUMNS, line(170, 370, 'Spanning text between the columns')], 0, 'cross_column_text'),
    ([*COLUMNS, '100 175 220 50 re f'], 0, 'cross_column_graphic'),
    ([*COLUMNS, 'q 120 0 0 40 140 180 cm /Im Do Q'], 0, 'cross_column_graphic'),
    ([line(20, 300, 'Left'), line(60, 300, 'same line'), line(220, 300, 'Right')], 0, 'overlapping_lines'),
    ([line(20, 300, 'Left only')], 0, 'empty_column'),
    ([], 0, 'empty_column'),
])
def test_ambiguous_pages_return_no_partial_columns(operations, rotation, reason):
    value = render(sample(operations, rotation=rotation), 'pdf-columns')
    assert value == dict(page=1, page_count=1, available=False, reason=reason)


def test_preview_binds_one_active_managed_pdf_and_keeps_library_unchanged(tmp_path):
    raw = sample(COLUMNS, crop=(40, 50, 360, 360))
    digest = hashlib.sha256(raw).hexdigest()
    with client(tmp_path) as c:
        node, resource, original = add(c, tmp_path, 'columns.pdf', raw)
        body = dict(page=1, expected_sha256=digest)
        url = f'{PREFIX}/nodes/{node}/document-columns'
        before = snapshot(tmp_path / 'study.db')
        response = c.post(url, json=body)
        assert response.status_code == 200, response.text
        value = response.json()
        assert value['available'] and value['page'] == value['page_count'] == 1
        assert value['renderer_version'] == 'pdfium-columns-v1'
        assert value['resource_id'] == resource and value['source_sha256'] == digest
        assert [col['text'] for col in value['columns']] == ['Repeated\nRepeated', 'Right 1\nRight 2']
        assert c.post(url.replace('/default/', '/absent/'), json=body).status_code == 404
        assert c.post(url, json={**body, 'page': '1'}).status_code == 422
        assert c.post(url, json={**body, 'page': 2}).status_code == 422
        assert c.post(url, json={**body, 'expected_sha256': '0' * 64}).status_code == 409
        assert original.read_bytes() == raw and snapshot(tmp_path / 'study.db') == before
        original.write_bytes(raw + b'external edit')
        assert c.post(url, json=body).status_code == 409
        assert c.delete(f'{PREFIX}/nodes/{node}').status_code == 200
        assert c.post(url, json=body).status_code == 404


@pytest.mark.parametrize(('fault', 'status'), [('foreign_path', 409), ('root_path', 409), ('oversize', 413)])
def test_source_scope_and_budget_are_checked_before_read(tmp_path, monkeypatch, fault, status):
    raw = sample(COLUMNS)
    with client(tmp_path) as c:
        node, resource, original = add(c, tmp_path, 'columns.pdf', raw)
        with write_transaction(c.app.state.engine) as session:
            row = session.get(Resource, resource)
            if fault == 'oversize':
                row.size = PDF_COLUMN_SOURCE_LIMIT + 1
            elif fault == 'foreign_path':
                row.relative_path = 'workspaces/foreign/originals/source.pdf'
            else:
                row.relative_path = 'source.pdf'
        monkeypatch.setattr(document_files, 'read_resource', lambda *_: pytest.fail('Invalid source reached read'))
        url = f'{PREFIX}/nodes/{node}/document-columns'
        assert c.post(url, json=dict(page=1, expected_sha256=hashlib.sha256(raw).hexdigest())).status_code == status
        assert original.read_bytes() == raw
