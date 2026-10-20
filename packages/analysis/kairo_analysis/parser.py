"""Tree-sitter parser adapter for Python, JavaScript and TypeScript (TRD Section 7)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional
import tree_sitter
import tree_sitter_python
import tree_sitter_javascript
import tree_sitter_typescript


class SyntaxTree:
    def __init__(self, tree: tree_sitter.Tree, source_bytes: bytes, file_path: Path, parser: Optional[tree_sitter.Parser] = None):
        self.tree = tree
        self.source_bytes = source_bytes
        self.file_path = file_path
        self.parser = parser

    @property
    def root(self) -> tree_sitter.Node:
        return self.tree.root_node

    def node_text(self, node: tree_sitter.Node) -> str:
        return self.source_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace")

    def line_for_byte(self, byte_offset: int) -> int:
        """Calculate 1-indexed line number safely from source bytes without C Point accesses."""
        if byte_offset <= 0:
            return 1
        safe_offset = min(byte_offset, len(self.source_bytes))
        return self.source_bytes[:safe_offset].count(b"\n") + 1

    def node_lines(self, node: tree_sitter.Node) -> tuple[int, int]:
        """Safely determine 1-indexed (start_line, end_line) using byte offsets."""
        start = self.line_for_byte(node.start_byte)
        end = max(start, self.line_for_byte(node.end_byte))
        return start, end


class MultiLanguageParser:
    """Multi-language tree-sitter parser supporting Python, JS, TS, TSX."""

    def __init__(self):
        self._py_lang = tree_sitter.Language(tree_sitter_python.language())
        self._js_lang = tree_sitter.Language(tree_sitter_javascript.language())
        self._ts_lang = tree_sitter.Language(tree_sitter_typescript.language_typescript())
        self._tsx_lang = tree_sitter.Language(tree_sitter_typescript.language_tsx())

        self._py_parser = tree_sitter.Parser(self._py_lang)
        self._js_parser = tree_sitter.Parser(self._js_lang)
        self._ts_parser = tree_sitter.Parser(self._ts_lang)
        self._tsx_parser = tree_sitter.Parser(self._tsx_lang)

    def _get_lang_for_ext(self, ext: str):
        if ext == ".py":
            return self._py_lang
        elif ext in [".js", ".mjs", ".cjs"]:
            return self._js_lang
        elif ext in [".ts", ".mts", ".cts"]:
            return self._ts_lang
        elif ext in [".tsx", ".jsx"]:
            return self._tsx_lang
        return None

    def parse_file(self, file_path: Path) -> Optional[SyntaxTree]:
        """Parse a source file based on extension with error tolerance."""
        if not file_path.exists() or file_path.stat().st_size > 1_000_000:  # 1MB limit per TRD
            return None

        try:
            content = file_path.read_bytes()
        except Exception:
            return None

        ext = file_path.suffix.lower()
        lang = self._get_lang_for_ext(ext)
        if not lang:
            return None

        try:
            parser = tree_sitter.Parser(lang)
            tree = parser.parse(content)
            return SyntaxTree(tree=tree, source_bytes=content, file_path=file_path, parser=parser)
        except Exception:
            # Tolerant parser: skip unparseable corrupted files
            return None

    def parse_code(self, code: str, language: str) -> Optional[SyntaxTree]:
        """Parse in-memory code string."""
        raw = code.encode("utf-8")
        lang_str = language.lower()
        if lang_str == "python":
            lang = self._py_lang
        elif lang_str in ["javascript", "js"]:
            lang = self._js_lang
        elif lang_str in ["typescript", "ts"]:
            lang = self._ts_lang
        elif lang_str in ["tsx", "jsx"]:
            lang = self._tsx_lang
        else:
            return None

        try:
            parser = tree_sitter.Parser(lang)
            tree = parser.parse(raw)
            return SyntaxTree(tree=tree, source_bytes=raw, file_path=Path("<memory>"), parser=parser)
        except Exception:
            return None
