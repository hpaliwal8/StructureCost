import unittest

from structure_costs.models import SimulationConfig
from structure_costs.parser import parse_markdown
from structure_costs.simulator import TraversalSimulator


class SimulatorTests(unittest.TestCase):
    def test_thematic_break_is_optional_announcement_not_content(self):
        document = parse_markdown("Before\n\n---\n\nAfter")
        events = TraversalSimulator().simulate(document)
        self.assertEqual([e.spoken_text for e in events], ["Before", "separator", "After"])
        self.assertTrue(events[1].is_structural_announcement)
        self.assertEqual(events[1].source_text, "")
        silent = TraversalSimulator(SimulationConfig(announce_thematic_breaks=False)).simulate(document)
        self.assertEqual([e.spoken_text for e in silent], ["Before", "After"])

    def test_announcements_can_be_disabled(self):
        document = parse_markdown("## Title\n\n- Item")
        config = SimulationConfig(
            announce_headings=False,
            announce_lists=False,
            announce_list_items=False,
        )
        events = TraversalSimulator(config).simulate(document)
        self.assertEqual([event.spoken_text for event in events], ["Title", "Item"])

    def test_table_coordinates_are_exposed_as_synthetic_events(self):
        document = parse_markdown("| A | B |\n| --- | --- |\n| c | d |")
        events = TraversalSimulator().simulate(document)
        announcements = [event.spoken_text for event in events if event.is_structural_announcement]
        self.assertIn("table with 2 rows and 2 columns", announcements)
        self.assertIn("row 2 column 2", announcements)

    def test_quotes_and_controls_have_synthetic_structure_events(self):
        document = parse_markdown(
            "> Quoted text\n\n[checkbox: Review the plan; not checked]"
        )
        events = TraversalSimulator().simulate(document)
        announcements = [
            event.spoken_text for event in events if event.is_structural_announcement
        ]
        contents = [
            event.spoken_text for event in events if not event.is_structural_announcement
        ]
        self.assertEqual(
            announcements,
            ["block quote", "end block quote", "checkbox not checked"],
        )
        self.assertEqual(contents, ["Quoted text", "Review the plan"])

    def test_quote_and_control_announcements_can_be_disabled(self):
        document = parse_markdown("> Quoted text\n\n[button: Continue]")
        events = TraversalSimulator(
            SimulationConfig(announce_block_quotes=False, announce_controls=False)
        ).simulate(document)
        self.assertEqual([event.spoken_text for event in events], ["Quoted text", "Continue"])


if __name__ == "__main__":
    unittest.main()

