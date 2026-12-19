#!/usr/bin/env python3
"""
Gera o livro digital a partir do PDF original.

Saídas (relativas à raiz do repositório):
  paginas/lg/NNN.webp     páginas em alta (telas grandes)
  paginas/sm/NNN.webp     páginas leves (celular)
  paginas/jpg/NNN.jpg     páginas ilustradas em JPG (modo leitura e EPUB/Kindle)
  img/capa.jpg            capa para pré-visualização em redes sociais
  js/livro-data.js        dados do livro (páginas, capítulos, texto acessível)
  leitura.html            versão em texto corrido (leve, compatível com Kindle)
  downloads/*.epub        e-book para enviar ao Kindle

Requisitos: poppler-utils (pdftoppm, pdftotext) e Pillow.
Uso:  python3 scripts/build.py
"""
import html
import json
import os
import re
import shutil
import subprocess
import tempfile
import uuid
import zipfile
from datetime import datetime, timezone

from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(RAIZ, "downloads", "Vozes-Memorias-e-Afetos.pdf")
EPUB = os.path.join(RAIZ, "downloads", "Vozes-Memorias-e-Afetos.epub")

TITULO = "Vozes, Memórias e Afetos"
SUBTITULO = "O Caderno de Escrevivência no Programa Mulheres Mil"
ORGANIZADORA = "Gleice Henriques"
INSTITUICAO = "Instituto Federal do Sudeste de Minas Gerais — Campus São João Nepomuceno"
ANO = "2026"

# Correções pontuais de extração (ordem de palavras trocada no PDF)
CORRECOES = [
    ("sonhos que há muito adormecidos", "sonhos que há muito estavam adormecidos"),
    ("às vezes, estavam temos que deixá-los", "às vezes, temos que deixá-los"),
    ("Comecei a de trabalhar", "Comecei a trabalhar"),
]

RE_CABECALHO = re.compile(r"Vozes, Memórias e Afetos — Programa Mulheres Mil")
RE_PAGINA = re.compile(r"^\s*Page \d+ of \d+\s*$")
RE_NUMERO = re.compile(r"^\s*\d{1,4}\s*$")
RE_CAPITULO = re.compile(r"^\s*CAPÍTULO\s+(\d+)\s*$")


