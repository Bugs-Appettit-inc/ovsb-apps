# Deploy — publicar o ovsb-apps no GitHub

> NÃO tentar criar o repo remoto por API nem dar push agora: o proxy
> da VM bloqueia o SSH do GitHub. Estes passos são para quando o SSH
> voltar (ou a partir do PC Gentoo, com rede de verdade).

## 1. Criar o repositório no GitHub

Na conta/organização **Bugs-Appettit-inc**, criar o repositório
**`ovsb-apps`** (público, sem README inicial — o repo local já tem):

- https://github.com/organizations/Bugs-Appettit-inc/repositories/new
- Nome: `ovsb-apps`
- Descrição: `Loja de apps do OvsbOS — pacotes .orra instaláveis pelo pkg`
- Público, sem `.gitignore`/licença inicial.

## 2. Dar o primeiro push (quando o SSH voltar)

```sh
cd ~/workspace/ovsb-apps
git remote add origin git@github.com:Bugs-Appettit-inc/ovsb-apps.git
git push -u origin main
```

Se o push falhar com `Permission denied (publickey)`, a chave SSH da
VM não está no GitHub — adicionar a chave pública em
https://github.com/settings/keys (a chave da VM está em
`~/.ssh/id_ed25519.pub`).

## 3. Ligar o GitHub Pages (o site)

1. No repo, **Settings → Pages**.
2. **Source:** `Deploy from a branch`.
3. **Branch:** `main`, pasta `/docs` (o site é estático em `docs/`,
   sem build — `index.html` + `style.css`). O Pages só serve a raiz
   ou `/docs` — por isso o site vive em `docs/` e não em `site/`.
4. Salvar. O site fica em
   https://bugs-appettit-inc.github.io/ovsb-apps/
   (pode levar alguns minutos na primeira vez).

Atenção: o GitHub Pages serve o site por **HTTPS** — e o `pkg` do
OVSB ainda só fala HTTP. O Pages é o repositório público de onde o
`pkg` baixa os pacotes de dentro do OVSB (pela internet, tethering),
mas o download direto só funciona quando o `pkg` ganhar suporte a
HTTPS/TLS. Até lá, a instalação que funciona é por HTTP local
(teste no QEMU, ver README.md).

## 4. O caso do `surf-0.1.orra` (215 MB — fora do git)

O GitHub rejeita arquivos acima de **100 MB** num push normal. O
`packages/surf-0.1.orra` (215 MB) está no disco, mas **não entra no
git** (ver `.gitignore`). Opções, em ordem de preferência:

1. **Git LFS (recomendado):** instalar o `git-lfs`, rodar
   `git lfs install` e `git lfs track "packages/surf-*.orra"`,
   commitar o `.gitattributes` e dar push. O LFS precisa estar
   instalado na máquina que faz o push.
2. **Hospedagem externa:** subir o `surf-0.1.orra` num host de
   arquivos (ex.: SwissTransfer, como as entregas anteriores) e
   linkar no site/README. O `pkg` aceita instalar por URL direta
   (`pkg install <url>`), desde que seja HTTP.
3. **Não publicar o surf por enquanto:** o Surf nem funciona ainda
   (sem prova, trava no launch do WebProcess) — publicar só o
   binário de 215 MB sem funcionar não ajuda ninguém. Quando ele
   abrir janela, reavaliar.

Enquanto isso, o `surf-0.1.orra` pode ser servido localmente por HTTP
para testes (`python3 -m http.server 18081` na pasta do repo), como
os demais pacotes.

## 5. Depois do primeiro push

- Cada atualização da loja é: editar `packages.yaml`, rodar
  `python3 tools/build.py`, commitar e dar push. O Pages republica o
  site sozinho a cada push.
- Antes de publicar qualquer mudança de formato do INDEX (deps,
  checksum — ver README.md), decidir o formato novo e atualizar o
  `pkg.c` junto; mudar o INDEX sem o `pkg` quebra os instalados.
