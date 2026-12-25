#!/usr/bin/env python3
"""Upload a new M4L Map Mods zip to an existing Gumroad product.

Reads the Gumroad access token from GUMROAD_ACCESS_TOKEN, --token-file, or
the gumroad_access_token key in ~/.secret/keys.json (in that order). The
token needs the edit_products scope.

The Gumroad product update replaces the entire files collection, so this
script preserves unrelated existing attachments by id and replaces only the
installer zip (or everything with --replace-all).
"""

from __future__ import annotations

import argparse
import copy
import fnmatch
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

DEFAULT_API_BASE = "https://api.gumroad.com/v2"
DEFAULT_KEYS_FILE = Path.home() / ".secret" / "keys.json"
DEFAULT_FILE_GLOB = "M4L Map Mods*.zip"
DEFAULT_REPLACE_PATTERN = "M4L Map Mods*.zip"
PART_SIZE = 100 * 1024 * 1024


class ApiError(Exception):
    pass


def redact(text: str, token: str) -> str:
    if token:
        text = text.replace(token, "[REDACTED]")
    return text


def api_request(
    method: str,
    path: str,
    *,
    token: str,
    api_base: str = DEFAULT_API_BASE,
    query: dict | None = None,
    body: dict | None = None,
) -> dict:
    url = api_base.rstrip("/") + "/" + path.lstrip("/")
    headers = {"Accept": "application/json"}
    data = None

    if method == "GET":
        params = dict(query or {})
        params["access_token"] = token
        url += "?" + urllib.parse.urlencode(params)
    else:
        payload = dict(body or {})
        payload["access_token"] = token
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    request = urllib.request.Request(
        url, data=data, headers=headers, method=method,
    )
    try:
        with urllib.request.urlopen(request) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        message = raw
        try:
            parsed = json.loads(raw)
            message = parsed.get("message") or parsed.get("error") or raw
        except json.JSONDecodeError:
            pass
        raise ApiError(
            redact(f"{method} /{path.lstrip('/')} failed: HTTP {exc.code}: {message}", token)
        ) from exc
    except urllib.error.URLError as exc:
        raise ApiError(f"{method} /{path.lstrip('/')} failed: {exc.reason}") from exc

    try:
        result = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ApiError(f"{method} /{path.lstrip('/')} returned invalid JSON") from exc
    if not isinstance(result, dict):
        raise ApiError(f"{method} /{path.lstrip('/')} returned unexpected response")
    if result.get("success") is False:
        message = result.get("message") or result.get("error") or result
        raise ApiError(redact(f"{method} /{path.lstrip('/')} failed: {message}", token))
    return result


def product_ref_from_value(value: str) -> str:
    value = value.strip()
    if value.startswith(("http://", "https://")):
        parsed = urllib.parse.urlparse(value)
        parts = [part for part in parsed.path.split("/") if part]
        return parts[-1] if parts else value
    return value


def product_label(product: dict) -> str:
    name = product.get("name") or product.get("id")
    product_id = product.get("id")
    return f"{name} ({product_id})" if name and product_id else str(name or product_id)


def resolve_product(api_base: str, token: str, value: str) -> dict:
    ref = product_ref_from_value(value)
    try:
        result = api_request(
            "GET", f"/products/{urllib.parse.quote(ref, safe='')}",
            token=token, api_base=api_base,
        )
        product = result.get("product")
        if isinstance(product, dict):
            return product
    except ApiError as exc:
        direct_error = exc
    else:
        direct_error = None

    # Fall back to listing products and matching id, permalink, URL, or name.
    products: list[dict] = []
    page_key = None
    while True:
        query = {"page_key": page_key} if page_key else None
        result = api_request("GET", "/products", token=token, api_base=api_base, query=query)
        batch = result.get("products") or []
        products.extend(item for item in batch if isinstance(item, dict))
        page_key = result.get("next_page_key")
        if not page_key:
            break

    wanted = value.strip().lower()
    ref_lower = ref.lower()

    def matches(product: dict) -> bool:
        candidates = {
            str(product.get("id", "")).lower(),
            str(product.get("custom_permalink") or "").lower(),
            str(product.get("permalink") or "").lower(),
            str(product.get("short_url") or "").rstrip("/").split("/")[-1].lower(),
            str(product.get("name") or "").lower(),
        }
        candidates.discard("")
        return any(c in {wanted, ref_lower} for c in candidates)

    found = [product for product in products if matches(product)]
    if len(found) == 1:
        product_id = found[0].get("id")
        if product_id:
            detail = api_request(
                "GET", f"/products/{urllib.parse.quote(str(product_id), safe='')}",
                token=token, api_base=api_base,
            )
            detailed_product = detail.get("product")
            if isinstance(detailed_product, dict):
                return detailed_product
        return found[0]
    if len(found) > 1:
        lines = "\n".join(f"  - {product_label(p)}" for p in found)
        raise ApiError(f"Product reference matches more than one product:\n{lines}")
    if direct_error is not None:
        raise direct_error
    lines = "\n".join(
        f"  - {product_label(p)}  {p.get('short_url') or ''}".rstrip()
        for p in products
    )
    raise ApiError(
        f"Could not find Gumroad product '{value}'. Available products:\n{lines}"
    )


