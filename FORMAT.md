# Formato do pacote `.orra` e do repositório

Fonte: `userland/apps/pkg.c`, `tools/mkpkg.py` e
`docs/item22-prova-gentoo.md` no repo OvsbOs; levantamento em
`docs/loja-apps-inventario.md` (§1).

## O pacote `.orra`

- **tar ustar SEM compressão** (o ORRA não tem gzip em userspace para
  descompactar na instalação). Primeira entrada obrigatória:
  `PKGINFO` (texto, `< 2048` bytes):
  ```
  name=<nome>
  version=<versão>
  desc=<descrição>
  ```
  `name=` e `version=` são obrigatórios; sem eles o install falha. Se
  a primeira entrada não for `PKGINFO`, o pacote é rejeitado.
- **Demais entradas: caminhos relativos a `/home`** (ex.: `bin/ola`,
  `share/ola.txt`). O instalador grava tudo sob `/home` (o initramfs
  é só-leitura; `/home` é o ext2 gravável do disco virtio-blk).
- **Modos:** o modo do tar é respeitado e aplicado com `chmod`;
  arquivos em `bin/` ou `sbin/` ganham **0755 forçados**.
- **Segurança do extrator:** rejeita caminho absoluto e qualquer `..`
  (nunca escreve fora de `/home`); diretórios viram `mkdir`; links e
  outros tipos são **pulados** (conteúdo ignorado).
- **Limites do extrator:** no máximo **512 arquivos** por pacote;
  cada arquivo no máximo **256 MiB**; tar truncado ou tamanho
  inválido aborta.
- **Ferramenta de host:** `tools/mkpkg.py` no OvsbOs monta um `.orra`
  a partir de um diretório. Este repo usa `tools/build.py`, que faz o
  mesmo (PKGINFO primeiro, `mtime=0`, `uid=gid=0`, ordem ordenada) a
  partir de `packages.yaml`.

## Extensão do PKGINFO (campos opcionais de status)

Para o site precisar do status de cada pacote, o PKGINFO ganhou três
campos **opcionais**, além de `name=`/`version=`/`desc=`:

```
status-ovsb=<funcionando|parcial|bloqueado|sem-prova|nao-testado>
status-tipos=<idem>
proof-ovsb=<texto curto da prova — ou do bloqueador>
```

Isto **não quebra o `pkg` existente**: o `pkg.c` lê o PKGINFO com
`pkginfo_field()`, que só procura as chaves `name=` e `version=` e
ignora as demais linhas. O limite de 2048 bytes do PKGINFO continua
valendo — o `tools/build.py` falha se um PKGINFO passar disso.

Valores de status (ver `packages.yaml`):

| Valor | Significado |
|---|---|
| `funcionando` | Testado e funcionando no sistema, com prova citada |
| `parcial` | Parte provada, parte não; ou prova contestada depois |
| `bloqueado` | Porte pronto, travado num bloqueador conhecido |
| `sem-prova` | Empacotado, mas nunca rodou no sistema |
| `nao-testado` | Sem teste no sistema |

## O índice do repositório (`INDEX`)

Texto, uma linha por pacote, 4 campos separados por espaço:

```
<nome> <versão> <arquivo> <tamanho-em-bytes>
```

Exemplo: `ola 1.0 ola-1.0.orra 40960`. O `pkg` baixa `<repo>/INDEX`,
faz `sscanf` de 4 campos e ignora linhas malformadas silenciosamente.
Na instalação por nome, o `pkg` confere o tamanho do arquivo baixado
contra o INDEX — se divergir, aborta.

## `index.json` (só para o site e ferramentas — o `pkg` não lê)

Mesmos pacotes do INDEX, em JSON, com descrição, categoria, status
por sistema, prova, notas e SHA-256 de cada `.orra` e de cada fonte.
Gerado por `tools/build.py` a partir de `packages.yaml`.

## Gaps conhecidos do formato (decisão pendente — não inventado aqui)

O INDEX atual **não descreve dependências, não tem checksum/assinatura
por pacote e não tem upgrade** (reinstalar por cima é o caminho
atual). O `pkg` só confere tamanho. Decidir o formato disso — e como
— é uma decisão pendente **antes de publicar** o repo, porque mudar o
INDEX depois quebra os `pkg` já instalados: o `sscanf` do `pkg.c`
exige exatamente 4 campos e ignora a linha se não casar, então mudar
o formato exige mudar o `pkg.c` junto. Ver README.md ("Decisão
pendente antes de publicar").

Outros limites do `pkg` que afetam os pacotes:

- Só HTTP (`https://` é rejeitado — sem TLS no ORRA ainda), sem
  seguir redirect (3xx não é seguido) e sem chunked (HTTP/1.0 +
  `Content-Length` ou EOF).
- O extrator pula symlinks: pacotes multicall (`busybox`,
  `coreutils`) precisam ser chamados como `busybox <applet>`.
- Repo padrão: `http://10.0.2.2:18081/repo/` (gateway slirp do QEMU).
  Troca com `pkg repo <url>` (persiste em `/home/etc/pkg-repo`) ou
  pela variável `ORRA_REPO`.
