"""Create ID-replaced data copies, keeping the reversible key outside the output."""
from __future__ import annotations
import argparse
import csv
import hashlib
import gzip
import tarfile
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from .common import ROOT, ReproductionError, sha256, write_json

ID_COLUMNS = {'id', 'participant_id', 'subject', 'subject_id', 'pid', 'prolific_pid', 'prolific_id', 'worker_id', 'workerid'}
REFERENCE_COLUMNS = {'file_name', 'filename', 'source_session', 'source_file', 'source_event_key', 'participant', 'subject_name'}
MISSING = {'', 'NA', 'NaN', 'nan', 'null', 'None', '<NA>', 'undefined'}
JSON_ID = re.compile(r'("(?:' + '|'.join(sorted(ID_COLUMNS)) + r')"\s*:\s*)("(?:\\.|[^"\\])*")', re.I)
HEX_ID = re.compile(r'(?<![0-9a-fA-F])[0-9a-fA-F]{24}(?![0-9a-fA-F])')
csv.field_size_limit(2**31-1)


def private_write(path, value):
    path = Path(path)
    created = not path.parent.exists()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if created or path.parent == ROOT / '.private':os.chmod(path.parent, 0o700)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def inventory(source):
    identifiers, groups, files = set(), {}, sorted(source.rglob('*.csv'))
    if not files:
        raise ReproductionError('No CSV inputs found')
    for path in files:
        identifiers.update(HEX_ID.findall(path.relative_to(source).as_posix()))
        file_ids = set()
        with path.open(newline='', encoding='utf-8-sig') as stream:
            reader = csv.reader(stream)
            header = next(reader)
            columns = [i for i, name in enumerate(header) if name.lower() in ID_COLUMNS]
            for row in reader:
                for index in columns:
                    if index < len(row) and row[index] not in MISSING:
                        if row[index] != row[index].strip():
                            raise ReproductionError('Identifier whitespace requires explicit normalization; source left unchanged')
                        file_ids.add(row[index])
                # Catch account/session identifiers embedded in survey JSON or paths.
                if path.relative_to(source).parts[0] != 'simulations':
                    for index, value in enumerate(row):
                        if index not in columns and len(value) >= 24:
                            identifiers.update(HEX_ID.findall(value))
        identifiers.update(file_ids)
        for value in file_ids:identifiers.update(HEX_ID.findall(value))
        if file_ids:
            groups[path.relative_to(source).as_posix()] = sorted(file_ids)
    return files, sorted(identifiers), groups


def token_pattern(mapping):
    if not mapping:
        return re.compile(r'(?!)')
    return re.compile(r'(?<![A-Za-z0-9])(?:' + '|'.join(re.escape(x) for x in sorted(mapping, key=len, reverse=True)) + r')(?![A-Za-z0-9])')


def transform(value, column, mapping, pattern):
    if column.lower() in ID_COLUMNS:
        if value in MISSING:
            return value
        if value not in mapping:
            raise ReproductionError('Unmapped identifier; refusing a partial replacement')
        return mapping[value]
    if column.lower() in REFERENCE_COLUMNS:
        value=pattern.sub(lambda m: mapping[m[0]], value)
        return HEX_ID.sub(lambda m: mapping.get(m[0],m[0]),value)
    # Replace JSON identifier values without parsing/reserializing numeric JSON.
    def embedded(match):
        identifier=json.loads(match[2])
        return match[1]+json.dumps(mapping[identifier]) if identifier in mapping else match[0]
    value=JSON_ID.sub(embedded,value)
    # Other short labels never modify condition names, responses or numbers.
    return HEX_ID.sub(lambda m: mapping.get(m[0], m[0]), value)


def filename(relative, mapping, pattern):
    value=pattern.sub(lambda m: mapping[m[0]], relative.as_posix())
    value=HEX_ID.sub(lambda m: mapping.get(m[0],m[0]),value)
    if HEX_ID.search(value):raise ReproductionError('Unreplaced identifier in filename')
    return Path(value)


