# Prêmio puro de seguro de danos a karts de aluguel: código dos métodos

Código do artigo *"Prêmio Puro de um Seguro de Danos a Karts de Aluguel sob Escassez de Dados: Modelo Coletivo Bayesiano, Severidade Empírica e Efeito da Franquia"*.

**Os dados reais do kartódromo não são publicados** (confidencialidade da operação). Este repositório traz apenas os métodos, um conjunto de dados **sintético** para demonstração e um modelo de arquivo para você usar seus próprios dados. Com os dados sintéticos, os números **não** reproduzem os do artigo; servem para executar e entender o código.

## Métodos implementados (`src/premio_puro.py`)

- **Incidente**: registros do mesmo kart e dia formam um único incidente, com custo = peças + mão de obra por reparo.
- **Frequência**: Poisson com taxa por volta; posteriori Gama(N + 0,5; V) com priori de Jeffreys; V = baterias × voltas por bateria.
- **Erro na exposição**: número de baterias B lognormal (mediana informada, coeficiente de variação configurável).
- **Severidade**: bootstrap empírico dos custos dos incidentes; ajustes lognormal, gama e Weibull (AIC e Kolmogorov-Smirnov) para comparação.
- **Prêmio puro com franquia por incidente**: P(d) = λ · E[(X − d)+], com intervalo de 95% por simulação; razão de eliminação de perda (LER) e proporção de incidentes pagos.
- **Perda anual da frota**: Poisson composto por Monte Carlo (média e percentis).
- **Validação fora do tempo** (preditiva Gama-Poisson/Binomial Negativa), **testes de dispersão** (por kart e por semana) e **sensibilidade** (mão de obra, preços das peças, exposição, erro na exposição).

## Como usar

```bash
pip install -r requirements.txt
cd src
python gerar_dados_sinteticos.py          # opcional: recria o exemplo
python run_analysis.py                    # roda com data/exemplo_sintetico.csv
python run_analysis.py --dados ../data/meus_dados.csv --config ../config.json
```

**Formato dos dados** (`data/modelo_dados.csv`): `kart`, `data` (AAAA-MM-DD), `descricao`, `custo_peca` (R$; 0 quando só há mão de obra).

**Parâmetros** (`config.json`): baterias por semana, semanas observadas, karts por bateria, voltas por kart, CV do erro na exposição, mão de obra por reparo, franquias, número de karts da frota, datas da janela de observação e de corte da validação. Os valores fornecidos são **ilustrativos**.

Saídas em `results/`: `resultados.json`, `premio_por_franquia.csv` e `figura_resultados.png`. As sementes são fixas.

## Limitações

O modelo supõe exposição uniforme entre karts, taxa constante no período (verificada pela validação fora do tempo) e custos dos incidentes representados pela amostra. Os resultados dependem integralmente dos dados e dos parâmetros de exposição informados.

## Licença

Código: MIT (`LICENSE`). Dados sintéticos: CC0.
