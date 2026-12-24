import importlib.util
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("gen_fransbot_lists.py")
SPEC = importlib.util.spec_from_file_location("gen_fransbot_lists", SCRIPT)
GEN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GEN)


class ArmyMenRegistrationSyncTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        GEN.OUT = Path(self.temp.name) / "fransbot_lists.yaml"
        modules = []
        for module, fields in GEN.ECONOMY_FIELDS.items():
            modules.append("\t" + module + ":")
            modules.extend("\t\t" + field + ": unrelated_actor" for field in sorted(fields))
        GEN.OUT.write_text("Player:\n" + "\n".join(modules) + "\n", encoding="utf8")
        self.actor_values = {"army_dozer", "army_hq", "army_harv", "army_refinery",
                             "army_barracks", "army_garage", "army_airfield"}
        self.roles = {m: {f: [] for f in fields} for m, fields in GEN.ECONOMY_FIELDS.items()}
        self.roles["FransMcvExpansionManagerBotModule"]["McvFactoryTypes"] = ["army_garage"]
        self.roles["FransBaseBuilderBotModule"]["PowerTypes"] = ["army_hq"]
        self.roles["FransBaseBuilderBotModule"]["McvTypes"] = ["army_dozer"]
        self.roles["FransBaseBuilderBotModule"]["ConstructionYardTypes"] = ["army_hq"]
        self.roles["FransHarvesterBotModule"]["HarvesterTypes"] = ["army_harv"]
        self.roles["FransHarvesterBotModule"]["RefineryTypes"] = ["army_refinery"]
        self.roles["FransUnitBuilderBotModule"]["PriorityRequestedUnitTypes"] = ["army_dozer"]
        self.roles["KnownActors"] = {"All": sorted(self.actor_values)}

    def test_sync_is_idempotent_and_preserves_unrelated_lines(self):
        before = GEN.OUT.read_bytes()
        self.assertEqual(1, GEN.sync_economy_fields(self.roles, self.actor_values, check=True))
        self.assertEqual(before, GEN.OUT.read_bytes())
        self.assertEqual(0, GEN.sync_economy_fields(self.roles, self.actor_values, check=False))
        synced = GEN.OUT.read_bytes()
        self.assertEqual(0, GEN.sync_economy_fields(self.roles, self.actor_values, check=True))
        self.assertEqual(synced, GEN.OUT.read_bytes())
        text = synced.decode("utf8")
        self.assertIn("McvFactoryTypes: army_garage, unrelated_actor", text)
        self.assertIn("PowerTypes: army_hq, unrelated_actor", text)
        self.assertIn("McvTypes: army_dozer, unrelated_actor", text)
        self.assertTrue(text.startswith("Player:"))

    def test_incomplete_or_other_pack_actor_scope_is_rejected(self):
        with self.assertRaises(SystemExit):
            GEN.sync_economy_fields(self.roles, self.actor_values - {"army_hq"}, check=False)
        with self.assertRaises(SystemExit):
            GEN.sync_economy_fields(self.roles, self.actor_values | {"td_nod_mobileconstructionvehicle"}, check=False)

    def test_full_regeneration_refuses_stale_non_live_fields(self):
        original = GEN.OUT.read_bytes()
        with self.assertRaises(SystemExit):
            GEN.write_generated_file("replacement\n")
        self.assertEqual(original, GEN.OUT.read_bytes())

    def test_live_only_regeneration_updates_changed_values(self):
        GEN.OUT.write_text(
            "Player:\n\tFransUnitBuilderBotModule:\n\t\tUnitsToBuild:\n\t\t\told_unit: 1\n",
            encoding="utf8")
        GEN.write_generated_file(
            "Player:\n\tFransUnitBuilderBotModule:\n\t\tUnitsToBuild:\n\t\t\tnew_unit: 1\n")
        self.assertIn("new_unit: 1", GEN.OUT.read_text(encoding="utf8"))
        self.assertNotIn("old_unit: 1", GEN.OUT.read_text(encoding="utf8"))

    def test_missing_required_list_field_fails_closed(self):
        original = GEN.OUT.read_text(encoding="utf8")
        GEN.OUT.write_text(original.replace("\t\tPowerTypes: unrelated_actor\n", ""), encoding="utf8")
        with self.assertRaises(SystemExit):
            GEN.sync_economy_fields(self.roles, self.actor_values, check=True)


if __name__ == "__main__":
    unittest.main()
