#!/usr/bin/env python3
"""Export existing character editing inputs from the owner's private checkout.
No accounts, saves, executable application, credentials or server files are copied.
"""
import argparse, base64, gzip, hashlib, json, re, shutil, struct
from pathlib import Path

def export(root, out):
    html=(root/'index.html').read_text(encoding='utf-8')
    index=json.loads(re.search(r'<script\b[^>]*id=["\']de-patch-index["\'][^>]*>([\s\S]*?)</script>',html).group(1))
    override=json.loads(re.search(r'<script\b[^>]*id=["\']de9161-overrides["\'][^>]*>([\s\S]*?)</script>',html).group(1))
    size=index['size']; chunk=67108864
    if sum(p.stat().st_size for p in sorted(root.glob('resource-*.bin'))) != size: raise ValueError('Incomplete original resource set')
    def read(span):
        a,b=span
        if not 0<=a<b<=size: raise ValueError('Invalid resource span')
        result=bytearray()
        while a<b:
            n=min(b-a,chunk-a%chunk)
            with (root/f'resource-{a//chunk:03}.bin').open('rb') as f:
                f.seek(a%chunk); part=f.read(n)
            if len(part)!=n: raise ValueError('Truncated resource')
            result.extend(part); a+=n
        return bytes(result)
    def write(path,data):
        target=out/path; target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(data)
    def key(s):
        if not re.fullmatch(r'[a-zA-Z0-9_-]+',s): raise ValueError('Invalid asset key')
        return s
    def asset(name): return read(index['assets'][name])
    native=[]
    for tag in sorted(index['assets']):
        if not tag.startswith('de-metin-'): continue
        name=key(tag.removeprefix('de-metin-'))
        raw=gzip.decompress(base64.b64decode(asset(tag),validate=True))
        magic,version,length,jlength,jtype=struct.unpack_from('<5I',raw)
        if (magic,version,length,jtype)!=(0x46546c67,2,len(raw),0x4e4f534a): raise ValueError('Invalid GLB '+name)
        j=json.loads(raw[20:20+jlength])
        if not j.get('skins') or not j.get('animations'): raise ValueError('Missing rig/animations '+name)
        write(Path('characters')/(name+'.glb'),raw)
        native.append({'id':name,'animations':[x.get('name') for x in j['animations']],'skins':len(j['skins'])})
    item_index=json.loads(asset('de-item-index'))
    write(Path('equipment/catalog.json'),json.dumps(item_index,ensure_ascii=False,indent=2).encode())
    items=[]
    for tag in sorted(index['assets']):
        if not tag.startswith('de-item-model-'): continue
        name=key(tag.removeprefix('de-item-model-'))
        j=json.loads(asset(tag)); binary=base64.b64decode(asset('de-item-buffer-'+name),validate=True)
        if len(j['buffers'])!=1 or j['buffers'][0]['byteLength']>len(binary): raise ValueError('Invalid equipment buffer '+name)
        j['buffers'][0]['uri']='model.bin'
        directory=Path('equipment/models')/name
        write(directory/'model.bin',binary)
        for image in j.get('images',[]):
            if 'asset' not in image: continue
            tex=key(image['asset']); mime=image['mimeType']
            ext={'image/webp':'.webp','image/png':'.png','image/jpeg':'.jpg'}[mime]
            path=Path('equipment/textures')/(tex+ext)
            if not (out/path).exists(): write(path,base64.b64decode(asset('de-item-texture-'+tex),validate=True))
            image['uri']='../../textures/'+tex+ext
            image.pop('bufferView',None)
        write(directory/'model.gltf',json.dumps(j,ensure_ascii=False,indent=2).encode())
        items.append(name)
    for name in ('src/utils/artistAssets.json','src/utils/elysiaAssets.json','src/utils/metinWorldCatalog.ts','src/config/gear.ts','src/utils/wornVisuals.ts','src/utils/artistActors.ts','src/utils/metinNinja102.ts','src/utils/metinItems.ts'):
        data=override[name].encode() if name in override else read(index['mods'][name])
        write(Path('original-format')/name,data)
    shutil.copytree(root/'art',out/'art')
    if len(native)!=8 or len(items)!=284: raise ValueError('Unexpected current catalogue coverage')
    manifest={'sourceCommit':__import__('os').environ.get('GITHUB_SHA'),'nativeCharacters':native,'equipmentModels':items,
              'files':[{ 'path':str(p.relative_to(out)), 'bytes':p.stat().st_size,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest()} for p in sorted(out.rglob('*')) if p.is_file()]}
    write(Path('manifest.json'),json.dumps(manifest,ensure_ascii=False,indent=2).encode())
    write(Path('LEIA-ME.txt'),('Deep Earth — cópia privada de edição. GLB: modelos nativos com esqueleto e animações. Equipamentos: glTF + bin + texturas. original-format e art: outros formatos e recursos originais, inclusive variantes procedurais; não equivalem a 12 GLB independentes. Importe para Blender copiando a pasta inteira. Preserve rig, nomes, escala e atribuições; verifique os direitos dos recursos de terceiros antes de redistribuir. Nenhum save, conta ou servidor incluído.\n').encode())
    print(f'Export: {len(native)} native rigs; {len(items)} equipment models; {len(manifest["files"])} files')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    export(a.root,a.output)
