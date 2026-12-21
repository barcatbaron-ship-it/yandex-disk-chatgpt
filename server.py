import os
import requests

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings


TOKEN = os.environ.get("YANDEX_DISK_TOKEN", "").strip()
BASE = "https://cloud-api.yandex.net/v1/disk"


# Настройки защиты для Render
security = TransportSecuritySettings(
    enable_dns_rebinding_protection=True,
    allowed_hosts=[
        "yandex-disk-chatgpt.onrender.com",
        "yandex-disk-chatgpt.onrender.com:*",
    ],
)


# Создание MCP-сервера
mcp = FastMCP(
    "Мой Яндекс Диск",
    stateless_http=True,
    transport_security=security,
)


# Общая функция обращения к API Яндекс Диска
def api(method, path, **kwargs):
    if not TOKEN:
        raise RuntimeError(
            "На сервере не задана переменная YANDEX_DISK_TOKEN."
        )

    headers = kwargs.pop("headers", {})
    headers["Authorization"] = f"OAuth {TOKEN}"

    response = requests.request(
        method,
        BASE + path,
        headers=headers,
        timeout=60,
        **kwargs
    )

    if response.status_code >= 400:
        try:
            detail = response.json().get("message", response.text)
        except Exception:
            detail = response.text

        raise RuntimeError(
            f"Ошибка Яндекс Диска ({response.status_code}): {detail}"
        )

    if response.status_code == 204 or not response.content:
        return {}

    return response.json()


# 1. Просмотр файлов и папок
@mcp.tool()
def list_files(path: str = "disk:/", limit: int = 100) -> dict:
    """Показать файлы и папки в указанной папке Диска."""
    limit = max(1, min(limit, 1000))

    return api(
        "GET",
        "/resources",
        params={
            "path": path,
            "limit": limit,
        }
    )


# 2. Поиск файлов
@mcp.tool()
def search_files(query: str, limit: int = 100) -> dict:
    """Найти файлы и папки по имени или содержимому."""
    limit = max(1, min(limit, 1000))

    return api(
        "GET",
        "/resources/search",
        params={
            "text": query,
            "limit": limit,
        }
    )


# 3. Информация о файле
@mcp.tool()
def get_file_info(path: str) -> dict:
    """Получить сведения о файле или папке."""
    return api(
        "GET",
        "/resources",
        params={
            "path": path,
        }
    )


# 4. Получение ссылки на скачивание
@mcp.tool()
def download_link(path: str) -> dict:
    """Получить временную ссылку для скачивания файла."""
    return api(
        "GET",
        "/resources/download",
        params={
            "path": path,
        }
    )


# 5. Загрузка файла по ссылке
@mcp.tool()
def upload_file(path: str, download_url: str) -> dict:
    """Загрузить файл по общедоступной прямой ссылке на Диск."""
    return api(
        "POST",
        "/resources/upload",
        params={
            "path": path,
            "url": download_url,
        }
    )


# 6. Создание папки
@mcp.tool()
def create_folder(path: str) -> dict:
    """Создать папку на Яндекс Диске."""
    return api(
        "PUT",
        "/resources",
        params={
            "path": path,
        }
    )


# 7. Перемещение и переименование
@mcp.tool()
def move_or_rename(
    source_path: str,
    destination_path: str,
    overwrite: bool = False,
) -> dict:
    """Переместить или переименовать файл или папку."""
    return api(
        "POST",
        "/resources/move",
        params={
            "from": source_path,
            "path": destination_path,
            "overwrite": str(overwrite).lower(),
        }
    )


# 8. Удаление файла или папки
@mcp.tool()
def delete_file(path: str, confirm: bool = False) -> dict:
    """Удалить файл или папку только после явного подтверждения пользователя."""

    if confirm is not True:
        raise ValueError(
            "Удаление не выполнено. "
            "Сначала запросите у пользователя явное подтверждение."
        )

    return api(
        "DELETE",
        "/resources",
        params={
            "path": path,
            "permanently": "false",
        }
    )


# Создание HTTP-приложения
app = mcp.streamable_http_app()


app = mcp.streamable_http_app(transport_security=security)
