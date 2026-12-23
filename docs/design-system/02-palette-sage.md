# 02 — Paleta Sage Clientix

> **Source of truth:** `app/design/lib/tokens.ts` → `PALETTES.sage`; aplicada ao produto em `app/globals.css`.

## Direção visual

A paleta mantém a identidade verde da Clientix e adota os cinzas esverdeados das referências enviadas. Os temas claro e escuro foram calibrados separadamente. A referência foi mantida nos fundos, superfícies, neutros e no verde menta do foco; os verdes usados como texto, contorno e fundo de botão foram ajustados para preservar legibilidade.

## Acento verde

| Stop | Hex | Uso |
|------|-----|-----|
| 50 | `#f0f7f2` | Tom quase branco para detalhes suaves |
| 100 | `#deeee3` | `accent-soft` no tema claro |
| 200 | `#bedbc7` | Superfície suave e seleção |
| 300 | `#94c2a4` | Verde claro, fundos e estados suaves |
| 400 | `#6cab83` | Verde menta; foco no tema escuro |
| 500 | `#4e946a` | Anel e contorno no tema claro (contraste mínimo de 3:1) |
| 600 | `#3c7955` | Ação principal no tema claro |
| 700 | `#326045` | Hover e estado pressionado |
| 800 | `#2b4e39` | Verde profundo para detalhes |
| 900 | `#274130` | Fundo de detalhe escuro |
| 950 | `#112017` | Texto da seleção e contraste máximo |

O verde `#47a573` da referência tem contraste abaixo de 3:1 contra os fundos claros. O stop de contorno claro foi ajustado para `#4e946a`, próximo visualmente e acima do piso de contraste. No tema claro, o preenchimento principal `#3c7955` usa texto branco; no escuro, `#4e946a` usa texto escuro e o tom profundo `#274130` marca superfícies selecionadas.

## Neutros e superfícies — tema claro

| Stop | Hex | Uso |
|------|-----|-----|
| 50 | `#f4f5f0` | Fundo da página |
| 100 | `#eaece4` | Navegação, áreas selecionadas e superfícies elevadas |
| 200 | `#d8dbd1` | Bordas e divisores |
| 300 | `#c4c8c1` | Bordas mais fortes |
| 400 | `#9ba49b` | Ícones e estados desabilitados |
| 500 | `#737c75` | Texto auxiliar |
| 600 | `#5d655f` | Texto secundário |
| 700 | `#424b45` | Texto de apoio com mais contraste |
| 800 | `#2f3731` | Texto de alta hierarquia |
| 900 | `#242a26` | Texto principal |
| 950 | `#121714` | Contraste máximo |

| Token | Hex |
|-------|-----|
| `bg` | `#f4f5f0` |
| `surface` | `#f7f8f4` |
| `surface-elevated` | `#eaece4` |
| `text` | `#242a26` |
| `text-muted` | `#5d655f` |
| `border` | `#d8dbd1` |

## Neutros e superfícies — tema escuro

| Stop | Hex | Uso |
|------|-----|-----|
| 50 | `#ebf0ec` | Texto principal |
| 100 | `#c5d0c8` | Texto de apoio com mais contraste |
| 200 | `#9ba89f` | Texto secundário |
| 300 | `#75827a` | Texto auxiliar |
| 400 | `#59665d` | Placeholder e ícone discreto |
| 500 | `#424e47` | Estado desabilitado |
| 600 | `#2e3a34` | Bordas |
| 700 | `#242d28` | Superfície elevada escura |
| 800 | `#1d2321` | Cartões e campos |
| 900 | `#121714` | Fundo da página |
| 950 | `#0d110f` | Fundo decorativo profundo |

| Token | Hex |
|-------|-----|
| `bg` | `#121714` |
| `surface` | `#1b211e` |
| `surface-elevated` | `#1d2321` |
| `text` | `#ebf0ec` |
| `text-muted` | `#9ba89f` |
| `border` | `#2e3a34` |

## Estados

Os estados funcionais continuam independentes do acento da marca.

| Estado | Claro | Escuro |
|--------|-------|--------|
| `success` | `#5a8a5f` | `#82a077` |
| `warning` | `#966102` | `#d09455` |
| `error` | `#a94a3c` | `#c87263` |
| `info` | `#4a7a93` | `#7da9bf` |

## Contraste

- Texto principal e auxiliar: pelo menos 4,5:1 contra as três superfícies do tema.
- Borda de campo e anel de foco: pelo menos 3:1.
- Tema claro: texto branco sobre `#3c7955`, com contraste superior a 4,5:1.
- Tema escuro: texto escuro sobre `#4e946a`; o foco usa `#6cab83` e a superfície selecionada usa `#274130`.

Não usar a cor isoladamente para explicar estados: combine-a com rótulo, ícone ou forma. A cor da instalação/revendedor continua podendo substituir os tokens de ação por meio da marca configurada no produto.
