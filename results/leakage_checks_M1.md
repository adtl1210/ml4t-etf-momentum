# M1 timing audit —30 October2026

- PASS33 nested label-end boundaries
- PASS all monthly entry/exit endpoints, no2024 endpoint
- PASS3 real-data feature truncation tests
- PASS all base executed open prices/5bps/NAV identities and no buys in stage>=15%
- Lag1 diagnostic recorded; it shifts prediction features without re-fitting models and is not a pass/fail leakage proof

Raw/payable vintage unresolved. Lag1 differences alone do not prove or disprove leakage. Training-frozen gate is applied at next-open; stops use previous-close NAV. Universe selected in2026 remains an explicit PIT failure. Holdout remains sealed.
