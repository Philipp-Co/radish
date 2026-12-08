from django.urls import path

from web.interfaces.config_view import frontend_config
from web.interfaces.index_view import index
from web.interfaces.sprite_views import asset_manifest, uploaded_asset
from web.interfaces.static_file_view import static_file
from web.interfaces.wasm_file_view import wasm_file

app_name = "web"

urlpatterns = [
    path("", index, name="index"),
    # Vor dem Catch-all unten, sonst bekaeme das Frontend index.html statt seiner
    # Konfiguration (interfaces/config_view.py).
    path("config.json", frontend_config, name="frontend-config"),
    # Vor "wasm/<path>": das Manifest ergaenzt um die hochgeladenen
    # Einheitenbilder, und deren Dateien aus der Datenbank (interfaces/sprite_views.py).
    path("wasm/assets/manifest.json", asset_manifest, name="asset-manifest"),
    path("wasm/assets/uploaded/<path:name>", uploaded_asset, name="uploaded-asset"),
    path("wasm/<path:filename>", wasm_file, name="wasm-file"),
    # Zuletzt eingehaengt: faengt alles ausser "wasm/..." (siehe oben) ab,
    # inklusive eines SPA-Fallbacks auf index.html (siehe interfaces/static_file_view.py).
    path("<path:filename>", static_file, name="static-file"),
]
