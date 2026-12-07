import unittest

from structure_costs.audit import scan_markdown


class MarkdownAuditTests(unittest.TestCase):
    def test_flags_unsupported_constructs_outside_code_fences(self):
        markdown = """```text
> quoted only as code
```

> Actual quote

Setext title
============

- [x] Finished

- Item
  continuation text
"""
        diagnostics = scan_markdown(markdown)
        codes = [diagnostic.code for diagnostic in diagnostics]
        self.assertNotIn("unsupported_block_quote", codes)
        self.assertIn("unsupported_setext_heading", codes)
        self.assertIn("unsupported_task_list", codes)
        self.assertIn("unsupported_list_continuation", codes)

    def test_unclosed_fence_is_an_error(self):
        diagnostics = scan_markdown("```python\nprint('unfinished')")
        self.assertEqual(len(diagnostics), 1)
        self.assertEqual(diagnostics[0].code, "unclosed_code_fence")
        self.assertEqual(diagnostics[0].severity, "error")
        self.assertEqual(diagnostics[0].line_start, 1)

    def test_supported_markdown_has_no_diagnostics(self):
        markdown = "# Heading\n\n> Quote\n\n- Parent\n  - Child\n\n| A | B |\n| --- | --- |\n| 1 | 2 |"
        self.assertEqual(scan_markdown(markdown), [])

    def test_thematic_break_is_supported_but_autolink_is_flagged(self):
        diagnostics = scan_markdown("See <https://example.org>.\n\n---")
        self.assertEqual(
            [diagnostic.code for diagnostic in diagnostics],
            ["unsupported_autolink"],
        )

    def test_setext_heading_stays_flagged(self):
        self.assertEqual(
            [d.code for d in scan_markdown("Title\n---")],
            ["unsupported_setext_heading"],
        )


if __name__ == "__main__":
    unittest.main()
