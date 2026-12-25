# Deep Earth DE102 — corpos-base originais

**Candidatos de autoria, não utilizados no cliente publicado.** Criados por geometria procedural original, sem extrair ou copiar personagens externos. A proposta atende à arquitetura corpo → roupas independentes: uma superfície corporal contínua e neutra, esqueleto e DNA próprios; os trajes são objetos separados que compartilham o rig. O acabamento artístico, rosto individual, cabelo, materiais da pele e retarget das animações são etapas posteriores.

## Arquivos

- `deep-earth-base-male.glb` / `deep-earth-base-female.glb`: candidatos editáveis no Blender (File → Import → glTF 2.0), 7.002 vértices de autoria, 14.000 triângulos por corpo. A contagem exportada pode variar devido às costuras UV.
- `validation.json`: resultados locais de topologia, skinning, morphs e encaixe da peça de teste independente.
- `class-profiles.json`: 12 perfis DNA iniciais propostos (6 classes × 2 variantes), referenciando as duas bases em vez de duplicar malhas; ainda não usados no jogo.
- `scripts/build_character_bases.py`: fonte completa e reprodutível para gerar os dois corpos, incluindo arquivos .blend, pesos, rig e Shape Keys.
- `scripts/fit_character_garment.py`: ferramenta para ajustar roupas novas ou autorizadas e transferir seus pesos e morphs.
- `scripts/test_character_body_pipeline.py`: QA real no Blender.

Os modelos são manequins anatômicos técnicos, sem detalhes íntimos explícitos. Os 26 Shape Keys são pares positivo/negativo de 13 controles como busto/peitoral, glúteos, cintura, quadril, coxa, panturrilha, abdômen, musculatura, tórax, ombros, braços, pernas e cabeça. O nome segue `DE_<controle>_pos` / `DE_<controle>_neg`. O rosto ainda é um volume genérico; olhos, lábios, rig facial, mãos articuladas individualmente e texturização definitiva precisam de autoria específica. O controle de altura deve usar rig/escala conforme DNA, não deformar permanentemente o modelo.

## Gerar os arquivos .blend

Blender 4.3.2, a partir da raiz do repositório:

```sh
blender -b -t 2 --python-exit-code 1 --python scripts/build_character_bases.py -- --out ./build/de102-bases
blender -b -t 2 --python-exit-code 1 --python scripts/test_character_body_pipeline.py -- --dir ./build/de102-bases
```

Para a superfície original de alta densidade em vez da versão de 14.000 triângulos:
```sh
blender -b -t 2 --python-exit-code 1 --python scripts/build_character_bases.py -- --out ./build/de102-high --triangles 0
```
A topologia é triangulada e fechada, com UV técnico automático. Não é atlas de pele final nem retopologia de escultura AAA. Alterar topologia exige gerar novos vínculos de roupa. Os arquivos .blend ficam no diretório escolhido; não são duplicados no repositório.

## Rig e integração futura

Z para cima e -Y para frente no Blender; escala em metros. A exportação GLB converte para o sistema glTF. 21 ossos, incluindo raiz, pelvis, spine_01/02/03, neck_01, Head, clavicle_l/r, upperarm_l/r, lowerarm_l/r, hand_l/r, thigh_l/r, calf_l/r, foot_l/r. A escolha de nomes compatíveis com aliases do CharacterCustomizationManager97 facilita a futura integração, mas **não certifica** que as matrizes de repouso, orientação de joints e animações originais são compatíveis. Não importar sobre o rig legado, nem usar o GLB como substituto direto de um personagem antigo.

Separar, para cada classe e variante, os recursos autorizados em cabeça/rosto, cabelo, corpo, roupas, placas rígidas, acessórios e armas. Retarget com as matrizes de bind reais, testar corrida, mineração, forja, habilidades, montaria e combate. Usar os dois corpos como base compartilhada e definir perfis DNA originais por classe; não criar 12 geometrias duplicadas. Nenhuma classe foi migrada nesta etapa.

## Preparar uma peça de roupa independente

1. Abra o .blend do corpo (ou importe GLB e ajuste o metadado `de_asset_role=body_base`, caso tenha sido descartado pelo importador).
2. Modele uma peça independente em pose A e escala do corpo; não copie pele para a peça, não aplique rig antigo sem retarget; defina UV e material da roupa. Preserve folga do material, abertura e costuras.
3. Nomeie a roupa, por exemplo MyCoat. No arquivo atual, a malha de base deve ser `DE_Body_F` ou `DE_Body_M`. 
4. Execute, substituindo os nomes e caminho:
```sh
blender -b base-com-roupa.blend --python-exit-code 1 --python scripts/fit_character_garment.py -- --body DE_Body_F --garment MyCoat --coverage torso upper_arms --out coat-fitted.blend
```
5. O ajuste calcula a correspondência de cada vértice à superfície neutra usando triângulo, pesos baricêntricos e deslocamento local, conserva folga externa, transfere no máximo quatro influências normalizadas por vértice e gera Shape Keys correspondentes. Corrige contatos amostrados também no centro e nas arestas dos triângulos. Recusa corpo/roupa fundidos, objeto longe da superfície, roupa já rigada/deformada ou cobertura sem região declarada. Se um teste isolado encontrar penetração o arquivo final não é salvo. A validação não é prova matemática de ausência de interseção contínua, autocollision ou todas as poses.
6. Aplique no futuro máscaras de pele por regiões *realmente cobertas* (por peça e cobertura validada) para esconder a superfície sob armadura opaca. Não apagar a base nem esconder pele visível por mera presença de equipamento. Roupas abertas, mangas longas, capas, tecidos transparentes e cabelos exigem tratamento próprio. Elmos, armas e placas rígidas precisam de sockets e limites próprios, não deformações de tecido indiscriminadas.

O QA inclui uma superfície de torso gerada exclusivamente para verificar o método, não uma peça existente do jogo. Testa todos os pares de Shape Keys, combinação de quatro alterações e uma pose de braços/torso. Uma roupa real de cada slot deve passar novos testes em ângulos múltiplos antes de ser integrada ao ateliê e gameplay.

## Patcher e preservação

`art-source/` está fora de `app/src/main/assets/`; não publicar os candidatos no APK ainda. O cliente, os personagens, os equipamentos existentes, as contas, o modo offline e servidor seguem intactos. Somente depois de adaptação de trajes reais autorizados, animações, aparência artística, controles e validação no Android deve-se ligar os corpos novos ao renderer e publicar pelo patcher normal. Não remover o gate de visualização do DE101.