def rodar(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def num_paginas():
    info = rodar("pdfinfo", PDF)
    return int(re.search(r"Pages:\s+(\d+)", info).group(1))


# ---------------------------------------------------------------- imagens

def gerar_imagens(total):
    for d in ("paginas/lg", "paginas/sm", "paginas/jpg", "img"):
        os.makedirs(os.path.join(RAIZ, d), exist_ok=True)
    tmp = tempfile.mkdtemp()
    print("Renderizando páginas do PDF…")
    subprocess.run(["pdftoppm", "-r", "150", "-png", PDF, os.path.join(tmp, "p")], check=True)
    arquivos = sorted(f for f in os.listdir(tmp) if f.endswith(".png"))
    assert len(arquivos) == total, (len(arquivos), total)
    for i, nome in enumerate(arquivos, 1):
        im = Image.open(os.path.join(tmp, nome)).convert("RGB")
        for pasta, largura, q in (("lg", 1240, 80), ("sm", 720, 74)):
            alt = round(im.height * largura / im.width)
            im.resize((largura, alt), Image.LANCZOS).save(
                os.path.join(RAIZ, "paginas", pasta, f"{i:03d}.webp"), "WEBP", quality=q, method=5)
        alt = round(im.height * 1000 / im.width)
        im.resize((1000, alt), Image.LANCZOS).save(
            os.path.join(RAIZ, "paginas", "jpg", f"{i:03d}.jpg"), "JPEG", quality=80, optimize=False, progressive=True)
        if i == 1:
            im.resize((900, round(im.height * 900 / im.width)), Image.LANCZOS).save(
                os.path.join(RAIZ, "img", "capa.jpg"), "JPEG", quality=84, progressive=True)
            ic = im.crop((0, 0, im.width, im.width)).resize((192, 192), Image.LANCZOS)
            ic.save(os.path.join(RAIZ, "img", "icone.png"))
    shutil.rmtree(tmp)


# ---------------------------------------------------------------- texto

def texto_pagina(n):
    return rodar("pdftotext", "-f", str(n), "-l", str(n), "-layout", PDF, "-")


def limpar_linhas(bruto):
    linhas = []
    for ln in bruto.replace("\f", "").split("\n"):
        if RE_CABECALHO.search(ln) or RE_PAGINA.match(ln) or RE_NUMERO.match(ln):
            linhas.append("")
            continue
        linhas.append(ln.rstrip())
    # remove indentação comum
    cheias = [l for l in linhas if l.strip()]
    if cheias:
        ind = min(len(l) - len(l.lstrip()) for l in cheias)
        linhas = [l[ind:] if l.strip() else "" for l in linhas]
    return linhas


def blocos(linhas):
    out, atual = [], []
    for l in linhas:
        if l.strip():
            atual.append(l)
        elif atual:
            out.append(atual)
            atual = []
    if atual:
        out.append(atual)
    return out


def esc(s):
    return html.escape(s, quote=False)


def juntar(linhas):
    txt = ""
    for l in linhas:
        l = re.sub(r"\s{2,}", " ", l.strip())
        if not txt:
            txt = l
        elif txt.endswith("-") and not txt.endswith(" -"):
            txt += l
        else:
            txt += " " + l
    for a, b in CORRECOES:
        txt = txt.replace(a, b)
    return txt


def eh_maiusculo(s):
    letras = [c for c in s if c.isalpha()]
    return len(letras) >= 5 and all(c.isupper() for c in letras)


def tokens_colunas(linha):
    return [(m.start(), m.group()) for m in re.finditer(r"\S+(?: \S+)*", linha)]


def tabela_aldravias(bloco):
    cab = tokens_colunas(bloco[0])
    inicios = [p for p, _ in cab]
    colunas = [[] for _ in cab]
    for l in bloco[1:]:
        for pos, tok in tokens_colunas(l):
            idx = 0
            for i, ini in enumerate(inicios):
                if ini <= pos + 3:
                    idx = i
            if tok.strip("—- "):
                colunas[idx].append(tok.strip())
    partes = ['<div class="aldravias">']
    for (_, titulo), versos in zip(cab, colunas):
        partes.append('<div class="aldravia"><p class="titulo-aldravia">%s</p><p class="verso">%s</p></div>'
                      % (esc(titulo), "<br/>".join(esc(v) for v in versos)))
    partes.append("</div>")
    return "".join(partes)


RE_ROTULO = re.compile(r"^([A-ZÁÂÃÉÊÍÓÔÕÚÇ][^.:]{1,55}):\s")


def paragrafo(txt):
    m = RE_ROTULO.match(txt)
    if m:
        return "<p><strong>%s:</strong> %s</p>" % (esc(m.group(1)), esc(txt[m.end():]))
    return "<p>%s</p>" % esc(txt)


def dividir_prosa(bloco):
    """Quebra um bloco em parágrafos quando uma linha começa com 'Rótulo:' após ponto final."""
    grupos, atual = [], []
    for l in bloco:
        s = l.strip()
        if atual and RE_ROTULO.match(s) and atual[-1].strip().endswith((".", "!", "?", '"', "”")):
            grupos.append(atual)
            atual = []
        atual.append(l)
    if atual:
        grupos.append(atual)
    return grupos


def converter_pagina(bruto):
    """Converte o texto de uma página em uma lista de (tipo, html)."""
    linhas = limpar_linhas(bruto)
    bs = blocos(linhas)
    saida = []
    i = 0
    while i < len(bs):
        b = bs[i]
        primeira = b[0].strip()
        if RE_CAPITULO.match(primeira):
            i += 1
            continue
        if primeira.startswith("Aldravia"):
            if len(b) == 1 and i + 1 < len(bs):
                b = b + bs[i + 1]
                i += 1
            saida.append(("bloco", tabela_aldravias(b)))
        elif (re.match(r"^\d+\.\s", primeira) and eh_maiusculo(" ".join(b))) or \
                (len(b) == 1 and eh_maiusculo(primeira) and len(primeira) < 60):
            saida.append(("bloco", "<h3>%s</h3>" % esc(juntar(b))))
        elif re.match(r"^\d+-\s", primeira):
            q, resto = [], list(b)
            while resto:
                q.append(resto.pop(0))
                if q[-1].strip().endswith("?"):
                    break
            saida.append(("bloco", '<p class="pergunta"><strong>%s</strong><br/>%s</p>'
                          % (esc(juntar(q)), esc(juntar(resto)))))
        elif len(b) >= 2 and max(len(l.strip()) for l in b) <= 75:
            versos = [re.sub(r"\s{2,}", " ", l.strip()) for l in b]
            titulo = ""
            if " — " in versos[0] or versos[0].endswith(")"):
                titulo = '<p class="titulo-poema">%s</p>' % esc(versos.pop(0))
            saida.append(("bloco", titulo + '<p class="verso">%s</p>' % "<br/>".join(esc(v) for v in versos)))
        else:
            for g in dividir_prosa(b):
                saida.append(("prosa", juntar(g)))
        i += 1
    return saida


def texto_simples(bruto):
    linhas = limpar_linhas(bruto)
    return " ".join(re.sub(r"\s{2,}", " ", l.strip()) for l in linhas if l.strip())


# ---------------------------------------------------------------- estrutura

def analisar(total):
    paginas, capitulos = [], []
    for n in range(1, total + 1):
        bruto = texto_pagina(n)
        palavras = len(bruto.split())
        cap = None
        linhas = [l.strip() for l in bruto.split("\n") if l.strip()]
        for k, l in enumerate(linhas):
            m = RE_CAPITULO.match(l)
            if m:
                cap = (int(m.group(1)), linhas[k + 1])
                break
        if cap:
            capitulos.append({"numero": cap[0], "autora": cap[1], "pagina": n})
        tipo = "imagem" if (palavras < 40 or cap) else "texto"
        paginas.append({"n": n, "tipo": tipo, "bruto": bruto,
                        "texto": texto_simples(bruto) if tipo == "texto" else ""})
    return paginas, capitulos


def montar_conteudo(paginas, capitulos):
    """Monta seções: abertura (frente) + 1 seção por capítulo, com blocos HTML."""
    inicio_cap = {c["pagina"]: c for c in capitulos}
    secoes = [{"id": "apresentacao", "titulo": "Apresentação Editorial", "autora": "", "itens": []}]
    for p in paginas:
        n = p["n"]
        if n in inicio_cap:
            c = inicio_cap[n]
            secoes.append({"id": "cap%02d" % c["numero"], "titulo": "Capítulo %02d" % c["numero"],
                           "autora": c["autora"], "itens": [("img", n)]})
            continue
        sec = secoes[-1]
        if n in (1, 4):          # capa e sumário original (o sumário é refeito em texto)
            continue
        if n == 2 or p["tipo"] == "imagem":
            sec["itens"].append(("img", n))
            continue
        for tipo, conteudo in converter_pagina(p["bruto"]):
            if conteudo.startswith("<h3>Apresentação Editorial") or conteudo == "<p>Apresentação Editorial</p>":
                continue
            if tipo == "prosa":
                if conteudo == "Apresentação Editorial":
                    continue
                ant = sec["itens"][-1] if sec["itens"] else None
                if ant and ant[0] == "prosa" and conteudo[:1].islower():
                    sec["itens"][-1] = ("prosa", ant[1] + " " + conteudo, False)
                    continue
                if ant and ant[0] == "prosa" and ant[2] and not ant[1].rstrip().endswith(
                        (".", "!", "?", '"', "”", ")", "…", ":")):
                    sec["itens"][-1] = ("prosa", ant[1] + " " + conteudo, False)
                    continue
                sec["itens"].append(("prosa", conteudo, False))
            else:
                sec["itens"].append(("bloco", conteudo))
        # marca fim de página: prosa só se junta com a da página seguinte
        if sec["itens"] and sec["itens"][-1][0] == "prosa":
            t = sec["itens"][-1]
            sec["itens"][-1] = ("prosa", t[1], True)
        for k, t in enumerate(sec["itens"][:-1]):
            if t[0] == "prosa":
                sec["itens"][k] = ("prosa", t[1], False)
    return secoes


def itens_html(itens, prefixo_img, alt_base):
    out = []
    for it in itens:
        if it[0] == "img":
            out.append('<figure class="pagina-ilustrada"><img src="%s%03d.jpg" alt="%s — página %d do livro"/></figure>'
                       % (prefixo_img, it[1], esc(alt_base), it[1]))
        elif it[0] == "prosa":
            out.append(paragrafo(it[1]))
        else:
            out.append(it[1])
    return "\n".join(out)


# ---------------------------------------------------------------- saídas

def escrever_dados(paginas, capitulos):
    dados = {
        "titulo": TITULO,
        "subtitulo": SUBTITULO,
        "totalPaginas": len(paginas),
        "proporcao": [595.5, 842.25],
        "capitulos": capitulos,
        "textos": [p["texto"] for p in paginas],
    }
    with open(os.path.join(RAIZ, "js", "livro-data.js"), "w", encoding="utf-8") as f:
        f.write("/* Gerado por scripts/build.py — não edite à mão. */\n")
        f.write("window.LIVRO = ")
        json.dump(dados, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")


CSS_LEITURA = """
body{font-family:Georgia,"Times New Roman",serif;line-height:1.6;color:#2b1d14;background:#fffaf2;margin:0;padding:0 1em}
main,header,nav,footer{max-width:40em;margin:0 auto}
h1{font-size:1.9em;line-height:1.2;margin:1em 0 .2em;color:#7a2e12}
h2{font-size:1.5em;margin:2.2em 0 .1em;color:#7a2e12;border-top:2px solid #d9a25b;padding-top:1em}
h2 small{display:block;font-size:.62em;color:#4a6b2f;letter-spacing:.06em;text-transform:uppercase}
h3{font-size:1.05em;letter-spacing:.03em;margin:1.8em 0 .6em;color:#4a6b2f}
p{margin:0 0 1em;text-align:justify}
.verso,.aldravia .verso{text-align:left}
.titulo-poema,.titulo-aldravia{font-weight:bold;margin-bottom:.3em;text-align:left}
.aldravias{overflow:hidden;margin:0 0 1em}
.aldravia{float:left;min-width:9em;margin:0 1.5em 1em 0}
.pergunta{text-align:left}
figure{margin:1.5em 0;text-align:center}
figure img{max-width:100%;height:auto;border:1px solid #e6d5bd}
nav ol{padding-left:1.4em}
nav li{margin:.3em 0}
a{color:#7a2e12}
.topo{padding:1em 0;border-bottom:1px solid #e6d5bd}
footer{font-size:.85em;color:#6b5a4b;border-top:1px solid #e6d5bd;margin-top:3em;padding:1em 0 3em}
"""


def escrever_leitura(secoes, capitulos):
    toc = ['<li><a href="#apresentacao">Apresentação Editorial</a></li>']
    for s in secoes[1:]:
        toc.append('<li><a href="#%s">%s — %s</a></li>' % (s["id"], s["titulo"], esc(s["autora"])))
    corpo = []
    for s in secoes:
        if s["id"] == "apresentacao":
            corpo.append('<section id="apresentacao"><h2>Apresentação Editorial</h2>%s</section>'
                         % itens_html(s["itens"], "paginas/jpg/", TITULO))
        else:
            corpo.append('<section id="%s"><h2><small>%s</small>%s</h2>%s<p><a href="#sumario">↑ Sumário</a></p></section>'
                         % (s["id"], s["titulo"], esc(s["autora"]), itens_html(s["itens"], "paginas/jpg/", s["autora"])))
    doc = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITULO} — modo leitura</title>
<meta name="description" content="{SUBTITULO}. Versão em texto corrido, leve e compatível com Kindle.">
<link rel="icon" href="img/icone.png">
<style>{CSS_LEITURA}</style>
</head>
<body>
<header class="topo"><a href="index.html">← Voltar ao livro folheável</a> · <a href="downloads/Vozes-Memorias-e-Afetos.epub">Baixar EPUB (Kindle)</a> · <a href="downloads/Vozes-Memorias-e-Afetos.pdf">Baixar PDF</a></header>
<main>
<h1>{TITULO}</h1>
<p><em>{SUBTITULO}</em><br>Coletânea de memórias, aldravias, poemas e Árvore da Vida</p>
<p>Organização: {ORGANIZADORA}<br>{INSTITUICAO}<br>Programa Mulheres Mil · Curso FIC Operadora de Computador · {ANO}</p>
<figure class="pagina-ilustrada"><img src="paginas/jpg/001.jpg" alt="Capa do livro {TITULO}"></figure>
<nav id="sumario"><h2>Sumário</h2><ol>{''.join(toc)}</ol></nav>
{''.join(corpo)}
</main>
<footer>{TITULO} · Programa Mulheres Mil · IF Sudeste MG — Campus São João Nepomuceno · {ANO}. Os textos pertencem às suas autoras.</footer>
</body>
</html>
"""
    with open(os.path.join(RAIZ, "leitura.html"), "w", encoding="utf-8") as f:
        f.write(doc)


def xhtml(titulo, corpo):
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="pt-BR" lang="pt-BR">
<head><meta charset="utf-8"/><title>{esc(titulo)}</title><link rel="stylesheet" type="text/css" href="estilo.css"/></head>
<body>
{corpo}
</body>
</html>
"""


CSS_EPUB = """
body{font-family:serif;line-height:1.5}
h1{font-size:1.6em;text-align:center;margin:1.5em 0 .3em}
h2{font-size:1.35em;margin:1em 0 .2em;page-break-before:always}
h2 .rotulo{display:block;font-size:.65em;text-transform:uppercase;letter-spacing:.08em}
h3{font-size:1em;margin:1.4em 0 .5em;text-transform:uppercase}
p{margin:0 0 .8em;text-indent:0;text-align:justify}
.verso{text-align:left}
.titulo-poema,.titulo-aldravia{font-weight:bold;margin:0 0 .2em;text-align:left}
.aldravia{margin:0 0 1em}
.pergunta{text-align:left}
.centro{text-align:center}
figure,.figura{margin:0;padding:0;text-align:center;page-break-inside:avoid}
img{max-width:100%;max-height:95%}
nav ol{list-style:none;padding:0}
"""


def escrever_epub(secoes, capitulos):
    ident = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "https://github.com/lferodrigues/livro"))
    agora = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    arquivos = {}   # nome -> (conteudo bytes, media-type, id, no_spine)
    spine, navitens = [], []

    def add(nome, dados, mt, ident_item, spine_item=False, props=None):
        arquivos[nome] = (dados, mt, ident_item, props)
        if spine_item:
            spine.append(ident_item)

    add("estilo.css", CSS_EPUB.encode(), "text/css", "css")
    imgs_usadas = {1}
    add("capa.xhtml", xhtml(TITULO, '<div class="figura"><img src="img/001.jpg" alt="Capa"/></div>').encode(),
        "application/xhtml+xml", "capa", True)
    rosto = (f'<h1>{TITULO}</h1><p class="centro"><em>{SUBTITULO}</em></p>'
             f'<p class="centro">Coletânea de memórias, aldravias, poemas e Árvore da Vida</p>'
             f'<p class="centro">Organização: {ORGANIZADORA}</p>'
             f'<p class="centro">{INSTITUICAO}<br/>Programa Mulheres Mil · Curso FIC Operadora de Computador<br/>São João Nepomuceno — MG · {ANO}</p>')
    add("rosto.xhtml", xhtml(TITULO, rosto).encode(), "application/xhtml+xml", "rosto", True)
    navitens.append(("rosto.xhtml", "Folha de rosto"))

    for s in secoes:
        for it in s["itens"]:
            if it[0] == "img":
                imgs_usadas.add(it[1])
        if s["id"] == "apresentacao":
            corpo = "<h2>Apresentação Editorial</h2>" + itens_html(s["itens"], "img/", TITULO)
            titulo = "Apresentação Editorial"
        else:
            corpo = ('<h2><span class="rotulo">%s</span>%s</h2>' % (s["titulo"], esc(s["autora"]))
                     + itens_html(s["itens"], "img/", s["autora"]))
            titulo = "%s — %s" % (s["titulo"], s["autora"])
        corpo = corpo.replace('<figure class="pagina-ilustrada">', '<div class="figura">').replace("</figure>", "</div>")
        nome = s["id"] + ".xhtml"
        add(nome, xhtml(titulo, corpo).encode(), "application/xhtml+xml", s["id"], True)
        navitens.append((nome, titulo))

    add("contracapa.xhtml", xhtml("Contracapa", '<div class="figura"><img src="img/%03d.jpg" alt="Contracapa"/></div>'
                                  % len(PAGINAS)).encode(), "application/xhtml+xml", "contracapa", True)
    imgs_usadas.add(len(PAGINAS))

    for n in sorted(imgs_usadas):
        with open(os.path.join(RAIZ, "paginas", "jpg", "%03d.jpg" % n), "rb") as f:
            add("img/%03d.jpg" % n, f.read(), "image/jpeg", "img%03d" % n,
                props="cover-image" if n == 1 else None)

    nav = "<nav epub:type=\"toc\" id=\"toc\"><h1>Sumário</h1><ol>%s</ol></nav>" % "".join(
        '<li><a href="%s">%s</a></li>' % (h, esc(t)) for h, t in navitens)
    nav += ('<nav epub:type="landmarks" hidden="hidden"><ol><li><a epub:type="cover" href="capa.xhtml">Capa</a></li>'
            '<li><a epub:type="bodymatter" href="apresentacao.xhtml">Início</a></li></ol></nav>')
    add("nav.xhtml", xhtml("Sumário", nav).encode(), "application/xhtml+xml", "nav", False, "nav")
    spine.insert(2, "nav")

    ncx_pts = "".join(
        f'<navPoint id="n{i}" playOrder="{i}"><navLabel><text>{esc(t)}</text></navLabel><content src="{h}"/></navPoint>'
        for i, (h, t) in enumerate(navitens, 1))
    ncx = (f'<?xml version="1.0" encoding="utf-8"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">'
           f'<head><meta name="dtb:uid" content="{ident}"/></head><docTitle><text>{TITULO}</text></docTitle>'
           f'<navMap>{ncx_pts}</navMap></ncx>')
    add("toc.ncx", ncx.encode(), "application/x-dtbncx+xml", "ncx")

    manifest = "".join(
        '<item id="%s" href="%s" media-type="%s"%s/>' % (i, nome, mt, (' properties="%s"' % pr) if pr else "")
        for nome, (_, mt, i, pr) in arquivos.items())
    itemrefs = "".join('<itemref idref="%s"/>' % i for i in spine)
    autoras = "".join('<dc:contributor>%s</dc:contributor>' % esc(c["autora"]) for c in capitulos)
    opf = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="pt-BR">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{ident}</dc:identifier>
