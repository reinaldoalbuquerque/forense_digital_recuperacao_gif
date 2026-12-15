# Validacao image.dd FAT32 real (4 GiB, cluster 4096)

Verdade: 100 GIFs da pasta Mestrado > Gif (MD5 do Drive).

| Config | Exatos | Recuperados | FP | FP/GB | Tempo s | MB/s |
|---|---:|---:|---:|---:|---:|---:|
| estrutura | 98/100 | 100 | 2 | 0.47 | 11.7 | 365.6 |

## Faltando em estrutura (2)

- 014-studio-radio-internet.gif
- 088-dooranimation1.gif
| estrutura_remontar | 98/100 | 100 | 2 | 0.47 | 11.2 | 382.0 |

## Faltando em estrutura_remontar (2)

- 014-studio-radio-internet.gif
- 088-dooranimation1.gif
| ml_completo | 98/100 | 100 | 2 | 0.47 | 15.7 | 273.7 |

## Faltando em ml_completo (2)

- 014-studio-radio-internet.gif
- 088-dooranimation1.gif

## Diagnostico dos 2 divergentes

Os 100 candidatos sao os 100 GIFs; nenhum falso-positivo real.
98 voltaram byte a byte iguais aos arquivos do Drive. Os 2 restantes
voltaram como GIF completo e estritamente valido (LZW conferido),
mas os originais do Drive tem bytes apos o trailer 0x3B:

- 014-studio-radio-internet.gif: 992.356 bytes no Drive, GIF termina
  em 990.613; os 1.743 bytes finais sao zeros de preenchimento.
- 088-dooranimation1.gif: 12.297 bytes no Drive, GIF termina em
  9.492; ha 2.805 bytes apos o trailer.

Ou seja: recuperacao semantica 100/100, byte-exata 98/100 contra os
arquivos do Drive. As tres configuracoes empataram porque nesta
imagem os arquivos estao contiguos e com cabecalho integro: remontagem
e resgate nao tiveram candidatos. O ganho do ML aparece nos cenarios
de cabecalho destruido/fragmentacao, nao aqui.
