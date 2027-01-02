#!/usr/bin/env python3
"""Extract vbmeta, vendor and odm from the stock firmware of the Galaxy A01 Core / M01 Core.

Usage: python3 tools/extract-firmware.py FIRMWARE
FIRMWARE: the complete .zip or the AP_*.tar.md5 file. Requires the "lz4" program.
Use the firmware of the SAME model the files will be flashed to.

Creates in prebuilt/firmware/:
  vbmeta.img            Samsung's own, with only its flags set to 3 (verification disabled)
  vbmeta-MODEL.tar      the same vbmeta, to be flashed with Odin
  vendor.img, odm.img   stock partitions, only for the Odin package
  firmware.mk           the model, read when building the Odin package
"""
import hashlib, os, re, shutil, struct, subprocess, sys, tarfile, tempfile, zipfile

MODELS = ('SM-A013F', 'SM-A013G', 'SM-A013M', 'SM-M013F')
OUTPUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      'prebuilt', 'firmware')


def fail(msg):
    sys.exit('ERROR: ' + msg)


def verity_root(path, size, salt):
    """Root of the dm-verity hash tree of the first "size" bytes."""
    with open(path, 'rb') as f:
        level = b''.join(hashlib.sha256(salt + f.read(4096)).digest()
                         for _ in range(size // 4096))
    while True:
        level += bytes(-len(level) % 4096)
        if len(level) == 4096:
            return hashlib.sha256(salt + level).digest()
        level = b''.join(hashlib.sha256(salt + level[i:i + 4096]).digest()
                         for i in range(0, len(level), 4096))


def verify(vbmeta, folder, names):
    """Check the images against the hashes stored in Samsung's vbmeta."""
    auth, = struct.unpack('>Q', vbmeta[12:20])
    start, size = struct.unpack('>QQ', vbmeta[96:112])
    pos = 256 + auth + start
    end, missing = pos + size, set(names)
    while pos < end:
        tag, n = struct.unpack('>QQ', vbmeta[pos:pos + 16])
        d = vbmeta[pos + 16:pos + 16 + n]
        pos += 16 + n
        if tag != 1:
            continue
        image_size, = struct.unpack('>Q', d[4:12])
        a, b, c = struct.unpack('>III', d[88:100])
        q = d[164:]
        name = q[:a].decode()
        if name in missing:
            print('verifying', name, flush=True)
            if verity_root(os.path.join(folder, name + '.img'), image_size,
                           q[a:a + b]) != q[a + b:a + b + c]:
                fail(name + '.img does not match the vbmeta: corrupted firmware')
            missing.discard(name)
    if missing:
        fail('the vbmeta does not describe: ' + ', '.join(sorted(missing)))


def properties(path, names):
    """Read build.prop values straight from the image."""
    with open(path, 'rb') as f:
        data = f.read()
    values = []
    for name in names:
        m = re.search(rb'(?:^|\n)' + re.escape(name.encode()) + rb'=([^\s\0]+)', data)
        if not m:
            fail(name + ' not found')
        values.append(m[1].decode())
    return values


def extract_ap(source, folder):
    """Unpack super.img and vbmeta.img from the AP package."""
    missing = {'super.img', 'vbmeta.img'}
    with tarfile.open(fileobj=source, mode='r|') as tar:
        for m in tar:
            name = m.name[:-4] if m.name.endswith('.lz4') else m.name
            if name not in missing:
                continue
            print('extracting', m.name, flush=True)
            member = tar.extractfile(m)
            with open(os.path.join(folder, name), 'wb') as out:
                if name == m.name:
                    shutil.copyfileobj(member, out, 1 << 22)
                else:
                    p = subprocess.Popen(['lz4', '-dcq', '-'], stdin=subprocess.PIPE,
                                         stdout=out)
                    try:
                        shutil.copyfileobj(member, p.stdin, 1 << 22)
                        p.stdin.close()
                    except BrokenPipeError:
                        pass  # lz4 stopped early; its exit code is checked below
                    if p.wait():
                        fail('could not decompress ' + m.name)
            missing.discard(name)
            if not missing:
                return
    fail('not found in the AP file: ' + ', '.join(sorted(missing)))


class Sparse:
    """Random access to an image in Android's sparse format."""

    def __init__(self, f):
        self.f = f
        magic, _, _, header, chunk_header, block, _, n, _ = \
            struct.unpack('<IHHHHIIII', f.read(28))
        if magic != 0xED26FF3A:
            fail('super.img is not in the expected format')
        self.chunks, pos, offset = [], 0, header
        for _ in range(n):
            f.seek(offset)
            kind, _, blocks, total = struct.unpack('<HHII', f.read(12))
            self.chunks.append((pos, blocks * block, kind, offset + chunk_header))
            pos += blocks * block
            offset += total

    def read(self, start, size):
        out = bytearray(size)
        for pos, n, kind, offset in self.chunks:
            a, b = max(start, pos), min(start + size, pos + n)
            if a >= b:
                continue
            if kind == 0xCAC1:
                self.f.seek(offset + a - pos)
                out[a - start:b - start] = self.f.read(b - a)
            elif kind == 0xCAC2:
                self.f.seek(offset)
                out[a - start:b - start] = (self.f.read(4) * ((b - a) // 4 + 1))[:b - a]
        return bytes(out)


def extract_super(path, folder, names):
    """Extract the partitions and return the super size, group name and group limit."""
    with open(path, 'rb') as f:
        img = Sparse(f)
        meta = img.read(4096 + 2 * 4096, 65536)
        if meta[:4] != b'0PLA':
            fail('super.img metadata not found')
        header, = struct.unpack('<I', meta[8:12])
        tables = [struct.unpack('<III', meta[80 + 12 * i:92 + 12 * i]) for i in range(4)]

        def rows(i):
            start, n, size = tables[i]
            return [meta[header + start + k * size:][:size] for k in range(n)]

        extents = [struct.unpack('<QIQI', e) for e in rows(1)]
        groups = [(g[:36].rstrip(b'\0').decode(), struct.unpack('<Q', g[40:48])[0])
                  for g in rows(2)]
        devices = [struct.unpack('<Q', b[16:24])[0] for b in rows(3)]
        missing, used, found = set(names), set(), []
        for p in rows(0):
            name = p[:36].rstrip(b'\0').decode()
            found.append(name)
            used.add(struct.unpack('<I', p[48:52])[0])
            if name not in missing:
                continue
            _, first, n, _ = struct.unpack('<IIII', p[36:52])
            with open(os.path.join(folder, name + '.img'), 'wb') as out:
                for sectors, kind, start, _ in extents[first:first + n]:
                    if kind != 0:
                        fail('unexpected extent in ' + name)
                    pos, left = start * 512, sectors * 512
                    while left:
                        k = min(left, 1 << 26)
                        out.write(img.read(pos, k))
                        pos, left = pos + k, left - k
            missing.discard(name)
        if missing:
            fail('not found in super.img: ' + ', '.join(sorted(missing)))
        if set(found) != {'system', 'vendor', 'product', 'odm'} or len(used) != 1 \
                or len(devices) != 1:
            fail('unexpected super.img layout: ' + ' '.join(found))
        return devices[0], *groups[used.pop()]


def main():
    if len(sys.argv) != 2 or not os.path.isfile(sys.argv[1]):
        sys.exit(__doc__)
    if not shutil.which('lz4'):
        fail('install lz4 (sudo apt install lz4)')
    base = os.path.dirname(OUTPUT)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        # The AP file has a zip at its end, which fools is_zipfile(): check the start
        with open(sys.argv[1], 'rb') as f:
            is_zip = f.read(4) == b'PK\x03\x04'
        if is_zip:
            with zipfile.ZipFile(sys.argv[1]) as z:
                ap = [n for n in z.namelist() if os.path.basename(n).startswith('AP_')]
                if len(ap) != 1:
                    fail('the zip does not contain exactly one AP_ file')
                with z.open(ap[0]) as f:
                    extract_ap(f, tmp)
        else:
            with open(sys.argv[1], 'rb') as f:
                extract_ap(f, tmp)

        vb = os.path.join(tmp, 'vbmeta.img')
        with open(vb, 'rb') as f:
            data = f.read()
        if data[:4] != b'AVB0':
            fail('invalid vbmeta.img')
        size, group, limit = extract_super(os.path.join(tmp, 'super.img'), tmp,
                                           ('vendor', 'odm'))
        verify(data, tmp, ('vendor', 'odm'))
        model, version = properties(
            os.path.join(tmp, 'vendor.img'),
            ('ro.product.vendor.model', 'ro.vendor.build.version.incremental'))
        if model not in MODELS:
            fail('unsupported model %s (%s)' % (model, ', '.join(MODELS)))
        if (size, group, limit) != (2365587456, 'main', 2361393152):
            fail('super.img sizes differ from the ones in BoardConfig.mk')
        with open(vb, 'wb') as f:
            f.write(data[:120] + struct.pack('>I', 3) + data[124:])
        with open(os.path.join(tmp, 'firmware.mk'), 'w') as f:
            f.write('# Generated by tools/extract-firmware.py\nFIRMWARE_MODEL := %s\n' % model)
        tar = 'vbmeta-%s.tar' % model
        with tarfile.open(os.path.join(tmp, tar), 'w', format=tarfile.USTAR_FORMAT) as t:
            t.add(vb, 'vbmeta.img')

        shutil.rmtree(OUTPUT, ignore_errors=True)
        os.makedirs(OUTPUT)
        for name in ('vendor.img', 'odm.img', 'vbmeta.img', 'firmware.mk', tar):
            os.replace(os.path.join(tmp, name), os.path.join(OUTPUT, name))
    print('Model: %s, firmware %s' % (model, version))
    print('Done:', OUTPUT)


if __name__ == '__main__':
    try:
        main()
    except (tarfile.TarError, zipfile.BadZipFile, EOFError, struct.error) as e:
        fail('invalid or incomplete file: %s' % e)
    except OSError as e:
        fail(str(e))
