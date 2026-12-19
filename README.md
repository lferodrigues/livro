# Vozes, Memórias e Afetos — livro digital

**O Caderno de Escrevivência no Programa Mulheres Mil**
Coletânea de memoriais, aldravias, poemas e Árvores da Vida

Livro digital folheável dos Trabalhos de Conclusão de Curso das alunas do curso **FIC Operadora de Computador**, do **Programa Mulheres Mil**, em cooperação com o **Instituto Federal do Sudeste de Minas Gerais — Campus São João Nepomuceno** (2026).

São 20 capítulos escritos pelas próprias alunas, com memoriais de vida, aldravias, slams, escrevivências e a Árvore da Vida de cada uma. O material foi produzido nas disciplinas de Mapa da Vida e Editores de Texto, com organização da professora **Gleice Henriques**.

---

## O que o site faz

- **Livro folheável**: as páginas viram como num livro de verdade. Dá para clicar, arrastar o canto da página, usar as setas do teclado ou deslizar o dedo no celular.
- **Responsivo**: no computador o livro abre em páginas duplas; no celular e no tablet em pé aparece uma página por vez. Se você girar o aparelho, o livro se ajusta.
- **Sumário** com os 20 capítulos e o nome de cada autora, para pular direto para qualquer capítulo.
- **Lupa** para ampliar a página e ler os detalhes das Árvores da Vida.
- **Link para página**: o endereço muda conforme a leitura (`#pagina=15`), então dá para compartilhar uma página específica. O site também lembra onde você parou.
- **Modo leitura** (`leitura.html`): o livro inteiro em texto corrido, leve e acessível para leitores de tela. Funciona até no navegador do Kindle.
- **Kindle**: o arquivo `downloads/Vozes-Memorias-e-Afetos.epub` traz texto ajustável, as ilustrações de abertura dos capítulos e o sumário navegável. Ele passou no EPUBCheck sem erros.
- **PDF original** disponível para download.

### Como mandar o livro para o Kindle

1. No site, abra **Baixar · Kindle** e baixe o **EPUB**.
2. Acesse [amazon.com.br/sendtokindle](https://www.amazon.com.br/sendtokindle) e envie o arquivo. Pelo celular, use o app Kindle em *Compartilhar → Kindle*.
3. Outra opção é mandar o EPUB por e-mail para o endereço do seu Kindle, que aparece em *Configurações → Sua conta*.

Quem abrir o site direto no navegador de um Kindle de tinta eletrônica vai para o modo leitura automaticamente.

---

## Estrutura do projeto

```
├── index.html                  # livro folheável
├── leitura.html                # versão em texto (gerada pelo script)
├── css/style.css               # visual do site
├── js/
│   ├── app.js                  # navegação, sumário, lupa, teclado, responsividade
│   ├── livro-data.js           # capítulos e texto das páginas (gerado)
│   └── vendor/page-flip.browser.js   # StPageFlip 2.0.7 (licença MIT)
├── paginas/
│   ├── lg/NNN.webp             # páginas em alta resolução (telas grandes)
│   ├── sm/NNN.webp             # páginas leves (celular)
│   └── jpg/NNN.jpg             # páginas ilustradas para o modo leitura e o EPUB
├── downloads/
│   ├── Vozes-Memorias-e-Afetos.pdf    # PDF original (fonte de tudo)
│   └── Vozes-Memorias-e-Afetos.epub   # e-book para Kindle (gerado)
├── img/                        # capa para redes sociais e ícone
├── scripts/build.py            # gera páginas, texto, modo leitura e EPUB a partir do PDF
└── vercel.json                 # configuração de publicação
```

## Publicar na Vercel

O site é estático: não precisa de build nem de dependências.

1. Em [vercel.com](https://vercel.com), clique em **Add New → Project** e importe este repositório.
2. Em **Framework Preset** escolha **Other**. Deixe *Build Command* e *Output Directory* em branco.
3. Clique em **Deploy**. A cada novo push na `main` a Vercel publica de novo sozinha.

Para testar no seu computador, rode na pasta do projeto:

```bash
python3 -m http.server 8000
# e abra http://localhost:8000
```

## Atualizar o livro com um PDF novo

Se o PDF mudar (correção de texto, capítulo novo etc.):

1. Substitua `downloads/Vozes-Memorias-e-Afetos.pdf` pelo PDF novo, com o mesmo nome.
2. Instale as ferramentas (uma vez só):
   ```bash
   # Ubuntu/Debian
   sudo apt install poppler-utils
   pip install pillow
   ```
3. Gere tudo de novo:
   ```bash
   python3 scripts/build.py
   ```
4. Faça o commit e o push. A Vercel publica a nova versão.

O script descobre sozinho os capítulos (pelas páginas com "CAPÍTULO NN") e o número de páginas. Correções pontuais de texto extraído ficam na lista `CORRECOES`, no começo de `scripts/build.py`.

## Tecnologias

HTML, CSS e JavaScript puros, com [StPageFlip](https://github.com/Nodlik/StPageFlip) para a virada de página. As páginas vêm do PDF convertido em imagens WebP (`pdftoppm` + Pillow), e o texto é extraído com `pdftotext`.

## Créditos

- **Autoras**: Cláudia de Freitas Medina Oliveira, Esther Carlotto Pinto, Carmen Lúcia Gouvêa Knop, Josélia do Nascimento Cacheiro, Rosilene da Silva Alves, Adriana Aparecida Alves Dutra, Camila Aparecida Pires, Carla Helena Pereira da Silva Santos, Driely Albertoni, Elisangela de Paula Cestaro, Geuza Peres, Isabela Alves da Silveira, Ketley Iasmym, Magali de Fátima André, Olga Sueli Ferreira da Silva, Rosângela Maria Passi Gomes, Síntia Rocha, Maria Terezinha Gomes da Silva (Teresa Gomes), Terezinha Aparecida Nogueira e Vanusa Souza Carvalho Lagos.
- **Organização**: Prof.ª Gleice Henriques
- **Realização**: Programa Mulheres Mil · Curso FIC Operadora de Computador · IF Sudeste MG — Campus São João Nepomuceno
- **Versão digital**: Luís Felipe Rodrigues

Os textos e as ilustrações pertencem às suas autoras. O código do site pode ser reaproveitado em outros projetos educativos. A biblioteca StPageFlip é distribuída sob a licença MIT (`js/vendor/page-flip.LICENSE`).
