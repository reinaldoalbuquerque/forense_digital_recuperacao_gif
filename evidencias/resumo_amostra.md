# Amostras GIF preparadas

- Recebidos: 1000
- Validos e unicos: 1000 (treino 790, teste 210, divisao por arquivo via hash)
- Rejeitados: nenhum
- Versoes: {'GIF89a': 928, 'GIF87a': 72}
- Animados: 850 | estaticos: 150 | com transparencia: 620 | entrelacados: 30
- Faixas de tamanho: {'>64 clusters': 691, '<1 cluster': 100, '1-4 clusters': 100, '4-16 clusters': 100, '16-64 clusters': 9}
- Clusters estimados para o corpus: {'head': 1000, 'foot': 1000, 'body': 2420}

## Lacunas

- nenhuma

Proximo passo: juntar `treino/` (e so ele) a base autoral ou aos
clusters das outras classes, remontar com `base` e retreinar;
`teste/` fica fora do treino para a validacao em imagem RAW.