def verify_pair(original, output, mapping, pattern):
    rows = 0
    with original.open(newline='', encoding='utf-8-sig') as a, output.open(newline='', encoding='utf-8-sig') as b:
        left, right = csv.reader(a), csv.reader(b)
        header = next(left)
        if next(right) != header:
            raise ReproductionError('CSV schema changed')
        from itertools import zip_longest
        for old, new in zip_longest(left, right):
            if old is None or new is None or len(old) != len(header) or len(new) != len(header):
                raise ReproductionError('CSV shape/row count changed')
            expected = [transform(v, key, mapping, pattern) for key, v in zip(header, old)]
            if new != expected:
                raise ReproductionError('Data values or row order changed beyond ID replacement')
            for old_value, new_value, key in zip(old, new, header):
                if key.lower() not in ID_COLUMNS:
                    try:
                        float(old_value)
                    except ValueError:
                        pass
                    else:
                        if old_value != new_value:
                            raise ReproductionError('A numeric scientific value would change; source left unchanged')
            rows += 1
    return rows


def r_order_check(mapping_path, groups=None):
    script = '''library(jsonlite)
x<-fromJSON(commandArgs(trailingOnly=TRUE)[1],simplifyVector=FALSE)
m<-unlist(x$identifiers)
ok<-vapply(x$id_groups,function(v){v<-unlist(v);identical(unname(m[sort(v)]),sort(unname(m[v])))},logical(1))
if(!all(ok))quit(status=2)
'''
    payload=json.loads(Path(mapping_path).read_text())
    if groups is not None:payload['id_groups']=groups
    with tempfile.TemporaryDirectory(prefix='.id-order-',dir=Path(mapping_path).parent) as folder:
        current=Path(folder)/'input.json'
        private_write(current,payload)
        result = subprocess.run(['Rscript', '--vanilla', '-e', script, str(current)], capture_output=True, text=True)
    if result.returncode:
        raise ReproductionError('R participant ordering was not preserved; data copies cannot be released')


