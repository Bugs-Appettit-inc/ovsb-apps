#!/usr/bin/env python3
"""build.py — monta os pacotes .orra, o INDEX e o site.

Lê packages.yaml (fonte da verdade) e gera tudo em ~/workspace/ovsb-apps:
    packages/<nome>-<versao>.orra
    INDEX            (formato do `pkg`, item 22: nome versao arquivo tamanho)
    docs/index.html  (a partir de docs/template.html)

Formato .orra: idêntico ao tools/mkpkg.py do OvsbOs — tar ustar SEM
compressão, primeira entrada PKGINFO. O PKGINFO ganha campos OPCIONAIS
além de name=/version=/desc= (o `pkg` ignora campos que não conhece —
pkginfo_field só procura name= e version= — então nada quebra):
    status-ovsb=   funcionando | bloqueado | sem-prova | nao-testado
    status-tipos=  idem
    proof-ovsb=    texto curto da prova (ou do bloqueador)
Limite do `pkg`: PKGINFO < 2048 bytes — o build falha se passar.

Uso: python3 tools/build.py [--only nome] [--skip-big] [--site-only]
  --skip-big pula pacotes acima de 100 MB (o surf: não cabe no GitHub
  sem Git LFS — ver DEPLOY.md). Por padrão ele é montado também.
  --site-only só regenera INDEX + docs/index.html a partir dos .orra
  já montados (não remonta nenhum pacote).
"""

import io
import os
import shutil
import sys
import tarfile
import tempfile

import yaml

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORRA_DIR = os.path.join(HERE, "packages")
SITE_DIR = os.path.join(HERE, "docs")

STATUS_LABEL = {
    "funcionando": "testado · funcionando",
    "parcial": "parcial · ver ressalva",
    "bloqueado": "bloqueado · em porte",
    "sem-prova": "sem prova",
    "nao-testado": "não testado",
}


def build_one(pkg, stage_root):
    name = pkg["name"]
    version = str(pkg["version"])
    stage = os.path.join(stage_root, name)
    os.makedirs(stage, exist_ok=True)
    for f in pkg.get("files", []):
        if "srcdir" in f:
            for root, dirs, names in os.walk(f["srcdir"]):
                dirs.sort()
                rel_root = os.path.relpath(root, f["srcdir"])
                if rel_root.split(os.sep)[0] in f.get("exclude", []):
                    dirs[:] = []
                    continue
                for fn in sorted(names):
                    full = os.path.join(root, fn)
                    rel = os.path.normpath(
                        os.path.join(f["dstdir"], rel_root, fn))
                    if rel_root == ".":
                        rel = os.path.join(f["dstdir"], fn)
                    dst = os.path.join(stage, rel)
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copyfile(full, dst)
                    os.chmod(dst, 0o644)
        elif "text" in f:
            dst = os.path.join(stage, f["dst"])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w") as fh:
                fh.write(f["text"])
            os.chmod(dst, 0o644)
        else:
            dst = os.path.join(stage, f["dst"])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(f["src"], dst)
            os.chmod(dst, int(f.get("mode", "0644"), 8))

    pkginfo_lines = [
        f"name={name}",
        f"version={version}",
        f"desc={pkg['desc']}",
        f"status-ovsb={pkg['status_ovsb']}",
        f"status-tipos={pkg['status_tipos']}",
        f"proof-ovsb={pkg['proof_ovsb']}",
    ]
    pkginfo = ("\n".join(pkginfo_lines) + "\n").encode()
    if len(pkginfo) >= 2048:
        print(f"build: PKGINFO de {name} com {len(pkginfo)} bytes "
              f"(limite do pkg: 2048) — encurta a prova/descrição")
        return None

    outname = f"{name}-{version}.orra"
    outpath = os.path.join(ORRA_DIR, outname)
    files = []
    for root, dirs, names in os.walk(stage):
        dirs.sort()
        for fn in sorted(names):
            full = os.path.join(root, fn)
            files.append((full, os.path.relpath(full, stage)))
    with tarfile.open(outpath, "w", format=tarfile.USTAR_FORMAT) as tf:
        info = tarfile.TarInfo("PKGINFO")
        info.size = len(pkginfo)
        info.mtime = 0
        tf.addfile(info, io.BytesIO(pkginfo))
        for full, rel in files:
            ti = tf.gettarinfo(full, arcname=rel)
            ti.mtime = 0
            ti.uid = ti.gid = 0
            ti.uname = ti.gname = ""
            with open(full, "rb") as fh:
                tf.addfile(ti, fh)
    size = os.path.getsize(outpath)
    return {
        "name": name,
        "version": version,
        "desc": pkg["desc"],
        "category": pkg.get("category", ""),
        "file": outname,
        "size": size,
        "status_ovsb": pkg["status_ovsb"],
        "status_tipos": pkg["status_tipos"],
        "proof_ovsb": pkg["proof_ovsb"],
        "proof_tipos": "Não testado no TipOS.",
        "notes": pkg.get("notes", ""),
    }


