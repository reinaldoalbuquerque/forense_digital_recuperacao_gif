# Recuperação de GIFs de partição FAT32 formatada por data carving

**Universidade de Pernambuco (UPE) — PPGEC**

Experimento de recuperação de arquivos GIF de uma partição FAT32
formatada, comparando Foremost, Scalpel e DejaVu Forensics com uma
classe GIF nativa e modelos de machine learning retreinados (MLP +
Transformer de bytes em cascata). Estrutura do repositório inspirada
em [JotavioS/recuperacao-dados-formatados](https://github.com/JotavioS/recuperacao-dados-formatados),
que fez o experimento análogo com PDFs.

## Resultados — imagem real FAT32 (4 GiB, 100 GIFs)

| Métrica | Foremost 1.5.7 | Scalpel 1.60 | DejaVu (estrutura) | DejaVu (ML) |
| --- | ---: | ---: | ---: | ---: |
| Originais únicos | 100 | 100 | 100 | 100 |
| Extraídos | 101 | 101 | 100 | 100 |
| Correspondências MD5 exatas | 9 | 9 | **98** | **98** |
| Recuperação integral | 9,0% | 9,0% | **98,0%** | **98,0%** |
| Ausentes por hash | 91 | 91 | 2 | 2 |
| Sem correspondência | 92 | 92 | 2 | 2 |
| Duplicados | 0 | 0 | 0 | 0 |

Os 2 arquivos do DejaVu sem correspondência de hash são GIFs
completos e válidos: os originais `014-studio-radio-internet.gif` e
`088-dooranimation1.gif` têm bytes após o trailer do GIF (1.743 e
2.805 bytes), então o MD5 do original não corresponde ao GIF
recuperado, que é o prefixo exato. Contando GIFs completos, o DejaVu
recuperou **100/100**.

Nesta imagem os arquivos estavam contíguos e com cabeçalho intacto,
por isso estrutura e ML empataram: a vantagem sobre Foremost/Scalpel
vem do parser estrutural do GIF com validação LZW estrita, não do ML.
O byte de fim do GIF (`;`, 0x3B) aparece dentro dos dados
comprimidos, o que quebra o carving clássico por assinatura
cabeçalho/rodapé. As configurações exatas de Foremost/Scalpel não
foram preservadas; ver `config/comandos.md`.

## Onde o ML aparece

- Cabeçalho destruído (sintético, 60 GIFs): sem ML, 0; com o modelo
  de corpo, cobertura mediana de **91,3%** dos bytes, sem peças fora
  dos arquivos plantados. A junção dos fragmentos é o gargalo atual.
- Fragmentado em 2 pedaços (sintético): **60/60** byte a byte com
  remontagem validada por estrutura + LZW estrito.
- Contíguo (sintético, conjunto de teste): **210/210** byte a byte.
- F1 da classe GIF na cascata MLP → cascata com Transformer:
  cabeçalho 87,2% → 92,2%; rodapé 76,5% → 80,5%; corpo 84,3% → 85,1%.

## Protocolo experimental

- Amostra de treino: 1.000 GIFs fora da Wikipedia (700 animados do
  TGIF, CVPR 2016, uso acadêmico não comercial; 300 estáticos/pequenos
  do Internet Archive), dividida por arquivo em 790 treino / 210
  teste. Manifesto de fontes em `evidencias/`.
- Validação externa: 100 GIFs da Wikipedia, nunca usados no treino,
  gravados numa partição FAT32 de 4 GiB (cluster de 4096 bytes) e
  formatada; imagem `image.dd` com MD5
  `283f6e2819671255385b133823e01ac6`.
- Comparação por hash MD5 contra os originais; manifestos em
  `hashes/`, métricas em `resultados/metricas.csv`.
- Comandos em `config/comandos.md`; scripts em `scripts/`.

## Escopo e acesso

A imagem bruta de 4 GiB, o corpus de GIFs e os arquivos recuperados
não estão neste repositório. Os manifestos de hashes e de fontes
preservam as referências para verificação. A amostra TGIF é de uso
acadêmico não comercial (Li et al., CVPR 2016); os GIFs de validação
são da Wikipedia/Wikimedia, sob suas licenças originais.

## Limitações

Uma imagem, um formato, arquivos contíguos com cabeçalho intacto na
imagem real: o experimento não mede sozinho o ganho do ML, que foi
medido nos cenários sintéticos de cabeçalho destruído e fragmentação.
Validação ampliada com imagens mistas e histórico de uso está
planejada. A junção de fragmentos do resgate sem cabeçalho ainda não
está implementada.
