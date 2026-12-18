#!/usr/bin/env python3
"""Narrow, deterministic edits for the configured Odoo Nginx virtual host."""

from __future__ import annotations

import argparse
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path


class NginxEditError(RuntimeError):
    pass


@dataclass(frozen=True)
class Block:
    start: int  # line index containing the opening brace
    end: int    # line index containing the closing brace
    head: str
    depth: int


def _without_comment(line: str) -> str:
    quote = ""
    escaped = False
    result = []
    for char in line:
        if escaped:
            result.append(char)
            escaped = False
        elif char == "\\" and quote:
            result.append(char)
            escaped = True
        elif quote:
            result.append(char)
            if char == quote:
                quote = ""
        elif char in ("'", '"'):
            quote = char
            result.append(char)
        elif char == "#":
            break
        else:
            result.append(char)
    return "".join(result)


def _brace_delta(line: str) -> int:
    clean = _without_comment(line)
    quote = ""
    escaped = False
    delta = 0
    for char in clean:
        if escaped:
            escaped = False
        elif char == "\\" and quote:
            escaped = True
        elif quote:
            if char == quote:
                quote = ""
        elif char in ("'", '"'):
            quote = char
        elif char == "{":
            delta += 1
        elif char == "}":
            delta -= 1
    return delta


def _head_before_open(lines: list[str], line_index: int) -> str:
    line = _without_comment(lines[line_index]).strip()
    return line.split("{", 1)[0].strip()


def _blocks(lines: list[str]) -> list[Block]:
    result: list[Block] = []
    stack: list[tuple[int, str, int]] = []
    depth = 0
    for index, line in enumerate(lines):
        clean = _without_comment(line)
        if "{" in clean and depth >= 0:
            # Nginx block headers in the supported Baota file format begin on
            # the same line as their opening brace.
            if depth == 0 or clean.rfind("{") > clean.rfind("}"):
                stack.append((index, _head_before_open(lines, index), depth))
        delta = _brace_delta(line)
        depth += delta
        if delta < 0:
            for _ in range(-delta):
                if not stack:
                    raise NginxEditError("Unbalanced closing brace in Nginx file.")
                start, head, block_depth = stack.pop()
                result.append(Block(start, index, head, block_depth))
    if depth != 0 or stack:
        raise NginxEditError("Unbalanced braces in Nginx file.")
    return sorted(result, key=lambda block: (block.start, block.end))


def _directives(lines: list[str], block: Block) -> dict[str, list[tuple[int, str]]]:
    result: dict[str, list[tuple[int, str]]] = {}
    depth = block.depth + 1
    for index in range(block.start + 1, block.end):
        clean = _without_comment(lines[index]).strip()
        if not clean:
            continue
        if depth == block.depth + 1 and "{" not in clean and ";" in clean:
            match = re.match(r"([A-Za-z_]+)\s+(.*?)\s*;\s*$", clean)
            if match:
                result.setdefault(match.group(1), []).append((index, match.group(2)))
        depth += _brace_delta(lines[index])
    return result


def _set_directive(lines: list[str], block: Block, name: str, value: str,
                   minimum_seconds: int | None = None) -> Block:
    values = _directives(lines, block).get(name, [])
    if len(values) > 1:
        raise NginxEditError(f"More than one direct {name} directive in {block.head!r}.")
    if values:
        index, current = values[0]
        if minimum_seconds is not None:
            found = re.fullmatch(r"\s*(\d+)\s*s?\s*", current)
            if not found:
                raise NginxEditError(f"Unrecognized {name} value: {current!r}")
            if int(found.group(1)) >= minimum_seconds:
                return block
        indent = lines[index][:len(lines[index]) - len(lines[index].lstrip())]
        lines[index] = f"{indent}{name} {value};\n"
        return block
    indent = lines[block.end][:len(lines[block.end]) - len(lines[block.end].lstrip())] + "    "
    lines.insert(block.end, f"{indent}{name} {value};\n")
    return Block(block.start, block.end + 1, block.head, block.depth)


def _server_blocks(lines: list[str], server_name: str) -> list[Block]:
    matches = []
    for block in _blocks(lines):
        if block.depth != 0 or not block.head.startswith("server"):
            continue
        names = _directives(lines, block).get("server_name", [])
        if any(server_name in value.split() for _, value in names):
            matches.append(block)
    return matches


def _location_blocks(lines: list[str], server: Block) -> list[Block]:
    return [
        block for block in _blocks(lines)
        if block.depth == server.depth + 1
        and server.start < block.start < block.end < server.end
        and block.head.startswith("location")
    ]


def _location_path(head: str) -> str | None:
    parts = head.split()
    if not parts or parts[0] != "location":
        return None
    if len(parts) >= 3 and parts[1] in ("=", "^~", "~", "~*"):
        return parts[2]
    if len(parts) >= 2:
        return parts[1]
    return None