def file_name(file_info: dict) -> str:
    for key in ("name", "display_name", "file_name"):
        value = file_info.get(key)
        if value:
            return str(value)
    url = str(file_info.get("url") or "")
    if url:
        return urllib.parse.unquote(Path(urllib.parse.urlparse(url).path).name)
    return ""


def print_files(label: str, files: list[dict]) -> None:
    if not files:
        print(f"{label}: (none)")
        return
    print(f"{label}:")
    for file_info in files:
        fid = file_info.get("id", "?")
        name = file_name(file_info) or "?"
        size = file_info.get("size")
        size_text = f", {size} bytes" if isinstance(size, int) else ""
        print(f"  - {name} (id {fid}{size_text})")


def select_existing_files(
    existing: list[dict],
    *,
    replace_pattern: str,
    replace_all: bool,
) -> tuple[list[dict], list[dict]]:
    if replace_all:
        return [], list(existing)
    if not existing:
        return [], []
    if len(existing) == 1:
        return [], list(existing)
    keep: list[dict] = []
    replace: list[dict] = []
    for file_info in existing:
        name = file_name(file_info)
        if fnmatch.fnmatch(name.lower(), replace_pattern.lower()):
            replace.append(file_info)
        else:
            keep.append(file_info)
    if not replace:
        names = ", ".join(file_name(f) or "?" for f in existing)
        raise ApiError(
            "Product has multiple files and none matched the replace pattern "
            f"'{replace_pattern}' ({names}). Pass --replace-pattern or --replace-all."
        )
    return keep, replace


def abort_upload(api_base: str, token: str, upload_id: str, key: str) -> None:
    try:
        api_request(
            "POST", "/files/abort",
            token=token, api_base=api_base,
            body={"upload_id": upload_id, "key": key},
        )
    except ApiError:
        pass


def upload_file(api_base: str, token: str, path: Path) -> str:
    data = path.read_bytes()
    size = len(data)
    if size <= 0:
        raise ApiError(f"File is empty: {path}")
    presign = api_request(
        "POST", "/files/presign",
        token=token, api_base=api_base,
        body={"filename": path.name, "file_size": size},
    )
    upload_id = presign.get("upload_id")
    key = presign.get("key")
    parts = presign.get("parts")
    if not upload_id or not key or not isinstance(parts, list) or not parts:
        raise ApiError("Gumroad presign response is missing upload parts")

    ordered_parts = sorted(parts, key=lambda part: int(part.get("part_number", 0)))
    expected_parts = (size + PART_SIZE - 1) // PART_SIZE
    if len(ordered_parts) != expected_parts:
        abort_upload(api_base, token, str(upload_id), str(key))
        raise ApiError(
            f"Unexpected Gumroad upload part count: got {len(ordered_parts)}, "
            f"expected {expected_parts}"
        )

    completed_parts = []
    for part in ordered_parts:
        part_number = int(part["part_number"])
        start = (part_number - 1) * PART_SIZE
        chunk = data[start : start + PART_SIZE]
        request = urllib.request.Request(
            part["presigned_url"], data=chunk, method="PUT",
        )
        try:
            with urllib.request.urlopen(request) as response:
                etag = response.headers.get("ETag") or response.headers.get("etag")
                if not etag:
                    raise ApiError(f"S3 upload part {part_number} returned no ETag")
                completed_parts.append({
                    "part_number": part_number,
                    "etag": etag,
                })
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            abort_upload(api_base, token, str(upload_id), str(key))
            raise ApiError(
                f"S3 upload part {part_number} failed: HTTP {exc.code}: {detail[:500]}"
            ) from exc
        except urllib.error.URLError as exc:
            abort_upload(api_base, token, str(upload_id), str(key))
            raise ApiError(
                f"S3 upload part {part_number} failed: {exc.reason}"
            ) from exc

    try:
        complete = api_request(
            "POST", "/files/complete",
            token=token, api_base=api_base,
            body={
                "upload_id": upload_id,
                "key": key,
                "parts": completed_parts,
            },
        )
    except ApiError:
        raise
    file_url = complete.get("file_url")
    if not file_url:
        raise ApiError("Gumroad complete response is missing file_url")
    return str(file_url)


