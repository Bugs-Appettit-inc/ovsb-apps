# ovsb-apps — Loja de apps do OvsbOS

Repositório de pacotes `.orra` + site estático da loja de apps do
[OvsbOS](https://github.com/Bugs-Appettit-inc/OvsbOs).

- **Site (GitHub Pages):** https://bugs-appettit-inc.github.io/ovsb-apps/
- **Pacotes:** `packages/` (formato `.orra`, ver `FORMAT.md`)
- **Índice do `pkg`:** `INDEX` (uma linha por pacote)
- **Fonte da verdade:** `packages.yaml` — edita ele e roda o build.

## Como instalar um app (de dentro do OvsbOS)

O repositório público é o GitHub Pages
(https://bugs-appettit-inc.github.io/ovsb-apps/). De dentro do
OvsbOS, com internet pelo tethering do celular, o `pkg` baixa os
pacotes de lá:

```sh
# dentro do OvsbOS, no terminal:
pkg repo https://bugs-appettit-inc.github.io/ovsb-apps/
pkg search fm
pkg install fm
```

**Pendência (gap):** o `pkg` hoje só fala HTTP e o GitHub Pages é
HTTPS — o download direto do Pages só funciona quando o `pkg`
ganhar suporte a HTTPS/TLS. Até lá, o caminho que funciona é o de
teste no QEMU: servir este repositório por HTTP no PC host e
apontar o `pkg` para ele (o guest alcança o host pelo gateway slirp
`10.0.2.2`):

```sh
# no PC host, dentro da pasta do repositório:
python3 -m http.server 18081

# dentro do OvsbOS, no terminal:
pkg repo http://10.0.2.2:18081/
pkg install fm
```

Também dá para instalar direto por URL ou arquivo local:
`pkg install http://10.0.2.2:18081/fm-0.1.4.orra`.
Desinstalar: `pkg remove fm`. Ver instalados: `pkg list`.

## Regra de honestidade

Nenhum app é marcado como "funcionando" sem teste. **"Testado ·
funcionando"** só aparece quando o app rodou de verdade no sistema,
com a prova citada ao lado. **"Parcial"** é parte provada e parte não
— ou prova antiga contestada por regressão depois. Sem prova, é
**"sem prova"** ou **"não testado"**; **"bloqueado"** é porte pronto
travado em algo concreto. O TipOS está como "não testado" em tudo até
alguém testar de verdade lá.

Fonte dos status: `docs/loja-apps-inventario.md` no repo OvsbOs
(pesquisa, 2026-12-13). A lista desta primeira versão é a do
inventário: 15 prontos com prova no QEMU, 6 parciais, Geany bloqueado
e Surf sem prova. Ferramentas de teste (`pkgtest`, `appstest`,
`toolstest` etc.) e infra do desktop (Xfbdev, fvwm3, `xterm` — que é
só um wrapper pro `st`) ficam fora da loja.

## Como atualizar a loja

1. Edita `packages.yaml` (nome, versão, descrição, status, prova).
2. Roda `python3 tools/build.py` — regenera os `.orra`, o `INDEX`
   e o `docs/index.html`.
3. Confere o diff e commita.

O build só lê os binários de `~/workspace/ovsbk-orra/` — nunca apaga
nem move os originais. Os `.orra` são cópias.

## Decisão pendente antes de publicar (gap de formato)

O formato atual do INDEX **não descreve dependências, não tem
checksum/assinatura por pacote e não tem upgrade** — o `pkg` só
confere o tamanho do arquivo baixado contra o INDEX. Isso está
documentado em `FORMAT.md` e no inventário (§1.3) como decisão
pendente: decidir se o INDEX ganha `dependências` e `sha256` (e como)
**antes** de publicar o repo, porque mudar o INDEX depois quebra os
`pkg` já instalados — o `sscanf` do `pkg.c` exige exatamente 4 campos
e ignora a linha se não casar, então mudar o formato exige mudar o
`pkg.c` junto. Nada disso foi inventado aqui: o PKGINFO ganhou só
campos opcionais de status (`status-ovsb=`, `status-tipos=`,
`proof-ovsb=`), que o `pkg` atual ignora sem quebrar (ver `FORMAT.md`).

Outros limites conhecidos, sem maquiagem:

- O `surf-0.1.orra` tem 215 MB — passa do limite de 100 MB por
  arquivo do GitHub e **não vai no git** (ver `.gitignore` e
  `DEPLOY.md`); precisa de Git LFS ou hospedagem externa.
- O `pkg` não instala symlinks (o extrator pula links): pacotes
  multicall (`busybox`, `coreutils`) rodam como
  `busybox <applet>` / `coreutils <comando>`.
- Alguns pacotes instalam dados em `/home/share/...` que o binário
  procura em `/usr/share/...` (Geany, man) — a ressalva está no cartão
  de cada um em `packages.yaml`.

## Deploy

Ver `DEPLOY.md` (criar o repo no GitHub, push quando o SSH voltar,
ligar o GitHub Pages).

## Licença

GPLv3 — ver `LICENSE`. Quem mexer e distribuir tem que abrir o código também.