<dc:title>{TITULO}: {SUBTITULO}</dc:title>
<dc:language>pt-BR</dc:language>
<dc:creator>{ORGANIZADORA} (org.)</dc:creator>
{autoras}
<dc:publisher>{INSTITUICAO} — Programa Mulheres Mil</dc:publisher>
<dc:date>{ANO}</dc:date>
<dc:subject>Escrevivência; Memórias; Aldravias; Programa Mulheres Mil</dc:subject>
<meta property="dcterms:modified">{agora}</meta>
<meta name="cover" content="img001"/>
</metadata>
<manifest>{manifest}</manifest>
<spine toc="ncx">{itemrefs}</spine>
</package>
"""
    container = ('<?xml version="1.0" encoding="utf-8"?><container version="1.0" '
                 'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
                 '<rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>'
                 '</rootfiles></container>')
    with zipfile.ZipFile(EPUB, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)
        for nome, (dados, *_r) in arquivos.items():
            z.writestr("OEBPS/" + nome, dados, compress_type=zipfile.ZIP_DEFLATED)


PAGINAS = []

if __name__ == "__main__":
    import sys
    total = num_paginas()
    if "--sem-imagens" not in sys.argv:
        gerar_imagens(total)
    PAGINAS, CAPS = analisar(total)
    secoes = montar_conteudo(PAGINAS, CAPS)
    escrever_dados(PAGINAS, CAPS)
    escrever_leitura(secoes, CAPS)
    escrever_epub(secoes, CAPS)
    # mantém em JPG apenas as páginas ilustradas usadas no modo leitura e no EPUB
    usadas = {1, total} | {it[1] for s in secoes for it in s["itens"] if it[0] == "img"}
    for nome in os.listdir(os.path.join(RAIZ, "paginas", "jpg")):
        if int(nome[:3]) not in usadas:
            os.remove(os.path.join(RAIZ, "paginas", "jpg", nome))
    print("Pronto: %d páginas, %d capítulos." % (total, len(CAPS)))
