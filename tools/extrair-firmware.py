#!/usr/bin/env python3
"""Extrai da firmware stock do SM-A013M o que a ROM reaproveita.

Uso: python3 tools/extrair-firmware.py FIRMWARE
FIRMWARE: o .zip completo ou o arquivo AP_*.tar.md5. Precisa do programa "lz4".

Gera em prebuilt/firmware/:
  vendor.img, odm.img   particoes de fabrica, entram na super.img
  vbmeta.img            o da Samsung, so com as flags em 3 (verificacao desligada)
"""
import hashlib, os, shutil, struct, subprocess, sys, tarfile, tempfile, zipfile

SHA256 = {  # A013MUBS3AWC1
    'vendor.img': '95a7d2c7a065a486cd07479e31b45900fe6cfd93f62265a9d66cb14a1ed4244a',
    'odm.img': 'ad6a7cc8ee8692d5ca4de7e3020dc6e2e422892ca3cedc9869f674a48dd2663b',
    'vbmeta.img': 'c9f46d0f44ed66a679d7c9920485c1178c6a80f454b20155b9013211389e9e9d',
}
MODELO = b'SM-A013M'
SAIDA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     'prebuilt', 'firmware')


def erro(msg):
    sys.exit('ERRO: ' + msg)


def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def separa_ap(entrada, destino):
    """Descompacta super.img e vbmeta.img do pacote AP."""
    falta = {'super.img', 'vbmeta.img'}
    with tarfile.open(fileobj=entrada, mode='r|') as tar:
        for m in tar:
            nome = m.name[:-4] if m.name.endswith('.lz4') else m.name
            if nome not in falta:
                continue
            print('extraindo', m.name, flush=True)
            origem = tar.extractfile(m)
            with open(os.path.join(destino, nome), 'wb') as saida:
                if nome == m.name:
                    shutil.copyfileobj(origem, saida, 1 << 22)
                else:
                    p = subprocess.Popen(['lz4', '-dcq', '-'], stdin=subprocess.PIPE,
                                         stdout=saida)
                    shutil.copyfileobj(origem, p.stdin, 1 << 22)
                    p.stdin.close()
                    if p.wait():
                        erro('falha ao descompactar ' + m.name)
            falta.discard(nome)
            if not falta:
                return
    erro('nao encontrei no AP: ' + ', '.join(sorted(falta)))


class Sparse:
    """Leitura por endereco de uma imagem no formato sparse do Android."""

    def __init__(self, f):
        self.f = f
        magic, _, _, cab, cab_bloco, bloco, _, n, _ = struct.unpack('<IHHHHIIII', f.read(28))
        if magic != 0xED26FF3A:
            erro('super.img nao esta no formato esperado')
        self.partes, pos, arq = [], 0, cab
        for _ in range(n):
            f.seek(arq)
            tipo, _, blocos, total = struct.unpack('<HHII', f.read(12))
            self.partes.append((pos, blocos * bloco, tipo, arq + cab_bloco))
            pos += blocos * bloco
            arq += total

    def le(self, inicio, tam):
        saida = bytearray(tam)
        for pos, n, tipo, arq in self.partes:
            a, b = max(inicio, pos), min(inicio + tam, pos + n)
            if a >= b:
                continue
            if tipo == 0xCAC1:
                self.f.seek(arq + a - pos)
                saida[a - inicio:b - inicio] = self.f.read(b - a)
            elif tipo == 0xCAC2:
                self.f.seek(arq)
                saida[a - inicio:b - inicio] = (self.f.read(4) * ((b - a) // 4 + 1))[:b - a]
        return bytes(saida)


def separa_super(caminho, destino, nomes):
    with open(caminho, 'rb') as f:
        img = Sparse(f)
        meta = img.le(4096 + 2 * 4096, 65536)
        if meta[:4] != b'0PLA':
            erro('metadata da super.img nao encontrada')
        cab, = struct.unpack('<I', meta[8:12])
        tabela = [struct.unpack('<III', meta[80 + 12 * i:92 + 12 * i]) for i in range(2)]

        def linhas(i):
            ini, n, tam = tabela[i]
            return [meta[cab + ini + k * tam:][:tam] for k in range(n)]

        trechos = [struct.unpack('<QIQI', e) for e in linhas(1)]
        falta = set(nomes)
        for p in linhas(0):
            nome = p[:36].rstrip(b'\0').decode()
            if nome not in falta:
                continue
            _, primeiro, n, _ = struct.unpack('<IIII', p[36:52])
            with open(os.path.join(destino, nome + '.img'), 'wb') as saida:
                for setores, tipo, inicio, _ in trechos[primeiro:primeiro + n]:
                    if tipo != 0:
                        erro('trecho inesperado em ' + nome)
                    pos, resto = inicio * 512, setores * 512
                    while resto:
                        k = min(resto, 1 << 26)
                        saida.write(img.le(pos, k))
                        pos, resto = pos + k, resto - k
            falta.discard(nome)
        if falta:
            erro('nao encontrei na super.img: ' + ', '.join(sorted(falta)))


def main():
    if len(sys.argv) != 2 or not os.path.isfile(sys.argv[1]):
        sys.exit(__doc__)
    if not shutil.which('lz4'):
        erro('instale o lz4 (sudo apt install lz4)')
    base = os.path.dirname(SAIDA)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        # O AP traz um zip no fim, entao is_zipfile() se engana: olhar o inicio
        with open(sys.argv[1], 'rb') as f:
            eh_zip = f.read(4) == b'PK\x03\x04'
        if eh_zip:
            with zipfile.ZipFile(sys.argv[1]) as z:
                ap = [n for n in z.namelist() if os.path.basename(n).startswith('AP_')]
                if len(ap) != 1:
                    erro('o zip nao tem exatamente um arquivo AP_')
                with z.open(ap[0]) as f:
                    separa_ap(f, tmp)
        else:
            with open(sys.argv[1], 'rb') as f:
                separa_ap(f, tmp)

        vb = os.path.join(tmp, 'vbmeta.img')
        with open(vb, 'rb') as f:
            dados = f.read()
        if dados[:4] != b'AVB0' or MODELO not in dados:
            erro('esta firmware nao e do ' + MODELO.decode())
        separa_super(os.path.join(tmp, 'super.img'), tmp, ('vendor', 'odm'))
        for nome, certo in SHA256.items():
            if sha256(os.path.join(tmp, nome)) != certo:
                erro(nome + ' difere do A013MUBS3AWC1, a unica versao conferida')
        with open(vb, 'wb') as f:
            f.write(dados[:120] + struct.pack('>I', 3) + dados[124:])

        os.makedirs(SAIDA, exist_ok=True)
        for nome in SHA256:
            os.replace(os.path.join(tmp, nome), os.path.join(SAIDA, nome))
    print('Pronto:', SAIDA)


if __name__ == '__main__':
    try:
        main()
    except (tarfile.TarError, zipfile.BadZipFile) as e:
        erro('arquivo invalido ou incompleto: %s' % e)
