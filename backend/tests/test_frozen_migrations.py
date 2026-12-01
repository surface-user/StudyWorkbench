from pathlib import Path

import pytest


@pytest.mark.parametrize('change', ['clean', 'cache', 'missing', 'modified'])
def test_frozen_migrations_match_source(tmp_path, monkeypatch, change):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / 'tools'))
    from check_frozen_sources import check_migrations

    source, staged = tmp_path / 'source', tmp_path / 'staged'
    for root in (source, staged):
        (root / 'versions').mkdir(parents=True)
        (root / 'env.py').write_bytes(b'# environment')
        (root / 'versions/0017_next.py').write_bytes(b'# migration')
    (source / '__pycache__').mkdir()
    (source / '__pycache__/env.pyc').write_bytes(b'build-only')
    if change == 'clean':
        check_migrations(source, staged)
        return
    if change == 'cache':
        (staged / '__pycache__').mkdir()
        (staged / '__pycache__/env.pyc').write_bytes(b'build-only')
    elif change == 'missing':
        (staged / 'env.py').unlink()
    else:
        (staged / 'versions/0017_next.py').write_bytes(b'changed')
    with pytest.raises(ValueError, match='migration files'):
        check_migrations(source, staged)
