"""Motor de snippets con placeholders estilo VSCode."""
import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class SnippetToken:
    kind: str
    text: str = ""
    index: int = -1
    default: str = ""


@dataclass(frozen=True)
class Span:
    start: int
    end: int


@dataclass(frozen=True)
class Snippet:
    prefix: str
    body: str
    description: str = ""
    language: str = "python"


@dataclass
class SnippetExpansion:
    text: str
    tabstops: dict[int, list[Span]] = field(default_factory=dict)
    final_cursor: int = 0


def _is_variable_start(char: str) -> bool:
    return char.isalpha() or char == "_"


def _unescape(text: str) -> str:
    result = []
    index = 0
    while index < len(text):
        if text[index] == "\\" and index + 1 < len(text):
            result.append(text[index + 1])
            index += 2
        else:
            result.append(text[index])
            index += 1
    return "".join(result)


def _find_closing_brace(text: str, start: int) -> Optional[int]:
    depth = 1
    index = start
    while index < len(text):
        if text[index] == "\\" and index + 1 < len(text):
            index += 2
            continue
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return None


def parse_snippet(body: str) -> list[SnippetToken]:
    tokens: list[SnippetToken] = []
    buffer: list[str] = []
    index = 0

    def flush() -> None:
        if buffer:
            tokens.append(SnippetToken("text", text="".join(buffer)))
            buffer.clear()

    while index < len(body):
        char = body[index]
        if char == "\\" and index + 1 < len(body):
            buffer.append(body[index + 1])
            index += 2
            continue
        if char != "$":
            buffer.append(char)
            index += 1
            continue

        flush()
        if index + 1 >= len(body):
            buffer.append("$")
            index += 1
            continue

        next_char = body[index + 1]
        if next_char.isdigit():
            end = index + 1
            while end < len(body) and body[end].isdigit():
                end += 1
            position = int(body[index + 1:end])
            if position == 0:
                tokens.append(SnippetToken("final"))
            else:
                tokens.append(SnippetToken("tabstop", index=position))
            index = end
            continue

        if _is_variable_start(next_char):
            end = index + 1
            while end < len(body) and (body[end].isalnum() or body[end] == "_"):
                end += 1
            tokens.append(SnippetToken("variable", text=body[index + 1:end]))
            index = end
            continue

        if next_char == "{":
            closing = _find_closing_brace(body, index + 2)
            if closing is None:
                buffer.append("$")
                index += 1
                continue
            content = body[index + 2:closing]
            if content and content[0].isdigit():
                end = 0
                while end < len(content) and content[end].isdigit():
                    end += 1
                position = int(content[:end])
                default = ""
                if end < len(content) and content[end] == ":":
                    default = _unescape(content[end + 1:])
                if position == 0:
                    tokens.append(SnippetToken("final"))
                else:
                    tokens.append(SnippetToken("tabstop", text=default, index=position))
            elif content and _is_variable_start(content[0]):
                end = 0
                while end < len(content) and (content[end].isalnum() or content[end] == "_"):
                    end += 1
                name = content[:end]
                default = ""
                if end < len(content) and content[end] == ":":
                    default = _unescape(content[end + 1:])
                tokens.append(SnippetToken("variable", text=name, default=default))
            else:
                buffer.append(content)
            index = closing + 1
            continue

        buffer.append("$")
        index += 1

    flush()
    return tokens


def expand_snippet(
    body: Snippet | str,
    values: Optional[dict[int, str]] = None,
    variables: Optional[dict[str, str]] = None,
) -> SnippetExpansion:
    snippet_text = body.body if isinstance(body, Snippet) else body
    tokens = parse_snippet(snippet_text)
    pieces: list[str] = []
    tabstops: dict[int, list[Span]] = {}
    position = 0
    final_cursor: Optional[int] = None

    for token in tokens:
        if token.kind == "text":
            pieces.append(token.text)
            position += len(token.text)
            continue

        if token.kind == "tabstop":
            supplied = values.get(token.index) if values else None
            value = token.text if supplied is None else str(supplied)
            pieces.append(value)
            tabstops.setdefault(token.index, []).append(Span(position, position + len(value)))
            position += len(value)
            continue

        if token.kind == "variable":
            supplied = variables.get(token.text) if variables else None
            if supplied is not None:
                value = str(supplied)
            elif token.default:
                value = token.default
            elif variables is not None:
                value = ""
            else:
                value = "${" + token.text + "}"
            pieces.append(value)
            position += len(value)
            continue

        final_cursor = position

    text = "".join(pieces)
    return SnippetExpansion(
        text=text,
        tabstops=tabstops,
        final_cursor=position if final_cursor is None else final_cursor,
    )


class SnippetManager:
    def __init__(self) -> None:
        self._snippets: dict[tuple[str, str], Snippet] = {}

    def register(
        self,
        prefix: str,
        body: str,
        description: str = "",
        language: str = "python",
    ) -> Snippet:
        snippet = Snippet(
            prefix=prefix,
            body=body,
            description=description,
            language=language,
        )
        self._snippets[(language, prefix)] = snippet
        return snippet

    def unregister(self, prefix: str, language: str = "python") -> bool:
        return self._snippets.pop((language, prefix), None) is not None

    def get(self, prefix: str, language: str = "python") -> Optional[Snippet]:
        return self._snippets.get((language, prefix))

    def all(self, language: Optional[str] = None) -> list[Snippet]:
        return [
            snippet
            for (stored_language, _), snippet in self._snippets.items()
            if language is None or stored_language == language
        ]

    def expand(
        self,
        snippet: Snippet | str,
        values: Optional[dict[int, str]] = None,
        variables: Optional[dict[str, str]] = None,
    ) -> SnippetExpansion:
        return expand_snippet(snippet, values, variables)

    def expand_prefix(
        self,
        prefix: str,
        language: str = "python",
        values: Optional[dict[int, str]] = None,
        variables: Optional[dict[str, str]] = None,
    ) -> Optional[SnippetExpansion]:
        snippet = self.get(prefix, language)
        if snippet is None:
            return None
        return self.expand(snippet, values, variables)

    def load_library(
        self,
        path: str,
        language: Optional[str] = None,
    ) -> int:
        from core.snippets.snippet_library import load_snippet_file

        snippets = load_snippet_file(path, language)
        for snippet in snippets:
            self.register(
                snippet.prefix,
                snippet.body,
                snippet.description,
                snippet.language,
            )
        return len(snippets)

    def load_user_snippets(self, workspace_root: str) -> int:
        """Cargar las bibliotecas de usuario en ``.nano/snippets/``.

        Un fichero inválido se ignora para no romper el arranque del editor.
        """
        directory = os.path.join(workspace_root, ".nano", "snippets")
        try:
            names = sorted(os.listdir(directory))
        except OSError:
            return 0
        loaded = 0
        for name in names:
            if not name.endswith(".json"):
                continue
            try:
                loaded += self.load_library(os.path.join(directory, name))
            except (OSError, ValueError):
                continue
        return loaded

    def load_builtin(self, languages: Optional[list[str]] = None) -> int:
        from core.snippets.snippet_library import install_builtin_snippets

        return install_builtin_snippets(self, languages)

    def import_vscode_snippets(self, path: str) -> int:
        from core.snippets.vscode_importer import install_vscode_snippets

        return install_vscode_snippets(self, path)
