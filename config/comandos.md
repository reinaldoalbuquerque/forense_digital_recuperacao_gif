# Comandos do experimento

Imagem: `image.dd`, FAT32, 4.293.918.720 bytes (4 GiB), cluster de
4096 bytes, offset da regiao de dados 8.388.608 bytes.
MD5 da imagem: `283f6e2819671255385b133823e01ac6`.

## DejaVu Forensics
    python -m dejavu_forensics carve image.dd -o saida_estrutura -t GIF --sem-ml --remontar
    python -m dejavu_forensics carve image.dd -o saida_ml -t GIF --modelos modelos_com_gif --remontar --resgatar

## Foremost 1.5.7 e Scalpel 1.60
Versoes registradas em `resultados/compare_tools.txt`. As regras de
GIF e os tamanhos maximos usados nao foram preservados nos relatorios;
registrar a configuracao exata ao reproduzir.
