# Protocolo

1. Coletar 1.000 GIFs de treino fora da Wikipedia; validar estrutura,
   deduplicar por SHA-256, dividir 790/210 por arquivo.
2. Extrair clusters de 4096 bytes (cabeçalho/rodapé/corpo), mesclar
   com os clusters das outras 16 classes e retreinar MLP e a cascata
   Transformer.
3. Validar em imagens sintéticas: contíguo, fragmentado, cabeçalho
   destruído, truncado e cabeçalho falso.
4. Validar na imagem real FAT32 formatada com os 100 GIFs da
   Wikipedia, em três configurações: estrutura, estrutura com
   remontagem e ML completo com resgate.
5. Rodar Foremost e Scalpel sobre a mesma imagem e comparar todos
   por MD5 contra os originais.
