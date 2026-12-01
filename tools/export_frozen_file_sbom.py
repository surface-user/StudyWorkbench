"""Export a file-level CycloneDX manifest for one frozen backend payload."""

import argparse
import json
import re
from pathlib import Path

from frozen_python_members import MAX_REPORT_BYTES, bounded_file
from frozen_sbom import inventory
from source_sbom import no_links, sha256
from source_vulnerabilities import unique_object


def export(payload, coverage_file, origins_dir, output):
    no_links(output.absolute().parent)
    no_links(payload.absolute())
    if output.resolve().is_relative_to(payload.resolve()):
        raise ValueError('Keep the SBOM outside the payload')

    coverage_raw = bounded_file(coverage_file.absolute(), MAX_REPORT_BYTES)
    origins_raw = bounded_file((origins_dir / 'origins.json').absolute(), MAX_REPORT_BYTES)
    bom_raw = bounded_file((origins_dir / 'python-origins.cdx.json').absolute(), MAX_REPORT_BYTES)
    coverage = json.loads(coverage_raw, object_pairs_hook=unique_object)
    origins = json.loads(origins_raw, object_pairs_hook=unique_object)
    files = inventory(payload)
    fingerprint = sha256(json.dumps(files, sort_keys=True).encode())
    head = origins['source_head_assertion']
    if (files != coverage['physical_files'] or fingerprint != coverage['input_fingerprint']
            or fingerprint != origins['payload_fingerprint'] or sha256(coverage_raw) != origins['coverage_sha256']
            or sha256(bom_raw) != origins['bom_sha256'] or head != coverage['source_head_assertion']):
        raise ValueError('Package mapping, file coverage and payload must refer to the same build')
    if not isinstance(head, str) or not re.fullmatch('[0-9a-f]{40}', head):
        raise ValueError('Malformed source commit')

    application_ref = 'application-source:' + head
    libraries = {}
    for item in json.loads(bom_raw, object_pairs_hook=unique_object)['components']:
        if item['bom-ref'] == application_ref and item['type'] == 'application':
            continue
        name, version, purl = item['name'], item['version'], item['purl']
        if not all(isinstance(value, str) for value in (name, version, purl)):
            raise ValueError('Unexpected package identity in origin evidence')
        identity = f'{name}@{version}'
        if (item['type'] != 'library' or purl != item['bom-ref']
                or purl not in {'pkg:pypi/' + identity, 'pkg:nuget/' + identity}
                or not re.fullmatch(r'pkg:(pypi|nuget)/[a-z0-9.-]+@[a-zA-Z0-9.+-]+', purl)):
            raise ValueError('Unexpected package identity in origin evidence')
        if purl in libraries:
            raise ValueError('Duplicate component reference')
        libraries[purl] = {'type': 'library', 'bom-ref': purl, 'purl': purl, 'name': name, 'version': version}

    components = [libraries[purl] for purl in sorted(libraries)]
    for name, record in sorted(files.items()):
        components.append({'type': 'file', 'name': name, 'bom-ref': 'file:' + name,
                           'hashes': [{'alg': 'SHA-256', 'content': record['sha256']}]})
    app = {'type': 'application', 'name': 'StudyWorkbench-backend', 'version': head, 'bom-ref': application_ref}
    result = {'bomFormat': 'CycloneDX', 'specVersion': '1.6', 'version': 1,
              'metadata': {'component': app, 'properties': [
                  {'name': 'studyworkbench:payload-fingerprint-sha256', 'value': fingerprint},
                  {'name': 'studyworkbench:scope', 'value': 'frozen backend files and matched package identities'},
                  {'name': 'studyworkbench:source-head-authenticated', 'value': 'false'}]},
              'components': components, 'compositions': [{'aggregate': 'incomplete', 'assemblies': [application_ref]}]}
    if inventory(payload) != files:
        raise ValueError('Payload changed during export')
    raw = (json.dumps(result, separators=(',', ':'), ensure_ascii=True) + '\n').encode()
    with output.open('xb') as stream:
        stream.write(raw)
    return {'files': len(files), 'libraries': len(libraries), 'bytes': len(raw), 'sha256': sha256(raw)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('payload', 'coverage', 'origins', 'output'):
        parser.add_argument('--' + flag, type=Path, required=True)
    args = parser.parse_args()
    try:
        result = export(args.payload, args.coverage, args.origins, args.output)
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        parser.exit(1, f'File inventory export rejected: {exc}\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
