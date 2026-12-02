"""Validador de catálogo público. Sin red; no comprueba titularidad ni licencia."""
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
CAT = ROOT / "catalogo.json"
ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
def require(value, msg):
    if not value:
        raise ValueError(msg)
def nonblank(value):
    return isinstance(value, str) and bool(value.strip())
def valid_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        return False
def valid_url(value):
    try:
        u = urlsplit(value)
        return u.scheme == "https" and bool(u.hostname) and not u.username and not u.password
    except (TypeError, ValueError):
        return False
def validate(catalog, root=ROOT):
    require(catalog.get("schema_version") == 1, "Versión de esquema")
    require(valid_date(catalog.get("updated")), "Fecha de actualización")
    categories = catalog.get("categories")
    assets = catalog.get("assets")
    require(isinstance(categories, list) and isinstance(assets, list), "Listas requeridas")
    ids = set()
    for item in categories:
        key = item.get("id", "")
        require(isinstance(key, str) and ID.fullmatch(key) and key not in ids, "ID de categoría inválido o duplicado")
        require(nonblank(item.get("title")), f"Título ausente: {key}")
        folder = (root / item.get("path", "")).resolve()
        require(folder.is_relative_to(root.resolve()) and folder != root.resolve() and (folder / "README.md").is_file(), f"Ruta inválida: {key}")
        ids.add(key)
    asset_ids = set()
    for item in assets:
        key = item.get("id", "")
        require(isinstance(key, str) and ID.fullmatch(key) and key not in asset_ids, "ID de activo inválido o duplicado")
        require(item.get("category") in ids, f"Categoría inválida: {key}")
        for field in ("title", "version", "author", "source", "license"):
            require(nonblank(item.get(field)), f"{key}: falta {field}")
        require(item.get("status") == "published", f"{key}: solo activos publicados")
        require(valid_date(item.get("date")), f"{key}: fecha inválida")
        require(valid_url(item.get("url")), f"{key}: URL HTTPS requerida")
        asset_ids.add(key)
    return len(ids), len(asset_ids)

if __name__ == "__main__":
    try:
        c, a = validate(json.loads(CAT.read_text(encoding="utf-8")))
        print(f"Catálogo válido: {c} categorías, {a} activos publicados. Validación estática.")
    except (ValueError, OSError, TypeError) as e:
        raise SystemExit(f"Catálogo inválido: {e}")
