# 🇭🇺 Fluminense x Botafogo ⭐ — Painel Comparativo do Clássico Vovô

🔗 **Acesse o painel ao vivo:** [thiagocopado.github.io/Fluminense-x-Botafogo](https://thiagocopado.github.io/Fluminense-x-Botafogo/)

## 📖 Sobre o projeto

Este projeto é um levantamento histórico e estatístico do **Clássico Vovô** (Fluminense x Botafogo), desenvolvido e atualizado por mim (**Thiago Copado**).

A base de dados vem sendo construída e compilada **desde 2019**, reunindo números de diversas fontes esportivas, veículos de imprensa, arquivos históricos e registros oficiais — todos conferidos e cruzados manualmente ao longo do tempo. O projeto segue em **atualização contínua**, mantido por mim com o auxílio da **API da ESPN**, acompanhando novas temporadas, marcas e competições.

---

## 📊 O que o painel oferece

- **Índice Ponderado Interativo:** calcula uma pontuação de 0 a 100 para cada clube com base em 4 pilares, permitindo ajustar pesos ou testar perfis prontos.
- **Títulos (Profissional e Base):** conquistas nacionais, internacionais, estaduais, turnos, títulos em estádios e categorias Sub-20 e Sub-17, com detalhamento por ano.
- **Clássico Vovô:** retrospecto geral e filtros por competição e estádio (Carioca, Brasileirão, Maracanã e Engenhão), últimos confrontos, recordes e decisões diretas.
- **Competições & Rankings:** histórico no Brasileirão (incluindo Pontos Corridos), Libertadores, Copa do Brasil, Sul-Americana + Copa CONMEBOL e gráficos interativos de evolução nos rankings da CONMEBOL e da CBF.
- **Público, Torcida & Seleção:** recordes e médias anuais de público, sócios-torcedores, redes sociais, finanças, transferências e atletas cedidos à Seleção Brasileira.
- **Resumo compartilhável:** geração de resumo em imagem (`.png`), texto para WhatsApp e arquivo `.txt`.

---

## ⚙️ Atualização dos dados

O painel funciona em modelo híbrido:
- **Atualização automática:** o script `atualizar.py`, executado via **GitHub Actions**, consulta a API da ESPN para somar automaticamente novos resultados profissionais (Brasileirão, Libertadores, Copa do Brasil e Clássico Vovô) no arquivo `dados.json`.
- **Curadoria contínua:** dados históricos, categorias de base, rankings, públicos, finanças e revisões de critérios são verificados e atualizados diretamente no `dados.json`.

---

## 📁 Estrutura do repositório

- `index.html` — Interface completa do painel interativo (HTML, CSS e JavaScript puro).
- `dados.json` — Base de dados estruturada com todos os quesitos, recortes, decisões e séries históricas.
- `atualizar.py` — Script em Python responsável pela coleta e atualização automática de jogos via API da ESPN.
- `.github/` — Workflow do GitHub Actions para execução agendada da atualização.

---

## 📚 Principais fontes consultadas

Sites oficiais dos clubes, CBF, CONMEBOL, ESPN API, ge, oGol, RSSSF Brasil, Futebol em Números, O Dia, Terra, Poder360 e Wikipédia (com conferência cruzada dos registros históricos).