def rich_content_payload(pages: list[dict]) -> list[dict]:
    payload = []
    for page in pages:
        if not isinstance(page, dict):
            continue
        item = {
            "id": page.get("id") or page.get("page_id"),
            "title": page.get("title"),
            "description": page.get("description"),
        }
        if "layout" in page:
            item["layout"] = page["layout"]
        payload.append(item)
    return payload


def remap_rich_content_embeds(
    pages: list[dict], removed_ids: set[str], new_client_id: str,
) -> tuple[list[dict] | None, bool]:
    if not pages or not removed_ids:
        return None, False
    updated = copy.deepcopy(pages)
    changed = False

    def walk(node):
        nonlocal changed
        if isinstance(node, dict):
            if node.get("type") == "fileEmbed":
                attrs = node.get("attrs")
                if isinstance(attrs, dict) and attrs.get("id") in removed_ids:
                    attrs["id"] = new_client_id
                    changed = True
            for key in ("content",):
                child = node.get(key)
                if isinstance(child, (dict, list)):
                    walk(child)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    for page in updated:
        if isinstance(page, dict):
            walk(page.get("description"))
    if not changed:
        return None, False
    return rich_content_payload(updated), True


def collect_file_embed_ids(pages: list[dict] | None) -> set[str]:
    found: set[str] = set()

    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "fileEmbed":
                attrs = node.get("attrs")
                if isinstance(attrs, dict) and attrs.get("id"):
                    found.add(str(attrs["id"]))
            child = node.get("content")
            if isinstance(child, (dict, list)):
                walk(child)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    for page in pages or []:
        if isinstance(page, dict):
            walk(page.get("description"))
    return found


