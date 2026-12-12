import unittest

from core.financial_engine import (
    calculate_profit,
    calculate_cash_flows,
    calculate_npv,
    calculate_irr,
    calculate_roi,
    calculate_payback,
    calculate_payback_from_cash_flows,
    calculate_break_even,
)


class TestFinancialEngine(unittest.TestCase):

    def test_golden_reference_financial_metrics(self):
        # Independently calculated reference cases for regression protection.
        self.assertAlmostEqual(
            calculate_npv([-1000, 500, 500], 0.10),
            -132.2314049586777,
            places=9,
        )
        self.assertAlmostEqual(calculate_npv([-1000, 1100], 0.10), 0.0, places=10)
        self.assertAlmostEqual(calculate_irr([-1000, 1100]), 0.10, places=9)
        self.assertAlmostEqual(calculate_irr([-1000, 0, 1210]), 0.10, places=8)
        self.assertAlmostEqual(
            calculate_payback_from_cash_flows([-1000, 300, 400, 500]),
            2.6,
            places=12,
        )
        self.assertAlmostEqual(calculate_roi(30000, 100000), 30.0, places=12)
        self.assertAlmostEqual(calculate_break_even(15000, 80, 50), 500.0, places=12)

    def test_npv_matches_independent_high_precision_decimal_reference(self):
        from decimal import Decimal, localcontext

        cases = [
            ([-125000.0, 42000.0, 51000.0, 63000.0], 0.125),
            ([2500.0, -900.0, -1100.0, -800.0], -0.15),
            ([-1.0, 0.1, 0.2, 0.4, 0.8], 0.0),
            ([-1e6, 0.0, 2.5e5, 4e5, 8e5], 1.25),
        ]
        with localcontext() as context:
            context.prec = 50
            for flows, rate in cases:
                with self.subTest(flows=flows, rate=rate):
                    decimal_rate = Decimal(str(rate))
                    expected = sum(
                        Decimal(str(flow)) / ((Decimal(1) + decimal_rate) ** period)
                        for period, flow in enumerate(flows)
                    )
                    actual = calculate_npv(flows, rate)
                    self.assertAlmostEqual(actual, float(expected), delta=max(1e-8, abs(float(expected)) * 1e-12))

    def test_npv_scales_linearly_with_all_cash_flows(self):
        flows = [-125000, 42000, 51000, 63000]
        base = calculate_npv(flows, 0.125)
        scaled = calculate_npv([flow * 1000 for flow in flows], 0.125)
        self.assertAlmostEqual(scaled, base * 1000, places=6)

    def test_npv_decreases_with_higher_discount_rate_for_positive_future_flows(self):
        flows = [-1000, 400, 500, 600]
        values = [calculate_npv(flows, rate) for rate in (0.0, 0.05, 0.10, 0.25, 1.0)]
        self.assertTrue(all(
            earlier > later for earlier, later in zip(values, values[1:])
        ))

    def test_irr_result_is_a_root_of_the_npv_function(self):
        cases = [
            [-1000, 250, 350, 450, 500],
            [-50000, 10000, 15000, 20000, 25000],
            [-100, 50, 60],
            [-1000, 0, 0, 1331],
        ]
        for flows in cases:
            with self.subTest(flows=flows):
                irr = calculate_irr(flows)
                self.assertIsNotNone(irr)
                self.assertAlmostEqual(calculate_npv(flows, irr), 0.0, delta=1e-7 * max(abs(v) for v in flows))

    def test_irr_uses_compensated_summation_for_near_cancelling_cash_flows(self):
        # Ordinary summation loses the small positive year-1 cash flow here:
        # -1e16 + 1 + 1e16 rounds to zero, falsely reporting a zero IRR.
        flows = [-1e16, 1.0, 1e16]
        irr = calculate_irr(flows)
        self.assertIsNotNone(irr)
        self.assertGreater(irr, 0.0)
        self.assertAlmostEqual(irr, 5e-17, delta=1e-17)
        self.assertAlmostEqual(calculate_npv(flows, irr), 0.0, delta=1e-12)

    def test_irr_is_invariant_to_positive_cash_flow_scaling(self):
        flows = [-1000, 300, 400, 500]
        self.assertAlmostEqual(
            calculate_irr(flows),
            calculate_irr([flow * 1_000_000 for flow in flows]),
            places=10,
        )

    def test_golden_reference_npv_at_zero_discount_rate(self):
        self.assertAlmostEqual(calculate_npv([-1000, 250, 250, 500], 0.0), 0.0, places=10)

    def test_profit(self):
        result = calculate_profit(12000, 8000)
        self.assertEqual(result["monthly_profit"], 4000)
        self.assertEqual(result["annual_profit"], 48000)

    def test_loss_is_preserved(self):
        result = calculate_profit(7000, 8000)
        self.assertEqual(result["monthly_profit"], -1000)
        self.assertEqual(result["annual_profit"], -12000)

    def test_profit_rejects_non_finite_or_negative_inputs(self):
        for revenue, costs in ((float("nan"), 100), (100, float("inf")), (-1, 100)):
            with self.subTest(revenue=revenue, costs=costs):
                with self.assertRaises(ValueError):
                    calculate_profit(revenue, costs)

    def test_profit_rejects_overflowed_annual_profit(self):
        with self.assertRaises(ValueError):
            calculate_profit(1e308, 0)

    def test_cash_flows(self):
        result = calculate_cash_flows(50000, 48000, 5)
        self.assertEqual(len(result), 6)
        self.assertEqual(result[0], -50000)
        self.assertEqual(result[1:], [48000] * 5)

    def test_cash_flows_reject_zero_project_years(self):
        with self.assertRaises(ValueError):
            calculate_cash_flows(1000, 500, 0)

    def test_cash_flows_reject_unbounded_project_horizons(self):
        with self.assertRaises(ValueError):
            calculate_cash_flows(1000, 500, 101)

    def test_cash_flows_require_positive_integer_years_and_finite_values(self):
        for years in (1.5, True, 0):
            with self.subTest(years=years):
                with self.assertRaises(ValueError):
                    calculate_cash_flows(1000, 500, years)
        with self.assertRaises(ValueError):
            calculate_cash_flows(float("inf"), 500, 3)

    def test_cash_flow_metrics_reject_strings_and_non_sequence_inputs(self):
        for invalid in ("-100,200", b"-100,200", None, 123):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    calculate_npv(invalid, 0.1)
                with self.assertRaises(ValueError):
                    calculate_irr(invalid)
                with self.assertRaises(ValueError):
                    calculate_payback_from_cash_flows(invalid)

    def test_cash_flow_metrics_accept_tuple_inputs(self):
        self.assertAlmostEqual(calculate_npv((-100, 110), 0.1), 0.0, places=10)
        self.assertAlmostEqual(calculate_irr((-100, 110)), 0.1, places=9)
        self.assertAlmostEqual(
            calculate_payback_from_cash_flows((-100, 110)), 100 / 110
        )

    def test_npv(self):
        result = calculate_npv([-1000, 600, 600], 0.10)
        self.assertAlmostEqual(result, 41.3223, places=3)

    def test_npv_rejects_empty_cash_flow_series(self):
        with self.assertRaisesRegex(ValueError, "at least one period"):
            calculate_npv([], 0.10)

    def test_npv_rejects_discount_rate_at_or_below_minus_100_percent(self):
        with self.assertRaises(ValueError):
            calculate_npv([-1000, 500], -1)

    def test_npv_rejects_non_finite_inputs(self):
        with self.assertRaises(ValueError):
            calculate_npv([-1000, float("nan")], 0.1)
        with self.assertRaises(ValueError):
            calculate_npv([-1000, 500], float("inf"))

    def test_npv_handles_extreme_positive_discount_rates_without_overflow(self):
        self.assertAlmostEqual(calculate_npv([-100, 100, 100], 1e308), -100, places=10)

    def test_npv_rejects_results_outside_supported_numeric_range(self):
        with self.assertRaises(ValueError):
            calculate_npv([-1, 1e308], -0.9999999999999999)

    def test_irr(self):
        result = calculate_irr([-1000, 600, 600])
        self.assertIsNotNone(result)
        self.assertAlmostEqual(result, 0.13066, places=4)

    def test_irr_brackets_extreme_positive_rates_without_a_fixed_grid(self):
        self.assertAlmostEqual(calculate_irr([-100, 10000000100]), 100000000.0, places=3)

    def test_irr_brackets_rates_close_to_minus_one(self):
        self.assertAlmostEqual(calculate_irr([-100, 0.0000001]), -0.999999999, places=10)

    def test_irr_supports_roots_beyond_previous_upper_bound(self):
        self.assertAlmostEqual(calculate_irr([-100, 1200]), 11.0, places=6)

    def test_irr_supports_negative_rates_above_minus_one(self):
        self.assertAlmostEqual(calculate_irr([-100, 50]), -0.5, places=8)

    def test_irr_handles_long_cash_flow_horizons_without_overflow(self):
        cash_flows = [-100] + [0] * 99 + [100]
        self.assertAlmostEqual(calculate_irr(cash_flows), 0.0, places=8)

    def test_irr_returns_none_for_multiple_roots(self):
        # NPV = -100 + 230/(1+r) - 132/(1+r)^2 has roots at 10% and 20%.
        self.assertIsNone(calculate_irr([-100, 230, -132]))

    def test_irr_returns_none_without_a_real_root(self):
        self.assertIsNone(calculate_irr([-100, 50, -10]))

    def test_irr_returns_none_without_positive_and_negative_cash_flows(self):
        self.assertIsNone(calculate_irr([100, 200, 300]))
        self.assertIsNone(calculate_irr([-100, -200, -300]))

    def test_irr_rejects_non_finite_cash_flows(self):
        with self.assertRaises(ValueError):
            calculate_irr([-100, float("inf"), 200])

    def test_roi(self):
        self.assertEqual(calculate_roi(48000, 50000), 96)
        self.assertIsNone(calculate_roi(48000, 0))

    def test_roi_rejects_non_finite_inputs(self):
        with self.assertRaises(ValueError):
            calculate_roi(float("nan"), 50000)

    def test_roi_rejects_overflowed_result(self):
        with self.assertRaises(ValueError):
            calculate_roi(1e308, 1e-308)

    def test_payback(self):
        self.assertEqual(calculate_payback(50000, 4000), 12.5)
        self.assertIsNone(calculate_payback(50000, 0))
        self.assertIsNone(calculate_payback(50000, -100))

    def test_payback_rejects_non_finite_inputs(self):
        with self.assertRaises(ValueError):
            calculate_payback(50000, float("nan"))

    def test_payback_rejects_overflowed_result(self):
        with self.assertRaises(ValueError):
            calculate_payback(1e308, 1e-308)

    def test_cumulative_payback_rejects_overflowed_cash_flows(self):
        with self.assertRaises(ValueError):
            calculate_payback_from_cash_flows([-1e308, -1e308])

    def test_payback_from_cash_flows_interpolates_recovery_year(self):
        self.assertAlmostEqual(
            calculate_payback_from_cash_flows([-100, 30, 40, 50]),
            2.6,
        )

    def test_payback_from_cash_flows_handles_later_recovery(self):
        self.assertAlmostEqual(
            calculate_payback_from_cash_flows([-100, 30, -10, 100]),
            2.8,
        )

    def test_payback_from_cash_flows_returns_none_when_not_recovered(self):
        self.assertIsNone(calculate_payback_from_cash_flows([-100, 20, 30, 40]))
        self.assertIsNone(calculate_payback_from_cash_flows([0, 100]))
        self.assertIsNone(calculate_payback_from_cash_flows([]))

    def test_payback_from_cash_flows_rejects_non_finite_values(self):
        with self.assertRaises(ValueError):
            calculate_payback_from_cash_flows([-100, float("inf")])

    def test_break_even(self):
        self.assertEqual(calculate_break_even(10000, 50, 30), 500)

    def test_break_even_rejects_non_positive_contribution(self):
        self.assertIsNone(calculate_break_even(10000, 30, 30))
        self.assertIsNone(calculate_break_even(10000, 20, 30))

    def test_break_even_rejects_overflowed_result(self):
        with self.assertRaises(ValueError):
            calculate_break_even(1e308, 2e-308, 1e-308)

    def test_break_even_rejects_negative_fixed_costs(self):
        self.assertIsNone(calculate_break_even(-100, 50, 30))

    def test_break_even_rejects_non_finite_inputs(self):
        with self.assertRaises(ValueError):
            calculate_break_even(10000, float("nan"), 30)


if __name__ == "__main__":
    unittest.main()
