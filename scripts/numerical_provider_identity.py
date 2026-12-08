"""Portable source identity for the published numerical provider used by a study."""
from __future__ import annotations

import hashlib
import importlib.abc
import importlib.machinery
import importlib.util
import json
from importlib.metadata import distribution, version
import os
from pathlib import Path, PurePosixPath
import platform
import sys


def combination_fingerprint(payload):
    """Retain the study's sorted-key JSON serializer, including its default whitespace."""
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode('utf-8')).hexdigest()


def numerical_dependency_versions():
    return {name: version(name) for name in ('numpy', 'scipy', 'statsforecast', 'numba', 'forecastscope')}


def numerical_runtime_profile(workers):
    return {'python': platform.python_version(), 'implementation': platform.python_implementation(),
            'system': platform.system(), 'machine': platform.machine(), 'workers': workers,
            'device': 'cpu', 'thread_limits': {name: os.environ.get(name, '1') for name in (
                'NUMBA_NUM_THREADS', 'OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS')}}


class _SourceOnlyProviderLoader(importlib.machinery.SourceFileLoader):
    """Compile the bound source bytes; a timestamp-valid stale pyc is insufficient."""

    def __init__(self, fullname, path, expected):
        super().__init__(fullname, str(path))
        self.expected = expected

    def get_code(self, fullname):
        source_path = self.get_filename(fullname)
        source = self.get_data(source_path)
        if hashlib.sha256(source).hexdigest() != self.expected:
            raise ImportError('Numerical provider source changed before import: ' + fullname)
        return self.source_to_code(source, source_path)


class _SourceOnlyProviderFinder(importlib.abc.MetaPathFinder):
    def __init__(self, identity, locations):
        self.hashes = identity['files_sha256']
        self.paths = {name: path for path, name in locations.items()}

    def find_spec(self, fullname, path=None, target=None):
        if fullname != 'forecastscope' and not fullname.startswith('forecastscope.'):
            return None
        base = fullname.replace('.', '/')
        for name, package in ((base + '/__init__.py', True), (base + '.py', False)):
            if name in self.paths:
                source = self.paths[name]
                loader = _SourceOnlyProviderLoader(fullname, source, self.hashes[name])
                return importlib.util.spec_from_file_location(
                    fullname, source, loader=loader,
                    submodule_search_locations=[str(source.parent)] if package else None)
        raise ImportError('Numerical provider module has no bound Python source: ' + fullname)


def require_external_path(path, root, role):
    """Staging and raw inputs cannot resolve into a checkout, including via links."""
    resolved = Path(path).resolve()
    if resolved == Path(root).resolve() or resolved.is_relative_to(Path(root).resolve()):
        raise ValueError(role + ' must be outside the product repository')
    for parent in (resolved, *resolved.parents):
        if (parent / '.git').exists():
            raise ValueError(role + ' must be outside a repository checkout')
    return resolved


def _snapshot():
    """Read the installed source inventory without importing its executable code."""
    installed = distribution('forecastscope')
    if not installed.files:
        raise ValueError('Numerical provider has no installed file inventory')
    package_root = Path(installed.locate_file('forecastscope')).resolve(strict=True)
    hashes, locations = {}, {}
    for entry in installed.files:
        name = str(entry).replace('\\', '/')
        if not name.startswith('forecastscope/'):
            continue
        relative = PurePosixPath(name)
        if relative.is_absolute() or '..' in relative.parts or relative.as_posix() != name:
            raise ValueError('Unsafe numerical provider file')
        if '__pycache__' in relative.parts or relative.suffix in {'.pyc', '.pyo'}:
            continue
        if name in hashes:
            raise ValueError('Duplicate numerical provider file')
        path = Path(installed.locate_file(entry)).resolve(strict=True)
        if not path.is_relative_to(package_root) or not path.is_file():
            raise ValueError('Numerical provider file escapes its package')
        before = path.stat()
        content = path.read_bytes()
        after = path.stat()
        if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            raise ValueError('Numerical provider changed during hashing')
        hashes[name] = hashlib.sha256(content).hexdigest()
        locations[path] = name
    initializer = 'forecastscope/__init__.py'
    if initializer not in hashes:
        raise ValueError('Numerical provider initializer is absent from its inventory')
    return ({'distribution': 'forecastscope', 'version': installed.version,
             'files_sha256': dict(sorted(hashes.items()))}, locations)


def capture_cold_provider():
    """Bind a cold CLI/spawn process to source-only provider imports."""
    if any(name == 'forecastscope' or name.startswith('forecastscope.') for name in sys.modules):
        raise ValueError('Cold numerical-provider capture refuses preloaded provider modules')
    identity, locations = _snapshot()
    sys.meta_path.insert(0, _SourceOnlyProviderFinder(identity, locations))
    return identity


def numerical_provider_identity():
    """Hash package payloads and check the locations of imported provider modules."""
    identity, locations = _snapshot()
    package = sys.modules.get('forecastscope')
    if (not getattr(package, '__file__', None)
            or locations.get(Path(package.__file__).resolve()) != 'forecastscope/__init__.py'):
        raise ValueError('Imported numerical provider differs from its distribution')
    for name, module in tuple(sys.modules.items()):
        if name == 'forecastscope' or name.startswith('forecastscope.'):
            source = getattr(module, '__file__', None)
            if source:
                actual = locations.get(Path(source).resolve())
                expected = name.replace('.', '/')
                if actual not in {expected + '.py', expected + '/__init__.py'}:
                    raise ValueError('Imported numerical provider module is unlisted or shadowed: ' + name)
    return identity


def verify_numerical_provider(expected):
    """Worker initializer: refuse a changed environment before any cache lookup."""
    if numerical_provider_identity() != expected:
        raise ValueError('Numerical provider differs from the study cache binding')
