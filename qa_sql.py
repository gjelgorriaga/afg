"""Control estático local de SQL para AFG. Ejecutar con python qa_sql.py.

No importa la aplicación, no abre SQLite ni necesita datos o credenciales.
Las dos excepciones estructurales se explican en evolucion/CAMPOS.md.
"""
import ast
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
METHODS = {"execute", "executemany", "executescript"}
WRAPPER = ast.parse("""
def rows(sql, args=()):
    return [dict(row) for row in g.db.execute(sql, args)]
""").body[0]


def literal(node):
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def check(path):
    source = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    calls = Counter()
    errors = []
    parent = {child: n for n in ast.walk(source) for child in ast.iter_child_nodes(n)}
    app = path.name == "server.py"
    wrappers = [n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == "rows"]
    delegated = None

    def reject(node, msg):
        errors.append(f"{path.name} L{node.lineno} · {msg}")

    if app:
        # rows solo puede pasar los dos argumentos sin reconstruir el SQL.
        if len(wrappers) != 1 or ast.dump(wrappers[0]) != ast.dump(WRAPPER):
            errors.append("server.py · Revisar el cuerpo y la firma de rows().")
        else:
            delegated = wrappers[0].body[0].value.generators[0].iter
        schemas = [n for n in ast.walk(source) if isinstance(n, ast.Name)
                   and n.id == "SCHEMA" and isinstance(n.ctx, ast.Store)]
        if (len(schemas) != 1 or parent[schemas[0]] not in source.body
                or not isinstance(parent[schemas[0]], ast.Assign)
                or not literal(parent[schemas[0]].value)):
            errors.append("server.py · SCHEMA debe ser un único literal de módulo.")

    for node in ast.walk(source):
        if isinstance(node, ast.Attribute) and node.attr in METHODS:
            kind = node.attr
        elif app and isinstance(node, ast.Name) and node.id == "rows" and isinstance(node.ctx, ast.Load):
            kind = "rows"
        else:
            continue
        call = parent[node]
        if not isinstance(call, ast.Call) or call.func is not node:
            reject(node, "Revisar la referencia indirecta a " + kind)
            continue
        if call is delegated:
            calls["delegación"] += 1
            continue
        if (not call.args or call.keywords or len(call.args) > 2 or
                any(isinstance(a, ast.Starred) for a in call.args)):
            reject(node, "Usar argumentos posicionales explícitos.")
            continue
        sql = call.args[0]
        if kind == "executescript":
            current = parent.get(call)
            while current and not isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef)):
                current = parent.get(current)
            if not (app and len(call.args) == 1 and isinstance(sql, ast.Name)
                    and sql.id == "SCHEMA" and current and current.name == "create_app"):
                reject(node, "Solo se permite executescript(SCHEMA) al iniciar.")
            calls["esquema"] += 1
            continue
        if not literal(sql):
            reject(node, "El texto de la consulta debe ser literal.")
            continue
        # Convención del proyecto. Se excluyen cadenas SQL delimitadas por comillas simples.
        text = re.sub(r"'(?:''|[^'])*'", "", sql.value)
        marks = re.findall(r"\?|:[a-zA-Z_]\w*", text)
        if bool(marks) != (len(call.args) == 2) or (kind == "executemany" and not marks):
            reject(node, "Revisar marcadores y argumento separado de parámetros.")
        elif marks and isinstance(call.args[1], ast.Tuple) and marks.count("?") != len(call.args[1].elts):
            reject(node, "Cantidad de valores distinta a los marcadores posicionales.")
        calls["parametrizadas" if marks else "fijas"] += 1
        if kind == "rows":
            calls["vía rows"] += 1
    if app and (calls["esquema"] != 1 or not calls["vía rows"] or not calls["parametrizadas"]):
        errors.append("server.py · Cambió la estructura de acceso. Revisar cobertura.")
    return calls, errors


if __name__ == "__main__":
    issues = []
    for file in sorted(ROOT.glob("*.py")):
        if file == Path(__file__).resolve():
            continue
        counts, problems = check(file)
        issues.extend(problems)
        if counts:
            print(file.name, dict(counts))
    if not (ROOT / "server.py").is_file():
        issues.append("Falta server.py")
    if issues:
        raise SystemExit("\n".join(issues))
    print("OK · Política de SQL literal y valores separados.")
