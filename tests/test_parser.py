import unittest

from structure_costs.parser import parse_markdown
from structure_costs.simulator import walk_nodes


MARKDOWN = """# Plan

**First:** Read the [guide](https://example.org).

- Alpha
  - Nested target
- Omega

| Name | Value |
| --- | --- |
| **x:** | [7](https://example.org/value) |

```python
print("hello")
```

> A quoted answer.

[slider: Monthly amount; value 800; minimum 0; maximum 2000]
"""


class ParserTests(unittest.TestCase):
    def setUp(self):
        self.document = parse_markdown(MARKDOWN)
        self.nodes = list(walk_nodes(self.document))

    def test_recognises_requested_structures(self):
        kinds = {node.kind for node in self.nodes}
        self.assertTrue(
            {"heading", "paragraph", "list", "list_item", "table", "table_row", "table_cell", "code_block", "block_quote", "control"}.issubset(kinds)
        )

    def test_nested_list_depth(self):
        target = next(node for node in self.nodes if node.text == "Nested target")
        self.assertEqual(target.depth, 2)
        nested_lists = [node for node in self.nodes if node.kind == "list" and node.depth == 2]
        self.assertEqual(len(nested_lists), 1)

    def test_inline_annotations(self):
        paragraph = next(node for node in self.nodes if node.kind == "paragraph")
        self.assertEqual([item.kind for item in paragraph.inline_elements], ["bold_label", "link"])
        self.assertEqual(paragraph.text, "First: Read the guide.")

    def test_table_shape_and_code_language(self):
        table = next(node for node in self.nodes if node.kind == "table")
        code = next(node for node in self.nodes if node.kind == "code_block")
        self.assertEqual(table.attributes, {"rows": 2, "columns": 2})
        table_inline = [
            element.kind
            for row in table.children
            for cell in row.children
            for element in cell.inline_elements
        ]
        self.assertEqual(table_inline, ["bold_label", "link"])
        self.assertEqual(code.attributes["language"], "python")
        self.assertTrue(code.attributes["closed_fence"])

    def test_quote_content_is_nested_and_control_state_is_parsed(self):
        quote = next(node for node in self.nodes if node.kind == "block_quote")
        control = next(node for node in self.nodes if node.kind == "control")
        self.assertEqual(quote.children[0].kind, "paragraph")
        self.assertEqual(quote.children[0].text, "A quoted answer.")
        self.assertEqual(control.text, "Monthly amount")
        self.assertEqual(
            control.attributes,
            {
                "role": "slider",
                "name": "Monthly amount",
                "value": "800",
                "value_min": "0",
                "value_max": "2000",
                "disabled": False,
                "checked": None,
            },
        )

    def test_multiline_control_name_is_one_control(self):
        document = parse_markdown("[button: First line\nsecond line]")
        self.assertEqual(len(document.children), 1)
        self.assertEqual(document.children[0].kind, "control")
        self.assertEqual(document.children[0].text, "First line second line")

    def test_blank_lines_in_control_labels_preserve_state_and_following_blocks(self):
        document = parse_markdown(
            "[checkbox: Confirm backups\n\nOne-time setup; not checked]\n\n"
            "[checkbox: Restore a file\n\nMonthly; checked]\n\nNext paragraph."
        )
        first, second, following = document.children
        self.assertEqual([n.kind for n in document.children], ["control", "control", "paragraph"])
        self.assertEqual(first.attributes["name"], "Confirm backups One-time setup")
        self.assertIs(first.attributes["checked"], False)
        self.assertIs(second.attributes["checked"], True)
        self.assertEqual((first.source.start_line, first.source.end_line), (1, 3))
        self.assertEqual((second.source.start_line, second.source.end_line), (5, 7))
        self.assertEqual(following.text, "Next paragraph.")

    def test_incomplete_control_does_not_consume_a_following_block(self):
        for suffix, kind in [("# Heading", "heading"), ("[button: Continue]", "control"),
                             ("- Item", "list"), ("```text\ncode\n```", "code_block")]:
            with self.subTest(suffix=suffix):
                children = parse_markdown("[checkbox: Incomplete\n\n" + suffix).children
                self.assertEqual(children[0].text, "[checkbox: Incomplete")
                self.assertEqual(children[1].kind, kind)
        children = parse_markdown("[checkbox: Incomplete\n\nOrdinary paragraph.").children
        self.assertEqual([n.text for n in children], ["[checkbox: Incomplete", "Ordinary paragraph."])

    def test_thematic_breaks_are_structural_and_not_list_items_or_code(self):
        for marker in ("---", "***", "___", "* * *", "- - -"):
            with self.subTest(marker=marker):
                children = parse_markdown("Before\n\n" + marker + "\n\nAfter").children
                self.assertEqual([n.kind for n in children], ["paragraph", "thematic_break", "paragraph"])
                self.assertEqual(children[1].text, "")
                self.assertEqual(children[1].source.start_line, 3)
        self.assertEqual(
            [n.kind for n in parse_markdown("- Item\n* * *\nAfter").children],
            ["list", "thematic_break", "paragraph"],
        )
        self.assertEqual(parse_markdown("```\n---\n```").children[0].text, "---")
        self.assertEqual(parse_markdown("Title\n---").children[0].kind, "paragraph")


if __name__ == "__main__":
    unittest.main()
