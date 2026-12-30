#!/usr/bin/env python3
"""Extrai da firmware stock do Galaxy A01 Core / M01 Core o que a ROM reaproveita.

Uso: python3 tools/extrair-firmware.py FIRMWARE
FIRMWARE: o .zip completo ou o arquivo AP_*.tar.md5. Precisa do programa "lz4".
Use a firmware do MESMO modelo em que a ROM vai ser gravada.

Gera em prebuilt/firmware/:
  vendor.img, odm.img   particoes de fabrica, entram na super.img
  vbmeta.img            o da Samsung, so com as flags em 3 (verificacao desligada)
  firmware.mk           modelo, fingerprint e tamanhos, lidos pelo build
"""
import hashlib, os, re, shutil, struct, subprocess, sys, tarfile, tempfile, zipfile

MODELOS = ('SM-A013F', 'SM-A013G', 'SM-A013M', 'SM-M013F')
SAIDA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     'prebuilt', 'firmware')


def erro(msg):
    sys.exit('ERRO: ' + msg)


def raiz_verity(caminho, tam, sal):
    """Raiz da arvore de hashes (dm-verity) dos primeiros "tam" bytes."""
    with open(caminho, 'rb') as f:
        nivel = b''.join(hashlib.sha256(sal + f.read(4096)).digest()
                         for _ in range(tam // 4096))
    while True:
        nivel += bytes(-len(nivel) % 4096)
        if len(nivel) == 4096:
            return hashlib.sha256(sal + nivel).digest()
        nivel = b''.join(hashlib.sha256(sal + nivel[i:i + 4096]).digest()
                         for i in range(0, len(nivel), 4096))


def confere(vbmeta, pasta, nomes):
    """Confere as imagens com os hashes gravados no vbmeta da Samsung."""
    auth, = struct.unpack('>Q', vbmeta[12:20])
    ini, tam = struct.unpack('>QQ', vbmeta[96:112])
    pos = 256 + auth + ini
    fim, falta = pos + tam, set(nomes)
    while pos < fim:
        tipo, n = struct.unpack('>QQ', vbmeta[pos:pos + 16])
        d = vbmeta[pos + 16:pos + 16 + n]
        pos += 16 + n
        if tipo != 1:
            continue
        tam_img, = struct.unpack('>Q', d[4:12])
        a, b, c = struct.unpack('>III', d[88:100])
        q = d[164:]
        nome = q[:a].decode()
        if nome in falta:
            print('conferindo', nome, flush=True)
            if raiz_verity(os.path.join(pasta, nome + '.img'), tam_img,
                           q[a:a + b]) != q[a + b:a + b + c]:
                erro(nome + '.img nao confere com o vbmeta: firmware corrompida')
            falta.discard(nome)
    if falta:
        erro('o vbmeta nao descreve: ' + ', '.join(sorted(falta)))


def propriedades(caminho, nomes):
    """Le valores do build.prop direto da imagem."""
    with open(caminho, 'rb') as f:
        dados = f.read()
    valores = []
    for nome in nomes:
        m = re.search(rb'(?:^|\n)' + re.escape(nome.encode()) + rb'=([^\s\0]+)', dados)
        if not m:
            erro(nome + ' nao encontrado')
        valores.append(m[1].decode())
    return valores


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
    """Extrai as particoes e devolve tamanho da super, grupo e limite do grupo."""
    with open(caminho, 'rb') as f:
        img = Sparse(f)
        meta = img.le(4096 + 2 * 4096, 65536)
        if meta[:4] != b'0PLA':
            erro('metadata da super.img nao encontrada')
        cab, = struct.unpack('<I', meta[8:12])
        tabela = [struct.unpack('<III', meta[80 + 12 * i:92 + 12 * i]) for i in range(4)]

        def linhas(i):
            ini, n, tam = tabela[i]
            return [meta[cab + ini + k * tam:][:tam] for k in range(n)]

        trechos = [struct.unpack('<QIQI', e) for e in linhas(1)]
        grupos = [(g[:36].rstrip(b'\0').decode(), struct.unpack('<Q', g[40:48])[0])
                  for g in linhas(2)]
        blocos = [struct.unpack('<Q', b[16:24])[0] for b in linhas(3)]
        falta, usados, todas = set(nomes), set(), []
        for p in linhas(0):
            nome = p[:36].rstrip(b'\0').decode()
            todas.append(nome)
            usados.add(struct.unpack('<I', p[48:52])[0])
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
        if set(todas) != {'system', 'vendor', 'product', 'odm'} or len(usados) != 1 \
                or len(blocos) != 1:
            erro('layout da super.img diferente do esperado: ' + ' '.join(todas))
        return blocos[0], *grupos[usados.pop()]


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
        if dados[:4] != b'AVB0':
            erro('vbmeta.img invalido')
        tam, grupo, limite = separa_super(os.path.join(tmp, 'super.img'), tmp,
                                          ('vendor', 'odm'))
        confere(dados, tmp, ('vendor', 'odm'))
        modelo, fingerprint = propriedades(
            os.path.join(tmp, 'vendor.img'),
            ('ro.product.vendor.model', 'ro.vendor.build.fingerprint'))
        if modelo not in MODELOS:
            erro('modelo %s nao previsto (%s)' % (modelo, ', '.join(MODELOS)))
        # marca/produto/aparelho:versao/id/incremental:tipo/chaves
        m = re.fullmatch(r'[^/]+/([^/]+)/[^:]+:([^/]+)/([^/]+)/([^:]+):([^/]+)/(\S+)', fingerprint)
        if not m:
            erro('fingerprint inesperado: ' + fingerprint)
        produto, versao, ident, incremental, tipo, chaves = m.groups()
        with open(vb, 'wb') as f:
            f.write(dados[:120] + struct.pack('>I', 3) + dados[124:])
        with open(os.path.join(tmp, 'firmware.mk'), 'w') as f:
            f.write('# Gerado por tools/extrair-firmware.py\n'
                    'FIRMWARE_MODEL := %s\n'
                    'FIRMWARE_FINGERPRINT := %s\n'
                    'FIRMWARE_DESC := %s-%s %s %s %s %s\n'
                    'FIRMWARE_SUPER_SIZE := %d\n'
                    'FIRMWARE_GROUP := %s\n'
                    'FIRMWARE_GROUP_SIZE := %d\n'
                    % (modelo, fingerprint, produto, tipo, versao, ident, incremental,
                       chaves, tam, grupo, limite))

        shutil.rmtree(SAIDA, ignore_errors=True)
        os.makedirs(SAIDA)
        for nome in ('vendor.img', 'odm.img', 'vbmeta.img', 'firmware.mk'):
            os.replace(os.path.join(tmp, nome), os.path.join(SAIDA, nome))
    print('Modelo: %s, firmware %s' % (modelo, incremental))
    print('Pronto:', SAIDA)


if __name__ == '__main__':
    try:
        main()
    except (tarfile.TarError, zipfile.BadZipFile) as e:
        erro('arquivo invalido ou incompleto: %s' % e)