def pseudonymize(source, output, mapping_path, check_r=True):
    source, output, mapping_path = (Path(p).resolve() for p in (source, output, mapping_path))
    if output.exists() or output.is_relative_to(source) or source.is_relative_to(output):
        raise ReproductionError('Use a new output directory outside the source data tree')
    if mapping_path.is_relative_to(output) or mapping_path.is_relative_to(source):
        raise ReproductionError('The private key must be outside both source data and output directories')
    if mapping_path.is_relative_to(ROOT):
        if not mapping_path.is_relative_to(ROOT / '.private'):
            raise ReproductionError('Repository-local keys must stay under .private/, outside exportable source directories')
        ignored = subprocess.run(['git', 'check-ignore', '--quiet', str(mapping_path)], cwd=ROOT).returncode == 0
        if not ignored:
            raise ReproductionError('The private mapping must be excluded from Git before writing it')
    files, ids, groups = inventory(source)
    if any(re.fullmatch(r'P\d{6}', value) for value in ids):
        raise ReproductionError('Input appears already relabeled; refusing to mix ID namespaces')
    # Human IDs define people. Simulation run IDs may add model/settings to
    # those IDs; retain that structure rather than treating each run as a person.
    human_groups = [set(v) for name, v in groups.items() if name.startswith(('human/', 'srn/'))]
    base_ids = set().union(*human_groups) if human_groups else set(ids)
    base_ids.update(value for value in ids if HEX_ID.fullmatch(value))
    base_mapping = {value: f'P{i:06d}' for i, value in enumerate(sorted(base_ids), 1)}
    base_pattern = token_pattern(base_mapping)
    mapping = dict(base_mapping)
    for value in ids:
        if value not in mapping:
            changed = base_pattern.sub(lambda m: base_mapping[m[0]], value)
            changed = HEX_ID.sub(lambda m: base_mapping.get(m[0],m[0]),changed)
            mapping[value] = changed
    for values in groups.values():
        labels = [mapping[value] for value in sorted(values)]
        if labels != sorted(labels):
            raise ReproductionError('Python participant sorting would change; no dataset written')
    if len(set(mapping.values())) != len(mapping):
        raise ReproductionError('Identifier collision after replacement')
    if mapping_path.exists():
        os.chmod(mapping_path, 0o600)
        key = json.loads(mapping_path.read_text())
        if key.get('schema_version') != 2 or key['identifiers'] != mapping:
            raise ReproductionError('Source IDs or mapping algorithm differ from the private key; use a separate mapping version')
    else:
        private_write(mapping_path, {'schema_version': 2, 'base_identifiers': base_mapping,
                                   'identifiers': mapping, 'id_groups': groups})
    pattern = token_pattern(mapping)
    planned = [(p, filename(p.relative_to(source), mapping, pattern)) for p in files]
    names = [str(relative) for _, relative in planned]
    if len(set(names)) != len(names):
        raise ReproductionError('Filename collision after identifier replacement')
    # File import order can influence aggregation, so preserve it too.
    by_parent = {}
    for original, relative in planned:
        by_parent.setdefault(original.parent, []).append(relative.as_posix())
    if any(values != sorted(values) for values in by_parent.values()):
        raise ReproductionError('Filename sorting would change; refusing to alter import order')
    if check_r:
        r_order_check(mapping_path, groups)
    residual = re.compile('|'.join(re.escape(x) for x in sorted(base_mapping,key=len,reverse=True)))
    output.mkdir(parents=True)
    pattern_file=None
    try:
        rg=shutil.which('rg')
        if rg:
            fd,name=tempfile.mkstemp(prefix='.id-scan-',dir=mapping_path.parent)
            pattern_file=Path(name)
            with os.fdopen(fd,'w') as stream:stream.write('\n'.join(base_mapping)+'\n')
        checks = []
        for original, relative in planned:
            target = output / 'data' / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with original.open(newline='', encoding='utf-8-sig') as a, target.open('w', newline='', encoding='utf-8') as b:
                reader, writer = csv.reader(a), csv.writer(b)
                header = next(reader)
                writer.writerow(header)
                for row in reader:
                    if len(row) != len(header):
                        raise ReproductionError('Malformed source CSV; refusing to silently repair it')
                    writer.writerow([transform(v, key, mapping, pattern) for key, v in zip(header, row)])
            rows = verify_pair(original, target, mapping, pattern)
            # Scan every resulting field, not only ID columns.
            if rg:
                result=subprocess.run([rg,'--quiet','--fixed-strings','--file',str(pattern_file),'--',str(target)],capture_output=True)
                if result.returncode!=1:raise ReproductionError('Residual identifier detected or ID scan failed')
            with target.open() as stream:
                for line in stream:
                    if HEX_ID.search(line) or (not rg and residual.search(line)):
                        raise ReproductionError('Unreplaced long identifier in output')
            checks.append({'path': 'data/' + relative.as_posix(), 'rows': rows, 'sha256': sha256(target)})
        write_json(output / 'ID_REPLACEMENT_CHECKS.json', {
            'files': checks, 'mapped_identifiers': len(mapping), 'base_identifiers': len(base_mapping), 'row_order_preserved': True,
            'numeric_fields_unchanged': True, 'participant_sort_order_preserved': True,
            'filename_sort_order_preserved': True, 'R_sort_order_checked': check_r,
            'scope': 'Identifier replacement only; other metadata and free-text fields are not removed.',
            'base_identifier_residual_scan_passed': True,
            'source_data_modified': False, 'private_mapping_included': False})
        write_data_manifest(output)
        return {'files': len(checks), 'mapped_identifiers': len(mapping), 'output': str(output)}
    except Exception:
        # No partial dataset may be mistaken for a validated export.
        shutil.rmtree(output)
        raise
    finally:
        if pattern_file is not None:pattern_file.unlink(missing_ok=True)