def render_site(meta, entries):
    with open(os.path.join(SITE_DIR, "template.html")) as f:
        tpl = f.read()
    rows = []
    for e in entries:
        so = e["status_ovsb"]
        st = e["status_tipos"]
        notes = (f'<span class="notes">{e["notes"]}</span>'
                 if e["notes"] else "")
        rows.append(f"""      <tr>
        <td><strong>{e["name"]}</strong><br><span class="meta">{e["category"]} · {e["file"]} · {e["size"] / 1048576:.1f} MB</span></td>
        <td>{e["version"]}</td>
        <td>{e["desc"]}{notes}</td>
        <td><strong>{STATUS_LABEL[so]}</strong><br><span class="proof">{e["proof_ovsb"]}</span></td>
        <td><strong>{STATUS_LABEL[st]}</strong><br><span class="proof">{e["proof_tipos"]}</span></td>
        <td><code>pkg install {e["name"]}</code></td>
      </tr>""")
    html = tpl.replace("<!--PACKAGES-->", "\n".join(rows))
    html = html.replace("{{N_PACKAGES}}", str(len(entries)))
    html = html.replace("{{REPO_URL}}", meta.get("repo_url_pages", ""))
    with open(os.path.join(SITE_DIR, "index.html"), "w") as f:
        f.write(html)


def main():
    only = None
    skip_big = False
    args = sys.argv[1:]
    if "--only" in args:
        only = args[args.index("--only") + 1]
    if "--skip-big" in args:
        skip_big = True
    with open(os.path.join(HERE, "packages.yaml")) as f:
        meta = yaml.safe_load(f)
    if "--site-only" in args:
        # Só regenera INDEX + site a partir dos .orra já montados.
        entries = []
        index_lines = []
        for pkg in meta["packages"]:
            outname = f"{pkg['name']}-{pkg['version']}.orra"
            outpath = os.path.join(ORRA_DIR, outname)
            if not os.path.exists(outpath):
                print(f"site-only: falta {outname} — rode o build completo")
                return 1
            size = os.path.getsize(outpath)
            entries.append({
                "name": pkg["name"],
                "version": str(pkg["version"]),
                "desc": pkg["desc"],
                "category": pkg.get("category", ""),
                "file": outname,
                "size": size,
                "status_ovsb": pkg["status_ovsb"],
                "status_tipos": pkg["status_tipos"],
                "proof_ovsb": pkg["proof_ovsb"],
                "proof_tipos": "Não testado no TipOS.",
                "notes": pkg.get("notes", ""),
            })
            index_lines.append(
                f"{pkg['name']} {pkg['version']} {outname} {size}")
        entries.sort(key=lambda e: e["name"])
        index_lines.sort()
        with open(os.path.join(HERE, "INDEX"), "w") as f:
            f.write("\n".join(index_lines) + "\n")
        render_site(meta, entries)
        print(f"INDEX + docs/index.html gerados ({len(entries)} pacotes)")
        return 0
    os.makedirs(ORRA_DIR, exist_ok=True)
    entries = []
    index_lines = []
    with tempfile.TemporaryDirectory(prefix="ovsb-apps-stage-") as tmp:
        for pkg in meta["packages"]:
            if only and pkg["name"] != only:
                continue
            outname = f"{pkg['name']}-{pkg['version']}.orra"
            if skip_big:
                big = sum(os.path.getsize(f["src"])
                          for f in pkg.get("files", []) if "src" in f)
                if big > 100 * 1024 * 1024:
                    print(f"pula {outname} (fontes somam "
                          f"{big // 1048576} MB, --skip-big)")
                    continue
            e = build_one(pkg, tmp)
            if e is None:
                return 1
            entries.append(e)
            index_lines.append(
                f"{e['name']} {e['version']} {e['file']} {e['size']}")
            print(f"{e['name']} {e['version']} {e['file']} {e['size']} "
                  f"[{e['status_ovsb']}]")
    entries.sort(key=lambda e: e["name"])
    index_lines.sort()
    # Remove .orra órfãos (pacote renomeado/removido do YAML).
    keep = {e["file"] for e in entries}
    for fn in os.listdir(ORRA_DIR):
        if fn.endswith(".orra") and fn not in keep:
            print(f"remove órfão: packages/{fn}")
            os.unlink(os.path.join(ORRA_DIR, fn))
    with open(os.path.join(HERE, "INDEX"), "w") as f:
        f.write("\n".join(index_lines) + "\n")
    render_site(meta, entries)
    print(f"INDEX + docs/index.html gerados ({len(entries)} pacotes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
