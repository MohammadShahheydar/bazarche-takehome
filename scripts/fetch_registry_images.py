"""Download public company-mirror images as verified docker-load archives.

No credentials; only the project's three official base images. Run from root.
"""
import gzip
import hashlib
import io
import json
from pathlib import Path
import tarfile
import httpx

BASE = 'https://repo.mohaymen.ir/repository/docker-group/v2'
DEST = Path('.image-cache')
ACCEPT = 'application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json'


def blob(client, image, digest):
    target = DEST / digest.replace(':', '_')
    if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest() != digest.split(':')[1]:
        temporary = target.with_suffix('.partial')
        with client.stream('GET', f'{BASE}/library/{image}/blobs/{digest}') as response:
            response.raise_for_status()
            with temporary.open('wb') as stream:
                for chunk in response.iter_bytes():
                    stream.write(chunk)
        assert hashlib.sha256(temporary.read_bytes()).hexdigest() == digest.split(':')[1], 'Blob digest mismatch'
        temporary.replace(target)
    return target


def main():
    DEST.mkdir(exist_ok=True)
    with httpx.Client(timeout=120, follow_redirects=True, headers={'Accept': ACCEPT}) as client:
        for image, tag in [('python', '3.12-slim'), ('node', '20-alpine'), ('nginx', 'alpine')]:
            url = f'{BASE}/library/{image}/manifests/'
            response = client.get(url + tag)
            response.raise_for_status()
            index = response.json()
            selected = next(m for m in index['manifests'] if m.get('platform', {}).get('architecture') == 'amd64' and m.get('platform', {}).get('os') == 'linux')
            response = client.get(url + selected['digest'])
            response.raise_for_status()
            assert hashlib.sha256(response.content).hexdigest() == selected['digest'].split(':')[1]
            manifest = response.json()
            config = blob(client, image, manifest['config']['digest'])
            archive = DEST / f'{image}-{tag}.tar'
            with tarfile.open(archive, 'w') as output:
                config_name = manifest['config']['digest'].split(':')[1] + '.json'
                output.add(config, arcname=config_name)
                layers = []
                for number, layer in enumerate(manifest['layers']):
                    print(f'{image}:{tag} layer {number + 1}/{len(manifest["layers"])}', flush=True)
                    source = blob(client, image, layer['digest'])
                    name = f'{number}/layer.tar'
                    data = source.read_bytes()
                    if 'gzip' in layer['mediaType']:
                        data = gzip.decompress(data)
                    elif not layer['mediaType'].endswith('.tar'):
                        raise ValueError('Unsupported layer compression')
                    expected = json.loads(config.read_text())['rootfs']['diff_ids'][number]
                    assert 'sha256:' + hashlib.sha256(data).hexdigest() == expected
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    output.addfile(info, io.BytesIO(data))
                    layers.append(name)
                data = json.dumps([{'Config': config_name, 'RepoTags': [f'{image}:{tag}'], 'Layers': layers}]).encode()
                info = tarfile.TarInfo('manifest.json')
                info.size = len(data)
                output.addfile(info, io.BytesIO(data))
            print(f'READY {archive} ({selected["digest"]})', flush=True)


if __name__ == '__main__':
    main()
