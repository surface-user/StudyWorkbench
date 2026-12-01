import importlib
import json
from pathlib import Path

import pytest


def test_export_matches_one_payload_and_keeps_distinct_file_paths(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / 'tools'))
    tool = importlib.import_module('export_frozen_file_sbom')
    payload = tmp_path / 'stage'
    payload.mkdir()
    (payload / 'one.dll').write_bytes(b'generated sample')
    (payload / 'two.dll').write_bytes(b'generated sample')
    files = tool.inventory(payload)
    fingerprint = tool.sha256(json.dumps(files, sort_keys=True).encode())
    head = 'a' * 40
    coverage = dict(physical_files=files, input_fingerprint=fingerprint, source_head_assertion=head)
    coverage_path = tmp_path / 'coverage.json'
    coverage_path.write_text(json.dumps(coverage))
    purl = 'pkg:pypi/example@1.0'
    application = {'type': 'application', 'bom-ref': 'application-source:' + head}
    library = {'type': 'library', 'name': 'example', 'version': '1.0', 'purl': purl, 'bom-ref': purl}
    bom_file = tmp_path / 'python-origins.cdx.json'
    bom_file.write_text(json.dumps({'components': [application, library]}))
    origins_file = tmp_path / 'origins.json'
    origins = dict(coverage_sha256=tool.sha256(coverage_path.read_bytes()), payload_fingerprint=fingerprint,
                   bom_sha256=tool.sha256(bom_file.read_bytes()), source_head_assertion=head)
    origins_file.write_text(json.dumps(origins))
    output = tmp_path / 'backend.cdx.json'
    assert tool.export(payload, coverage_path, tmp_path, output)['files'] == 2
    result = json.loads(output.read_bytes())
    assert [c['name'] for c in result['components']] == ['example', 'one.dll', 'two.dll']
    assert result['components'][1]['hashes'] == result['components'][2]['hashes']
    assert result['compositions'][0]['aggregate'] == 'incomplete'
    duplicate = tmp_path / 'repeat.cdx.json'
    tool.export(payload, coverage_path, tmp_path, duplicate)
    assert duplicate.read_bytes() == output.read_bytes()
    with pytest.raises(FileExistsError):
        tool.export(payload, coverage_path, tmp_path, output)
    with pytest.raises(ValueError, match='outside'):
        tool.export(payload, coverage_path, tmp_path, payload / 'out')
    bad_output = tmp_path / 'new'
    bom_file.write_text(json.dumps({'components': [application, library, library]}))
    with pytest.raises(ValueError, match='same build'):
        tool.export(payload, coverage_path, tmp_path, bad_output)
    origins['bom_sha256'] = tool.sha256(bom_file.read_bytes())
    origins_file.write_text(json.dumps(origins))
    with pytest.raises(ValueError, match='Duplicate component'):
        tool.export(payload, coverage_path, tmp_path, bad_output)
    bom_file.write_text(json.dumps({'components': [application, dict(library, version=1.0)]}))
    origins['bom_sha256'] = tool.sha256(bom_file.read_bytes())
    origins_file.write_text(json.dumps(origins))
    with pytest.raises(ValueError, match='Unexpected package identity'):
        tool.export(payload, coverage_path, tmp_path, bad_output)
    (payload / 'two.dll').write_bytes(b'changed')
    with pytest.raises(ValueError, match='same build'):
        tool.export(payload, coverage_path, tmp_path, bad_output)
    assert not bad_output.exists()