def _insert_sse_location(lines: list[str], server: Block, locations: list[Block],
                         sse_path: str, application_port: int) -> Block:
    matches = [block for block in locations if _location_path(block.head) == sse_path]
    if len(matches) > 1:
        raise NginxEditError(f"Multiple location blocks match {sse_path!r}.")
    if matches:
        target = matches[0]
        if not _directives(lines, target).get("proxy_pass"):
            raise NginxEditError(f"Existing {sse_path} location has no direct proxy_pass; refusing to guess its upstream.")
        return target

    candidates = []
    for block in locations:
        path = _location_path(block.head)
        directives = _directives(lines, block)
        passes = directives.get("proxy_pass", [])
        if path == "/" and len(passes) == 1 and f":{application_port}" in passes[0][1]:
            candidates.append((block, directives))
    if len(candidates) != 1:
        raise NginxEditError(
            f"Expected one location / proxying to port {application_port} to copy; found {len(candidates)}. "
            "Add the SSE location through the existing Baota site editor and retry."
        )

    source, directives = candidates[0]
    copy_names = {
        "proxy_pass", "proxy_http_version", "proxy_set_header", "proxy_redirect",
        "proxy_connect_timeout", "proxy_read_timeout", "proxy_send_timeout",
        "proxy_request_buffering", "client_max_body_size",
    }
    copied = []
    for name, items in directives.items():
        if name in copy_names:
            copied.extend(f"        {name} {value};" for _, value in items)
    if not any(line.startswith("        proxy_pass ") for line in copied):
        raise NginxEditError("The Odoo location has no proxy_pass to copy.")
    indent = lines[server.end][:len(lines[server.end]) - len(lines[server.end].lstrip())] + "    "
    block_lines = [f"{indent}location = {sse_path} {{\n"]
    block_lines.extend(line + "\n" for line in copied)
    block_lines.extend([
        "        proxy_buffering off;\n",
        "        proxy_cache off;\n",
        "        proxy_read_timeout 1800s;\n",
        "        proxy_send_timeout 1800s;\n",
        f"{indent}}}\n",
    ])
    insert_at = server.end
    lines[insert_at:insert_at] = block_lines
    return Block(insert_at, insert_at + len(block_lines) - 1, f"location = {sse_path}", server.depth + 1)


def patch_text(text: str, server_name: str, sse_path: str,
               application_port: int = 8069) -> str:
    lines = text.splitlines(keepends=True)
    servers = _server_blocks(lines, server_name)
    proxy_servers = []
    for block in servers:
        if any(f":{application_port}" in value for _, value in _directives(lines, block).get("proxy_pass", [])):
            proxy_servers.append(block)
        elif any(
            f":{application_port}" in value
            for loc in _location_blocks(lines, block)
            for _, value in _directives(lines, loc).get("proxy_pass", [])
        ):
            proxy_servers.append(block)
    if len(proxy_servers) != 1:
        raise NginxEditError(
            f"Expected one {server_name!r} server proxying to {application_port}; found {len(proxy_servers)}."
        )
    server = proxy_servers[0]
    locations = _location_blocks(lines, server)
    sse = _insert_sse_location(lines, server, locations, sse_path, application_port)
    sse = _set_directive(lines, sse, "proxy_buffering", "off")
    sse = _set_directive(lines, sse, "proxy_cache", "off")
    sse = _set_directive(lines, sse, "proxy_read_timeout", "1800s", minimum_seconds=1800)
    sse = _set_directive(lines, sse, "proxy_send_timeout", "1800s", minimum_seconds=1800)
    return "".join(lines)


def patch_file(path: str | Path, server_name: str, sse_path: str,
               application_port: int = 8069) -> bool:
    target = Path(path)
    original = target.read_text(encoding="utf-8")
    updated = patch_text(original, server_name, sse_path, application_port)
    if updated == original:
        return False
    mode = target.stat().st_mode & 0o777
    owner = target.stat().st_uid
    group = target.stat().st_gid
    fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(updated)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, mode)
        os.chown(temporary, owner, group)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("patch", "check"))
    parser.add_argument("path")
    parser.add_argument("server_name")
    parser.add_argument("sse_path")
    parser.add_argument("--application-port", type=int, default=8069)
    args = parser.parse_args()
    try:
        if args.action == "patch":
            changed = patch_file(args.path, args.server_name, args.sse_path, args.application_port)
            print("NGINX_PATCH=CHANGED" if changed else "NGINX_PATCH=ALREADY_COMPLIANT")
        else:
            current = Path(args.path).read_text(encoding="utf-8")
            expected = patch_text(current, args.server_name, args.sse_path, args.application_port)
            if expected != current:
                print("NGINX_SSE=NOT_COMPLIANT")
                return 1
            print("NGINX_SSE=COMPLIANT")
    except (OSError, NginxEditError) as exc:
        print(f"NGINX_EDIT_ERROR={exc}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
