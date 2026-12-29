"""Arma una copia local solo con los archivos permitidos. Nunca empaqueta instance."""
import re
import zipfile
from pathlib import Path

def build(destino):
    root=Path(__file__).resolve().parent
    def sources():
        for f in ('.gitignore Iniciar.cmd iniciar.sh LEEME.md SEGURIDAD.md requirements.txt windows.lock server.py factura.py qa_nuevo.py qa_estudio.py qa_menu.py test_afg.py revisar.py revisiones.csv navegador.py pantallas.csv estados.py visual.py interaccion.py fichas.py catalogo.py recorridos.py operaciones.py asistente.py qa_sql.py qa_comercio.py qa_info.py qa_integracion.py qa_cliente.py qa_gestion.py qa_asistencia.py qa_cinco.py qa_rendimiento.py ciclos_admin.py ciclos_ayuda.py ciclos_tienda.py ciclos_compra.py empaquetar.py').split():
            yield root/f, f
        for folder,allowed in [('static',{'.css','.js','.html','.webp','.svg','.woff','.txt'}), ('evolucion',{'.md'})]:
            base=root/folder
            for f in sorted(base.rglob('*')):
                if f.is_file() and f.suffix in allowed:
                    yield f, str(f.relative_to(root))
    ids=[int(n) for n in re.findall(r'^\| (\d+) \|', (root/'evolucion/REGISTRO.md').read_text(encoding='utf-8'),re.M)]
    assert ids==list(range(1,len(ids)+1))
    dest=destino / 'AFG_Decoraciones_Git.zip'
    with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:
        for f,rel in sources():
            if f.is_symlink() or not f.resolve().is_relative_to(root):
                raise ValueError(rel)
            z.write(f,'AFG_Decoraciones/'+rel)
    with zipfile.ZipFile(dest) as z:
        assert not z.testzip()
        assert not any('/.codex/' in n or n.endswith(('/AGENTS.md','/ROLES.md','.toml')) for n in z.namelist())
        assert not any('instance/' in f for f in z.namelist())
    print(dest)
if __name__=='__main__':
    import sys
    build(Path(sys.argv[1]) if len(sys.argv)>1 else Path.cwd())
