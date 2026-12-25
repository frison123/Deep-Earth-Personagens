# DE103 — candidatos originais de corpo e roupas em camadas (não certificados)
 
**Não colocar estes modelos no APK ou no manifesto de conteúdo.** Esta etapa é de autoria, não troca de personagens. O renderer atual continua usando os recursos existentes. 
   
## Gerar e inspecionar
 
Requer Blender 4.3.2 (testado). A geração é independente dos modelos de jogos terceiros e parte dos corpos originais DE102. Os arquivos .blend e GLB são resultados reproduzíveis, não binários publicados nesta entrega.
 
```bash
blender -b -t 2 --python-exit-code 1 --python scripts/build_layered_avatars.py -- --out /tmp/de103
blender -b -t 2 --python-exit-code 1 --python scripts/test_layered_avatars.py -- --dir /tmp/de103
blender -b /tmp/de103/de103-male.blend -t 2 --python-exit-code 1 --python scripts/test_retarget_character_animation.py
```
 
Cada candidato: 10.002 vértices / 20.000 triângulos no corpo, 21 ossos, 52 Shape Keys corporais/faciais, olhos, íris, sobrancelhas, lábios e cabelo como partes distintas. Mãos e pés refinados geometricamente, mas sem esqueleto de dedos. Materiais PBR com variação de cor de pele por vértice e cabelo com relevo de mechas; não são ainda materiais fotorealistas, texturas 4K ou fios individuais.
 
Túnica, calça, botas e couraça são superfícies independentes originais. O gerador transfere a identidade dos vértices e pesos de skinning, produz Shape Keys para cada superfície e cria materiais `DE_mask_tunic`, `DE_mask_trousers`, `DE_mask_boots` nas faces interiores cobertas. Esses materiais são marcações de suporte a máscaras, não a ativação de uma máscara de gameplay. O renderer futuro deverá ocultar **somente** a região cujo item compatível estiver equipado; restaurar na retirada. Não ocultar a malha toda. Os candidatos têm roupa padrão.
 
## Gate de qualidade
 
- Relatórios JSON preservam erros, inclusive amostras que cruzam a pele. Neutro e combinação moderada: zero contatos penetrantes nos quatro itens de ambos os corpos. Em pose articulada: 109 amostras nas calças masculinas, 32 nas femininas; não aprovado. Nos controles isolados, 68 amostras masculinas e 88 femininas (incluem casos de túnica/couraça masculina).
- Validação de glTF: rig, morphs, materiais de regiões, vertex color, pesos; os arquivos de desenvolvimento gerados anteriormente tinham sufixo .001 nos materiais femininos, corrigido por reinicialização isolada do gerador; o QA aceita os sufixos das cópias antigas.
- Retarget rotacional genérico disponível em `scripts/retarget_character_animation.py`, com 21 mapeamentos por aliases e teste sintético de 12 quadros. Não é ainda conversão das animações reais do catálogo; sem IK, dedos, root motion ou validação de contatos animados. Não importa modelos/ações de terceiros.
- Próximo: corrigir calça em flexão com corretivos por pose e malha própria de entrepernas, testar caminhada/ataque/mineração com recursos próprios ou autorizados, roupas individuais e cabelo/elmos. Só então integrar como opção no ateliê e gameplay, testar em Android e validar visualmente.
