# Mega-Sena — base de conhecimento do histórico (C1 a C3093)

- `MegaSena_Base_Conhecimento_C3093.txt`: o arquivo para a base de conhecimento de um Projeto no Claude.
  Traz dados e qualidade, constantes exatas, frequências por era, atrasos e ciclos, a estrutura comparada
  com a teoria exata, testes de aleatoriedade, backtests fora da amostra, prêmios e popularidade dos
  apostadores, o registro de hipóteses (MS-H01 a MS-H17), as diretrizes, um pré-registro e o histórico completo.
- `auditoria_C3093.txt`: resultado da auditoria independente (86 de 86 itens conferem).
- `scripts/`: o código que gerou tudo (Python 3, pandas, numpy, scipy, statsmodels, openpyxl).

## Como regenerar (a partir da planilha `Mega-Sena.xlsx`, aba "MEGA SENA")

Rode de dentro desta pasta. A planilha não vai para o repositório.

```bash
mkdir -p out
python3 -I scripts/load_validate.py Mega-Sena.xlsx out            # leitura e checagens -> out/raw_parsed.pkl
python3 -I scripts/clean_profile.py out/raw_parsed.pkl out        # -> out/clean.pkl e out/clean.csv
python3 -I scripts/space.py out/theory_dists.json                 # enumera as 50.063.860 combinações (cache ~300 MB em cache/)
python3 -I scripts/analise_dezenas.py out/clean.pkl out/res_dezenas.json
python3 -I scripts/analise_estrutura.py out/clean.pkl out/theory_dists.json out/res_estrutura.json
python3 -I scripts/placebo_mc.py out/clean.pkl out/res_placebo.json 2000
python3 -I scripts/backtest.py out/clean.pkl out/res_backtest.json 400
python3 -I scripts/robustez_era2.py out/clean.pkl out/res_robustez.json
python3 -I scripts/premios.py out/clean.pkl out/res_premios.json
python3 -I scripts/complementos.py out/res_premios.json out/res_robustez.json out/res_complementos.json out/clean.pkl
python3 -I scripts/teste_ciclo.py out/clean.pkl out/res_ciclo.json
python3 -I scripts/filtros.py out/clean.pkl out/res_filtros.json
python3 -I scripts/writer.py out MegaSena_Base_Conhecimento_C3093.txt
python3 -I scripts/auditoria.py Mega-Sena.xlsx MegaSena_Base_Conhecimento_C3093.txt out/auditoria.txt
python3 -I scripts/writer.py out MegaSena_Base_Conhecimento_C3093.txt   # 2ª passada: grava o resultado da auditoria no Apêndice C
```

Placebos e backtests usam sementes fixas (Apêndice C do TXT), então o resultado se repete.
