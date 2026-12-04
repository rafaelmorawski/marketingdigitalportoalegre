---
name: novo-resultado
description: Quando sair o resultado de um concurso da Lotomania. Confere os jogos por grupo, atualiza ledger e ciclo, roda o painel de predição e o pré-registro, e responde ao Rafael com tabela por grupo. Use ao receber 20 dezenas ou quando ele disser que o sorteio saiu.
---
1. Se o Rafael enviou a planilha nova da Caixa, converta-a primeiro (skill `validar-dados`). Depois rode `python3 lab/robo.py`: ele processa os concursos da planilha que ainda não estão no ledger e tenta a API da Caixa (que responde 403 a este ambiente desde dez/2026; ele avisa e segue). Sem planilha: `python3 lab/robo.py --concurso <n> --dezenas "<20>" --data dd/mm/aaaa`. O robô confere as previsões registradas ANTES do sorteio (lente coluna±10, projeções B1–B6) e só registra as do concurso seguinte depois do último resultado conhecido.
2. Se o Rafael enviar nova planilha xlsx da Caixa: `python3 lab/ler_xlsx.py <xlsx> /tmp/x.csv`, converta para latin-1 em `data/Lotomania.csv` e confira contra a API (já bateu 2.987/2.987).
3. Responda em português com: tabela por grupo (melhor, média), ciclo (faltantes antes/depois, repetidas), veredito do painel, e a lente forward. **Sem inventar tendência** a partir de um sorteio. A cada ~20 sorteios, resuma o ledger por grupo (esperado: média 10,0; ~170 sorteios para distinguir grupos).
4. Commit e push na branch designada. Não abrir PR sem pedido.
