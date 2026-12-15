# Validacao RAW sintetica - GIF (sem ML)

| Cenario | Plantados | Exatos | Recuperados | FP | Imagem MB | Tempo s | MB/s |
|---|---:|---:|---:|---:|---:|---:|---:|
| teste_contiguo | 210 | 210/210 | 210 | 0 | 187.4 | 4.16 | 45.1 |
| teste_fragmentado | 60 | 60/60 | 120 | 0 | 88.0 | 35.85 | 2.5 |
| teste_cabecalho_destruido | 60 | 0/0 | 0 | 0 | 80.7 | 0.07 | 1234.6 |
| teste_truncado | 40 | 0/0 | 0 | 0 | 19.4 | 0.06 | 315.0 |
| externo_contiguo | 5 | 5/5 | 5 | 0 | 5.2 | 0.03 | 200.0 |
| externo_fragmentado | 5 | 5/5 | 10 | 0 | 5.3 | 1.72 | 3.1 |
| externo_cabecalho_destruido | 5 | 0/0 | 0 | 0 | 5.2 | 0.0 | 1212.6 |
| externo_truncado | 5 | 0/0 | 0 | 0 | 3.2 | 0.01 | 297.0 |

## Leitura

- Contiguo: 210/210 do conjunto de teste e 5/5 externos, byte a byte, 0 FP.
- Fragmentado em 2 pedacos com outro GIF integro no meio: 60/60 e 5/5,
  byte a byte, 0 FP. A primeira rodada deu 43/60 com 17 FP: a gramatica de
  blocos do GIF fechava por acaso atravessando o arquivo vizinho. Correcao:
  assinatura interna em limite de cluster dispara validacao estrita do LZW
  (`formats.gif_estrito`), que rejeitou os 17 montados errados e aceitou
  os 210 legitimos e os 5 externos. A remontagem tambem exige LZW valido.
- Cabecalho destruido: 0/60 e 0/5, como esperado sem ML. E o cenario que
  o modelo de corpo retreinado precisa atacar; estrutura sozinha nao tem
  assinatura para procurar.
- Truncado e cabecalho falso: nenhum recuperado, 0 FP.
- Custo: contiguo a ~45 MB/s; fragmentado a ~2,5 MB/s por causa da
  validacao LZW em Python puro nos candidatos suspeitos/remontados.
