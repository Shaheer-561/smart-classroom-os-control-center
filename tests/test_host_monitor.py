import unittest

from backend.host_monitor import admission_advice


class AdmissionAdviceTests(unittest.TestCase):
    def test_policy_waits_for_initial_cpu_sample(self):
        self.assertEqual(admission_advice(None, 10)[0], "Collecting CPU samples")

    def test_high_cpu_or_memory_defers_work(self):
        self.assertEqual(admission_advice(85, 10)[0], "Defer new workload")
        self.assertEqual(admission_advice(10, 90)[0], "Defer new workload")

    def test_elevated_load_recommends_caution(self):
        self.assertEqual(admission_advice(70, 10)[0], "Admit cautiously")
        self.assertEqual(admission_advice(10, 80)[0], "Admit cautiously")

    def test_low_load_allows_another_workload(self):
        self.assertEqual(admission_advice(25, 40)[0], "Host capacity available")


if __name__ == "__main__":
    unittest.main()