def write_data_manifest(output):
    """Checksums for installing these copies; never change the source manifest."""
    output=Path(output)
    spec=json.loads((ROOT/'config/data_archives.json').read_text())
    groups=[];included=set()
    for group in spec['datasets']:
        paths=sorted({str(p.relative_to(output)) for glob in group['patterns'] for p in output.glob(glob) if p.is_file()})
        if not paths:continue
        h=hashlib.sha256()
        for name in paths:h.update(name.encode());h.update(sha256(output/name).encode())
        groups.append({'id':group['id'] if group['id'].endswith('-pseudonymized-v1') else group['id']+'-pseudonymized-v1','patterns':group['patterns'],
                       'files':len(paths),'tree_sha256':h.hexdigest()})
        included.update(paths)
    all_paths={str(p.relative_to(output)) for p in (output/'data').rglob('*.csv')}
    if all_paths!=included:
        # Standalone datasets need not use the manuscript directory structure.
        paths=sorted(all_paths);h=hashlib.sha256()
        for name in paths:h.update(name.encode());h.update(sha256(output/name).encode())
        groups=[{'id':'pseudonymized-data-v1','patterns':['data/**/*.csv'],
                 'files':len(paths),'tree_sha256':h.hexdigest()}]
    write_json(output/'config/data_archives.json',{'schema_version':1,
        'archive':{'name':'pseudonymized-inputs-v1.tar.gz','sha256':None,'bytes':None,'url':None,
                   'public_access':'No archive created or deposited by this command.'},
        'datasets':groups})


def package_data(output):
    """Package only validated CSV copies, excluding the private key."""
    output=Path(output)
    report=json.loads((output/'ID_REPLACEMENT_CHECKS.json').read_text())
    archive=output/'pseudonymized-inputs-v1.tar.gz'
    if archive.exists():raise ReproductionError('Data archive exists; choose a new output directory')
    paths=sorted(row['path'] for row in report['files'])
    expected={row['path']:row['sha256'] for row in report['files']}
    for name in paths:
        relative=Path(name)
        if relative.is_absolute() or '..' in relative.parts or relative.parts[0]!='data':
            raise ReproductionError('Unsafe dataset archive path')
        if sha256(output/name)!=expected[name]:raise ReproductionError('Validated CSV changed before packaging')
    with archive.open('xb') as raw, gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0,compresslevel=3) as compressed, tarfile.open(fileobj=compressed,mode='w|') as tar:
        for name in paths:
            source=output/name
            info=tar.gettarinfo(str(source),arcname=name)
            info.uid=info.gid=0;info.uname=info.gname='';info.mtime=0;info.mode=0o644
            with source.open('rb') as stream:tar.addfile(info,stream)
    manifest=output/'config/data_archives.json';spec=json.loads(manifest.read_text())
    spec['archive'].update(sha256=sha256(archive),bytes=archive.stat().st_size,
                           public_access='Archive created locally; download URL not yet configured.')
    write_json(manifest,spec)
    return archive


def main(argv=None):
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--source', default=str(ROOT / 'data'))
    p.add_argument('--output', default=str(ROOT / 'build/pseudonymized-data-v1'))
    p.add_argument('--mapping', default=str(ROOT / '.private/participant-id-map.json'))
    p.add_argument('--archive',action='store_true',help='Create a checksum-verified CSV-only data archive')
    a = p.parse_args(argv)
    try:
        result=pseudonymize(a.source, a.output, a.mapping)
        if a.archive:result['archive']=str(package_data(a.output))
        print(json.dumps(result, indent=2))
    except (ReproductionError, FileNotFoundError, ValueError) as error:
        print('INCOMPLETE: ' + str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
