export function MethodologyPanel() {
  return (
    <div className="border-b border-gray-100 bg-gray-50 px-4 py-4 text-sm text-gray-700 animate-fade-in">
      <div className="max-w-2xl mx-auto space-y-2">
        <p className="font-semibold text-gray-900">Investment Screening Score</p>
        <p className="text-gray-500">
          A deterministic screening heuristic based on traffic scale, capacity
          pressure, and long-haul activity — not a financial ROI or profitability
          prediction. The available public data has no renovation cost, revenue, or
          fee information, so this system never estimates profitability.
        </p>

        <ul className="space-y-1 pt-1">
          <li>
            <span className="font-medium text-gray-900">50% Capacity Pressure</span> —
            observed flight activity ÷ estimated capacity proxy. Not official airport
            slot or terminal capacity utilization.
          </li>
          <li>
            <span className="font-medium text-gray-900">30% Traffic Scale</span> —
            observed daily flights vs. a fixed reference ceiling. A larger scale means
            expansion would affect more flights — not a measure of passenger demand.
          </li>
          <li>
            <span className="font-medium text-gray-900">20% Long-haul Share</span> —
            share of flights ≥ 1,500 miles.
          </li>
        </ul>

        <p className="text-gray-500 pt-1">
          Capacity is an airport-size proxy (large / medium / small), not official
          FAA or gate-count data. "Capacity pressure" indicates possible constraint —
          it is not a direct measurement of rejected or unscheduled demand. True
          unmet demand (rejected bookings, unscheduled routes) cannot be measured
          from this data at all.
        </p>

        <p className="text-gray-500 pt-1">
          Every answer distinguishes <span className="font-medium">observed</span>{' '}
          (live public API data), <span className="font-medium">static reference</span>{' '}
          (curated, non-live figures used where no free live API exists),{' '}
          <span className="font-medium">estimated</span> (rough heuristics), and{' '}
          <span className="font-medium">derived</span> (calculated from the above)
          values, each with a confidence level.
        </p>
      </div>
    </div>
  );
}
