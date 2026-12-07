import unittest

from structure_costs.pipeline import analyze_record
from structure_costs.semantic_parser import parse_semantic_dom
from structure_costs.session_capture import CAPTURE_VERSION, render_semantic_dom
from structure_costs.simulator import walk_nodes
from tests.test_session_capture import semantic_dom


def paragraph(text):
    return {"type": "paragraph", "segments": [{"type": "text", "text": text}]}


def document(blocks):
    return {"version": CAPTURE_VERSION, "blocks": blocks}


class SemanticParserTests(unittest.TestCase):
    def test_literal_markdown_does_not_create_semantics_absent_from_capture(self):
        dom = document([paragraph("1. Step one"), paragraph("# Literal title"),
                        paragraph("**literal asterisks** and [plain](https://example.org)")])
        markdown = render_semantic_dom(dom)
        result = analyze_record({"record_id": "literal", "response_semantic_dom": dom,
                                 "response_markdown": markdown})
        self.assertEqual(result["source"]["structure_source"], "captured_semantic_dom")
        self.assertEqual(result["metrics"]["element_counts"], {"paragraph": 3})
        self.assertEqual(result["metrics"]["inline_element_counts"], {})
        self.assertEqual(result["document"]["children"][2]["text"], dom["blocks"][2]["segments"][0]["text"])

    def test_nested_lists_preserve_depth_order_and_continuation_paragraph(self):
        nested = {"type": "list", "ordered": False, "start": 1,
                  "items": [{"blocks": [paragraph("Nested item")]}]}
        dom = document([{"type": "list", "ordered": True, "start": 3,
                         "items": [{"blocks": [paragraph("First"), paragraph("Continuation"), nested]},
                                   {"blocks": [paragraph("Second")]}]}])
        tree = parse_semantic_dom(dom, render_semantic_dom(dom))
        root = tree.children[0]
        first, second = root.children
        self.assertEqual(first.attributes["marker"], "3.")
        self.assertEqual(second.attributes["marker"], "4.")
        self.assertEqual(first.text, "First")
        self.assertEqual(first.children[0].text, "Continuation")
        self.assertEqual(first.children[1].depth, 2)
        self.assertEqual(first.children[1].children[0].text, "Nested item")
        self.assertEqual((first.source.start_line, first.source.end_line), (1, 3))
        self.assertEqual((second.source.start_line, second.source.end_line), (4, 4))

    def test_capture_fixture_preserves_table_code_quote_and_control(self):
        dom = semantic_dom()
        tree = parse_semantic_dom(dom, render_semantic_dom(dom))
        nodes = list(walk_nodes(tree))
        kinds = {n.kind for n in nodes}
        self.assertTrue({"heading", "paragraph", "table", "table_cell", "code_block", "control", "list"} <= kinds)
        code = next(n for n in nodes if n.kind == "code_block")
        self.assertEqual(code.text, "greeting = 'hello'\nprint(greeting)")
        table = next(n for n in nodes if n.kind == "table")
        self.assertEqual(table.attributes, {"rows": 2, "columns": 2})
        control = next(n for n in nodes if n.kind == "control")
        self.assertEqual(control.attributes["value"], "800")
        self.assertEqual(control.attributes["value_max"], "2000")
        self.assertEqual(len({n.id for n in nodes}), len(nodes))

    def test_quote_and_blank_line_control_keep_source_positions_and_names(self):
        dom = document([{"type": "quote", "blocks": [paragraph("Quoted"), {"type": "thematic_break"}]},
                        {"type": "control", "role": "checkbox", "name": "Confirm backups\n\nMonthly",
                         "checked": False, "disabled": False, "value": None,
                         "value_min": None, "value_max": None}])
        tree = parse_semantic_dom(dom, render_semantic_dom(dom))
        quote, control = tree.children
        self.assertEqual([n.kind for n in quote.children], ["paragraph", "thematic_break"])
        self.assertEqual(quote.children[1].source.start_line, 3)
        self.assertEqual((control.source.start_line, control.source.end_line), (5, 7))
        self.assertEqual(control.text, "Confirm backups Monthly")
        self.assertIs(control.attributes["checked"], False)

    def test_inline_semantics_use_captured_labels_and_destinations(self):
        dom = document([{"type": "paragraph", "segments": [
            {"type": "strong", "text": "Label:"}, {"type": "text", "text": " "},
            {"type": "link", "text": "Guide [PDF]", "href": "https://example.org/a(b)"},
        ]}])
        node = parse_semantic_dom(dom, render_semantic_dom(dom)).children[0]
        self.assertEqual(node.text, "Label: Guide [PDF]")
        self.assertEqual([e.kind for e in node.inline_elements], ["bold_label", "link"])
        self.assertEqual(node.inline_elements[1].destination, "https://example.org/a(b)")

    def test_mismatched_derivative_is_rejected(self):
        dom = document([paragraph("Original")])
        with self.assertRaisesRegex(ValueError, "does not match"):
            parse_semantic_dom(dom, "Changed")


if __name__ == "__main__":
    unittest.main()
