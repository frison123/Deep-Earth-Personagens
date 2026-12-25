# Deep Earth — Personagens e equipamentos

Cópia de edição de Alan Bruno Frizon. Origem: `frison123/Deep-Earth`, branch `online-development-copy`, revisão `a82dba4fd61237c0771bd3131519bff0869cdafd`.

## Estrutura

- `src/main/assets/game/art/9185/`: 51 arquivos de malha originais, separados pelo nome de classe e sexo.
- `src/main/assets/game/art/9165/`, `9171/`, `9184/`: texturas originais de rosto, cabelo e roupa nas revisões respectivas.
- `art-source/character-bases/`: dois corpos-base de autoria (masculino e feminino), perfis DNA para 12 variantes e resultados de validação. São candidatos de edição; não substituem os personagens do cliente.
- `scripts/`: ferramentas de geração, exportação, roupa e retarget.
- `docs/INVENTARIO-PERSONAGENS.json`: origem, destino, SHA Git e tamanho dos 147 arquivos catalogados.

## Variantes da pasta 9185

| Classe (identificador original) | Feminino | Masculino |
|---|---:|---:|
| archer | 4 | 4 |
| knight | 5 | 5 |
| mage | 4 | 4 |
| necromancer | 5 | 7 |
| ninja | 3 | 4 |
| shaman | 4 | 4 |

Os números são arquivos de malha, não personagens completos independentes. As variantes Warrior e Sura não aparecem com esse nome em 9185; suas texturas estão nas versões anteriores e os GLB nativos estão na exportação original listada abaixo.

## Exportação nativa com rig e animações — pacote separado

[Exportação do GitHub Actions (download autenticado)](https://github.com/frison123/Deep-Earth/actions/runs/50190754385/artifacts/17178953043) — revisão `08afb89ac5939bd33f6c126ef61fc8d58568ed10`. Expiração informada: 2027-01-01 UTC. O pacote tem 765 entradas, incluindo oito GLB nativos e 284 modelos de equipamento. Os oito GLB foram lidos e validados contra o SHA-256 do manifesto da exportação:

| GLB | Ossos/joints | Animações |
|---|---:|---:|
| assasin_female.glb | 79 | 154 |
| assasin_male.glb | 90 | 154 |
| shaman_female.glb | 93 | 123 |
| shaman_male.glb | 100 | 124 |
| sura_female.glb | 102 | 109 |
| sura_male.glb | 89 | 109 |
| warrior_female.glb | 84 | 140 |
| warrior_male.glb | 76 | 140 |

Esses oito GLB e os 284 equipamentos ainda não estão publicados como arquivos desta branch. A própria exportação distingue variantes procedurais das oito malhas nativas; não comprova 12 GLB independentes. Para evitar perder a referência, baixe o pacote antes da expiração. Preserve rig, animações, escala e nomes de ossos; confira as condições dos recursos de terceiros antes da redistribuição pública.