def load_token_from_keys_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    value = data.get("gumroad_access_token")
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def choose_file(path_value: str | None) -> Path:
    if path_value:
        path = Path(path_value).expanduser().resolve()
        if not path.is_file():
            raise SystemExit(f"File not found: {path}")
        return path
    candidates = sorted(
        (Path.home() / "Desktop").glob(DEFAULT_FILE_GLOB),
        key=lambda path: (path.stat().st_mtime, path.name),
        reverse=True,
    )
    if not candidates:
        raise SystemExit(
            f"No matching zip found on Desktop ({DEFAULT_FILE_GLOB}). "
            "Run tools/prepare_pack.py first or pass --file."
        )
    return candidates[0]


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Upload a new installer zip to an existing Gumroad product. "
            "Set GUMROAD_ACCESS_TOKEN in the environment first. "
            "Product update files[] is a full replacement; existing files "
            "that do not match --replace-pattern are preserved by id."
        )
    )
    parser.add_argument(
        "--product-id",
        default=os.environ.get("GUMROAD_PRODUCT_ID"),
        help=(
            "Gumroad product ID, permalink, or product URL "
            "(default: GUMROAD_PRODUCT_ID)"
        ),
    )
    parser.add_argument(
        "--file",
        help=(
            "Zip file to upload (default: newest 'M4L Map Mods*.zip' on Desktop)"
        ),
    )
    parser.add_argument(
        "--replace-pattern",
        default=DEFAULT_REPLACE_PATTERN,
        help=(
            "Filename glob of existing product files to replace "
            f"(default: {DEFAULT_REPLACE_PATTERN!r})"
        ),
    )
    parser.add_argument(
        "--replace-all",
        action="store_true",
        help="Replace every existing product file with the new zip",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show product and planned changes without uploading or updating",
    )
    parser.add_argument(
        "--token-file",
        help=(
            "Read the Gumroad access token from this plain-text file "
            "instead of GUMROAD_ACCESS_TOKEN or the keys file"
        ),
    )
    parser.add_argument(
        "--keys-file",
        default=str(DEFAULT_KEYS_FILE),
        help=(
            "JSON file containing gumroad_access_token "
            f"(default: {DEFAULT_KEYS_FILE})"
        ),
    )
    parser.add_argument(
        "--api-base",
        default=os.environ.get("GUMROAD_API_BASE", DEFAULT_API_BASE),
        help=argparse.SUPPRESS,
    )
    args = parser.parse_args()

    token = os.environ.get("GUMROAD_ACCESS_TOKEN") or os.environ.get("GUMROAD_TOKEN")
    if not token and args.token_file:
        token_path = Path(args.token_file).expanduser()
        if token_path.is_file():
            token = token_path.read_text(encoding="utf-8").strip()
    if not token:
        token = load_token_from_keys_file(Path(args.keys_file).expanduser())
    if not token:
        print(
            "No Gumroad access token found. Set GUMROAD_ACCESS_TOKEN, pass "
            "--token-file, or add gumroad_access_token to "
            f"{Path(args.keys_file).expanduser()}.",
            file=sys.stderr,
        )
        return 2
    if not args.product_id:
        print(
            "Pass --product-id (product ID, permalink, or URL) or set "
            "GUMROAD_PRODUCT_ID.",
            file=sys.stderr,
        )
        return 2

    try:
        file_path = choose_file(args.file)
        product = resolve_product(args.api_base, token, args.product_id)
        print(f"Product: {product_label(product)}")
        if product.get("short_url"):
            print(f"URL: {product['short_url']}")

        existing = product.get("files") or []
        print_files("Current product files", existing)
        keep, replace = select_existing_files(
            existing,
            replace_pattern=args.replace_pattern,
            replace_all=args.replace_all,
        )
        print_files("Will preserve", keep)
        print_files("Will replace", replace)
        data = file_path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        print(
            f"New file: {file_path.name} ({len(data)} bytes, sha256 {digest})"
        )
        if keep and any(not f.get("id") for f in keep):
            raise ApiError("An existing file to preserve has no id")

        replaced_ids = {str(f["id"]) for f in replace if f.get("id")}
        client_file_id = f"mapmods-upload-{uuid.uuid4().hex}"
        rich_payload, rich_changed = remap_rich_content_embeds(
            product.get("rich_content") or [], replaced_ids, client_file_id,
        )
        if rich_changed:
            print("Will update rich-content file embeds to the new file.")

        if args.dry_run:
            print("Dry run only: no upload and no product update performed.")
            return 0

        print("Uploading file to Gumroad...")
        file_url = upload_file(args.api_base, token, file_path)
        print(f"Uploaded: {file_url}")

        files_payload = [{"id": f["id"]} for f in keep]
        files_payload.append({
            "external_id": client_file_id,
            "url": file_url,
            "display_name": file_path.stem,
        })
        update_body: dict = {"files": files_payload}
        if rich_changed:
            update_body["rich_content"] = rich_payload
        result = api_request(
            "PUT", f"/products/{urllib.parse.quote(str(product['id']), safe='')}",
            token=token, api_base=args.api_base,
            body=update_body,
        )
        updated_product = result.get("product") or {}
        final_files = updated_product.get("files")
        if final_files is None:
            updated = api_request(
                "GET",
                f"/products/{urllib.parse.quote(str(product['id']), safe='')}",
                token=token, api_base=args.api_base,
            )
            final_files = (updated.get("product") or {}).get("files") or []
        print_files("Updated product files", final_files)

        final_ids = {str(f.get("id")) for f in final_files}
        keep_ids = {str(f["id"]) for f in keep}
        if not keep_ids.issubset(final_ids):
            missing = sorted(keep_ids - final_ids)
            raise ApiError(f"Preserved files missing after update: {missing}")
        if len(final_files) != len(keep) + 1:
            raise ApiError(
                f"Expected {len(keep) + 1} files after update, got {len(final_files)}"
            )
        mappings = result.get("file_id_mappings") or {}
        new_file_id = mappings.get(client_file_id)
        if not new_file_id:
            old_ids = {str(f.get("id")) for f in existing if f.get("id")}
            new_candidates = [
                f for f in final_files if str(f.get("id")) not in old_ids
            ]
            if len(new_candidates) == 1:
                new_file_id = str(new_candidates[0].get("id"))
        if new_file_id:
            print(f"New product file id: {new_file_id}")
        if rich_changed:
            final_rich = updated_product.get("rich_content")
            if final_rich is None:
                refreshed = api_request(
                    "GET",
                    f"/products/{urllib.parse.quote(str(product['id']), safe='')}",
                    token=token, api_base=args.api_base,
                )
                final_rich = (refreshed.get("product") or {}).get("rich_content")
            leftover = replaced_ids & collect_file_embed_ids(final_rich)
            if leftover:
                raise ApiError(
                    f"Rich content still references replaced files: {sorted(leftover)}"
                )
            print("Verified rich-content embeds updated.")
        if result.get("warning"):
            print(f"Gumroad warning: {result['warning']}")
        print("Done.")
        return 0
    except ApiError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
